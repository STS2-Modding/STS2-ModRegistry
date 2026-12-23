"""Writes an AI's judgement of Steam Workshop entries into registry.json.

    python tools/apply_classification.py results.json [more.json ...] [--registry registry.json] [--today YYYY-MM-DD]

Each results file is a JSON list of {"id", "category", "secondary", "confidence", "syncSuggestion", "reason"}:
  id              the entry's registry id (ws-<Workshop item id>)
  category        the main category, or "unclassified"
  secondary       other categories the MOD also fits (at most two)
  confidence      "high", "medium" or "low"
  syncSuggestion  "shared", "optional", "local" or null: a proposal for a person to check
  reason          why, in the registry's base language

What it does, and what it never does:
  * Only entries whose id is ws-<digits> and that are not confirmed are changed. An entry somebody checked by hand, and
    every older entry, keeps its text byte for byte.
  * The result is always an AI judgement ("classifiedBy": "ai") and never "confirmed". A judgement the AI was not sure of
    ("low", or no category) is not made: the entry becomes "unverified" and "unclassified".
  * "syncSuggestion" is saved as "suggestedSyncPolicy", never as "syncPolicy".
"""
import argparse
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validate  # noqa: E402

WS = re.compile(r"^ws-\d{1,20}$")
MAIN = validate.CATEGORIES - {"unclassified"}
KEY_ORDER = ["id", "name", "category", "classification", "classifiedBy", "confidence", "secondaryCategories", "suggestedSyncPolicy",
             "manifestIds", "manifestSource", "manifestStatus", "reason", "sources"]


def judge(entry, result, base):
    """The entry with the result applied, or the entry unchanged when it must not be touched."""
    if not WS.match(entry["id"]) or entry.get("classification", "confirmed") == "confirmed":
        return entry
    category = result.get("category")
    sure = result.get("confidence") in ("high", "medium") and category in MAIN
    out = {k: v for k, v in entry.items() if k not in ("category", "classification", "classifiedBy", "confidence",
                                                       "secondaryCategories", "suggestedSyncPolicy", "reason", "syncPolicy")}
    out["classifiedBy"] = "ai"
    reason = " ".join(str(result.get("reason", "")).split())[:validate.MAX_TEXT]
    if sure:
        out["category"], out["classification"], out["confidence"] = category, "inferred", result["confidence"]
        extra = [c for c in dict.fromkeys(result.get("secondary") or []) if c in MAIN and c != category][:2]
        if extra:
            out["secondaryCategories"] = extra
        if result.get("syncSuggestion") in validate.SYNC_POLICIES:
            out["suggestedSyncPolicy"] = result["syncSuggestion"]
    else:
        out["category"], out["classification"] = "unclassified", "unverified"
    if reason:
        out["reason"] = {base: reason}
    return {k: out[k] for k in KEY_ORDER if k in out}


def unshare_repository_ids(mods):
    """Manifest ids that came from one repository and were given to several Workshop items whose categories differ cannot be
    told apart: which item holds which MOD is not known. Those entries go back to "not known" (null) instead of staying as
    a contradiction. Several items that agree (the main and the beta branch of one MOD, say) are left as they are."""
    groups = {}
    for m in mods:
        if m.get("manifestSource") == "repository" and m.get("manifestIds"):
            groups.setdefault(m["sources"]["github"]["repository"], []).append(m)
    undone = set()
    for group in groups.values():
        for a in group:
            for b in group:
                if a is not b and set(a["manifestIds"]) & set(b["manifestIds"]) and a.get("category") != b.get("category"):
                    undone.update((a["id"], b["id"]))
    out = []
    for m in mods:
        if m["id"] in undone:
            m = {k: v for k, v in m.items() if k not in ("manifestSource", "manifestStatus")}
            m["manifestIds"] = None
            m = {k: m[k] for k in KEY_ORDER if k in m}
        out.append(m)
    return out


def apply(text, registry, results, today):
    """(new text, number of entries changed). Only the block of ws- entries is rewritten."""
    base = registry["baseLanguage"]
    by_id = {r["id"]: r for r in results}
    changed = 0
    mods = []
    for entry in registry["mods"]:
        new = judge(entry, by_id[entry["id"]], base) if entry["id"] in by_id else entry
        if new != entry:
            changed += 1
        mods.append(new)
    ws = unshare_repository_ids([m for m in mods if WS.match(m["id"])])
    mods = [m for m in mods if not WS.match(m["id"])] + ws
    changed = sum(1 for old, new in zip(registry["mods"], mods) if old != new)
    newline = "\r\n" if "\r\n" in text else "\n"
    body = text.replace("\r\n", "\n")
    start = body.index('    {\n      "id": "ws-')
    end = body.index('\n  ],\n  "recommendations"')
    block = ",\n".join("\n".join("    " + line for line in json.dumps(e, ensure_ascii=False, indent=2).split("\n"))
                       for e in mods if WS.match(e["id"]))
    body = body[:start] + block + body[end:]
    body = re.sub(r'("updated": ")\d{4}-\d{2}-\d{2}(")', rf"\g<1>{today}\2", body, count=1)
    return body.replace("\n", newline), changed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("results", nargs="+")
    parser.add_argument("--registry", default=str(ROOT / "registry.json"))
    parser.add_argument("--today", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    results = []
    for name in args.results:
        results.extend(json.loads(pathlib.Path(name).read_text(encoding="utf-8")))
    path = pathlib.Path(args.registry)
    with open(path, encoding="utf-8", newline="") as handle:
        text = handle.read()
    new_text, changed = apply(text, json.loads(text), results, args.today)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(new_text)
    print(f"{len(results)} judgements read, {changed} entries changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
