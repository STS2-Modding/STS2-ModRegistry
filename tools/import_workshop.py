"""Adds Steam Workshop items to registry.json as unconfirmed entries.

    python tools/import_workshop.py --details details.json --ids ids.json [--installed installed.json]
                                    [--repositories repositories.json] [--limit 1000] [--registry registry.json]

--details       {publishedFileId: result of ISteamRemoteStorage/GetPublishedFileDetails}
--ids           the item ids in the order Steam lists them (most subscribed first)
--installed     {publishedFileId: [manifest id, ...]} read from files already on disk
--repositories  {"items": {publishedFileId: ["owner/name", ...]}, "manifests": {"owner/name": [{"id", "name"}]}}

What it writes, and what it never does:
  * Every new entry has a registry id of its own ("ws-<publishedFileId>"), apart from the MOD's manifest ids
    ("manifestIds": a list when known, null when not).
  * "manifestStatus" says how sure the manifest ids are, apart from the category: "confirmed" when they were read from the
    item's own installed files, "inferred" when they came from a repository that looks like its source.
  * "classification" is "inferred" (a guess from tags and words in the text) or "unverified" (nothing to go on).
    Nothing here is "confirmed": that word is kept for entries somebody checked by hand. No new entry has a syncPolicy.
  * An entry that is already in the file, by Workshop item, is left as it is. The text of every existing entry stays
    byte for byte the same; new entries are only added at the end of "mods", and only "updated" changes.
The descriptions are read to choose a category and are not copied into the file.
"""
import argparse
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = 2868840

# Three passes, each only if the one before found nothing: words in the title, the tags Steam shows (lower case), then
# words near the start of the description. A tag that says what the MOD adds (a character, cards) outranks one that only
# says it has audio or art, because a character MOD usually brings both.
TITLE_RULES = [
    ("library", r"\b(lib|library|api|framework)\b|[a-z]lib$|ライブラリ|前置"),
    ("card-skin", r"card (skin|art|frame|back|illustration)s?|卡面|卡图|卡牌美化|カードスキン"),
    ("voice", r"\bvoice(over| pack)?\b|ボイス|语音|語音"),
    ("character-skin", r"\b(re-?skin|skin|outfit|costume)s?\b|スキン|皮肤|皮膚|立绘"),
    ("audio", r"\b(bgm|soundtrack|music)\b|音乐|音樂|音楽"),
    ("content", r"\bcharacters?( mod)?\b|角色|キャラ"),
]
TAG_RULES = [
    ("library", {"tools & apis", "api", "library", "framework"}),
    ("card-skin", {"card skin", "card skins", "card art", "card frame"}),
    ("voice", {"voice", "voiceover", "voice pack"}),
    ("character-skin", {"cosmetics", "cosmetic", "skin", "skins", "reskin", "visuals", "texture"}),
    ("content", {"characters", "character", "character mod", "playable character", "custom character", "cards", "relics",
                 "potions", "events", "monsters", "acts", "act", "ancients", "expansion", "rooms", "bosses", "enchantments"}),
    ("interface", {"ui", "interface", "hud", "user interface"}),
    ("compatibility", {"compatibility", "fix", "patch", "bugfix"}),
    ("utility", {"utility", "qol", "quality of life", "tool", "tools", "mod manager"}),
    ("gameplay", {"gameplay", "modifiers", "multiplayer", "co-op", "difficulty", "balance"}),
    ("audio", {"audio", "music", "sound", "soundtrack"}),
]
WORD_RULES = [
    ("card-skin", r"card (skin|art|frame|back|illustration)s?|卡面|卡图"),
    ("voice", r"\bvoice(over| pack)\b|ボイス|语音"),
    ("character-skin", r"\b(re-?skin|skins?|outfits?|costumes?)\b|スキン|皮肤"),
    ("library", r"\b(library|framework|modding api)\b|ライブラリ"),
    ("compatibility", r"\b(bug ?fix|patch|compatibility)\b|互換|兼容"),
    ("content", r"\b(new|adds?|custom) (characters?|cards?|relics?|potions?|events?|monsters?|bosses)\b|新キャラ|新角色"),
    ("interface", r"\b(ui|hud)\b"),
    ("gameplay", r"\b(difficulty|rebalance|modifiers?)\b|難易度|难度"),
    ("audio", r"\b(bgm|soundtrack)\b|音乐|音楽"),
]
NAME_LIMIT = 100


def classify(title, description, tags):
    """(category, "inferred" | "unverified") from the title, then the tags, then the start of the description."""
    for category, pattern in TITLE_RULES:
        if re.search(pattern, title, re.IGNORECASE):
            return category, "inferred"
    lowered = {tag.lower() for tag in tags}
    for category, names in TAG_RULES:
        if lowered & names:
            return category, "inferred"
    for category, pattern in WORD_RULES:
        if re.search(pattern, description[:600], re.IGNORECASE):
            return category, "inferred"
    return "unclassified", "unverified"


def squash(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def repository_matches(title, repo, manifest):
    """Whether a repository found in a description is the source of this item and not a MOD it merely mentions."""
    wanted = squash(title)
    if len(wanted) < 4:
        return False
    for candidate in (repo.split("/")[1], manifest.get("id") or "", manifest.get("name") or ""):
        c = squash(candidate)
        if len(c) >= 4 and (c in wanted or wanted in c):
            return True
    return False


def manifest_info(item_id, title, installed, repositories):
    """(manifestIds or None, source or None, repository or None) from files on disk, else from a repository."""
    ids = [value for value in installed.get(item_id, []) if re.match(r"^[A-Za-z0-9._-]{1,100}$", value)]
    if ids:
        return ids, "installed", None
    for repo in repositories.get("items", {}).get(item_id, []):
        found = repositories.get("manifests", {}).get(repo, [])
        mine = [m for m in found if repository_matches(title, repo, m)]
        if not mine and len(found) == 1 and squash(repo.split("/")[1]) and repository_matches(title, repo, {}):
            mine = found
        mine = [m["id"] for m in mine if re.match(r"^[A-Za-z0-9._-]{1,100}$", m["id"])]
        if mine:
            return sorted(set(mine)), "repository", repo
    return None, None, None


def clean_name(title, item_id):
    name = re.sub(r"[\x00-\x1f\x7f]", " ", title or "").strip()
    name = re.sub(r"\s+", " ", name)[:NAME_LIMIT].strip()
    return name or f"Workshop {item_id}"


def build_entry(item, installed, repositories):
    item_id = item["publishedfileid"]
    tags = [t["tag"] for t in item.get("tags", []) if isinstance(t, dict) and "tag" in t]
    category, status = classify(item.get("title", ""), item.get("description", ""), tags)
    ids, source, repo = manifest_info(item_id, item.get("title", ""), installed, repositories)
    sources = {"steamWorkshop": {"publishedFileId": item_id}}
    if repo:
        sources["github"] = {"repository": repo}
    entry = {"id": f"ws-{item_id}", "name": clean_name(item.get("title"), item_id), "category": category,
             "classification": status, "classifiedBy": "rules", "manifestIds": ids}
    if source:
        entry["manifestSource"] = source
        # Read from the item's own files: certain. Found in a repository by name: a guess. Both are apart from the category.
        entry["manifestStatus"] = "confirmed" if source == "installed" else "inferred"
    entry["sources"] = sources
    return entry


def top_items(details, order, limit):
    chosen = []
    for item_id in order:
        item = details.get(item_id)
        if (item and item.get("result") == 1 and item.get("consumer_app_id") == APP and item.get("visibility") == 0
                and not item.get("banned")):
            chosen.append(item)
    return chosen[:limit]


def merge(text, registry, entries, today):
    """The new text of registry.json: existing text untouched, entries appended to "mods", "updated" set to today."""
    have = {m.get("sources", {}).get("steamWorkshop", {}).get("publishedFileId") for m in registry["mods"]}
    taken = {m["id"] for m in registry["mods"]}
    fresh = [e for e in entries if e["sources"]["steamWorkshop"]["publishedFileId"] not in have and e["id"] not in taken]
    newline = "\r\n" if "\r\n" in text else "\n"
    body = text.replace("\r\n", "\n")
    marker = '\n  ],\n  "recommendations"'
    at = body.index(marker)
    block = ",\n".join("\n".join("    " + line for line in json.dumps(e, ensure_ascii=False, indent=2).split("\n")) for e in fresh)
    body = body[:at] + (",\n" + block if fresh else "") + body[at:]
    body = re.sub(r'("updated": ")\d{4}-\d{2}-\d{2}(")', rf"\g<1>{today}\2", body, count=1)
    return body.replace("\n", newline), len(fresh)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--details", required=True)
    parser.add_argument("--ids", required=True)
    parser.add_argument("--installed")
    parser.add_argument("--repositories")
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--registry", default=str(ROOT / "registry.json"))
    parser.add_argument("--today", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    load = lambda path: json.loads(pathlib.Path(path).read_text(encoding="utf-8")) if path else {}
    details, order = load(args.details), load(args.ids)
    installed, repositories = load(args.installed), load(args.repositories)
    path = pathlib.Path(args.registry)
    with open(path, encoding="utf-8", newline="") as handle:
        text = handle.read()
    registry = json.loads(text)
    entries = [build_entry(item, installed, repositories) for item in top_items(details, order, args.limit)]
    new_text, added = merge(text, registry, entries, args.today)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(new_text)
    print(f"{len(entries)} items read, {added} added")
    return 0


if __name__ == "__main__":
    sys.exit(main())
