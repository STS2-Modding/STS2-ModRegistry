"""Checks registry.json without any package: python tools/validate.py [registry.json]

Exit code 0 when the file is valid, 1 otherwise. The rules are those of schema/registry.schema.json plus what a schema
cannot say: ids are unique and every localized text has the baseLanguage. Languages are never listed here: any language
tag is accepted.
"""
import json
import pathlib
import re
import sys

CATEGORIES = {"gameplay", "content", "library", "compatibility", "character-skin", "card-skin", "voice", "audio", "interface",
              "utility", "unclassified"}
SYNC_POLICIES = {"shared", "optional", "local"}
CLASSIFICATIONS = {"confirmed", "inferred", "unverified"}
MANIFEST_SOURCES = {"installed", "repository"}
CLASSIFIED_BY = {"human", "ai", "rules"}
CONFIDENCES = {"high", "medium"}
SEVERITIES = {"critical", "recommended", "optional"}
KINDS = {"mod", "patch", "plugin"}
ID = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
LANG = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]+)*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VERSION = re.compile(r"^(<=|>=|<|>|=)?[vV]?\d+(\.\d+){0,3}(-[0-9A-Za-z.]+)?(\+[0-9A-Za-z.]+)?$")
PLAIN_VERSION = re.compile(r"^[vV]?\d+(\.\d+){0,3}(-[0-9A-Za-z.]+)?(\+[0-9A-Za-z.]+)?$")
RELEASE_PAGE = re.compile(r"^https://github\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/releases(/[^ ?#]*)?$")
REPOSITORY = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
NUMBER = re.compile(r"^\d{1,20}$")
MAX_TEXT = 300
SOURCE_URL_PREFIX = {"steamWorkshop": "https://steamcommunity.com/", "nexus": "https://www.nexusmods.com/"}


def check_versions(text, where, errors):
    parts = text.split() if isinstance(text, str) else []
    if not parts or len(text) > 100 or not all(VERSION.match(part) for part in parts):
        errors.append(f"{where}: version range {text!r} cannot be read")


def numbers(version):
    """The numeric part of a version as a comparable tuple of four numbers."""
    parts = [int(n) for n in re.split(r"[-+]", version.lstrip("vV"))[0].split(".")]
    return tuple((parts + [0, 0, 0, 0])[:4])


def in_range(text, version):
    """Whether the version satisfies every comparison of a range such as ">=1.0 <2.0"."""
    for part in text.split():
        op = re.match(r"^(<=|>=|<|>|=)?", part).group(0)
        bound, actual = numbers(part[len(op):]), numbers(version)
        if not {"<": actual < bound, "<=": actual <= bound, ">": actual > bound, ">=": actual >= bound, "": actual == bound,
                "=": actual == bound}[op]:
            return False
    return True


def check_name(name, where, errors):
    if not isinstance(name, str) or not 1 <= len(name) <= 100:
        errors.append(f"{where}: name of 1 to 100 characters is required")


def check_id(value, where, errors):
    if not isinstance(value, str) or not ID.match(value):
        errors.append(f"{where}: id is missing or has characters other than letters, digits, . _ -")
        return False
    return True


def unknown(item, allowed, where, errors):
    for key in item:
        if key not in allowed:
            errors.append(f"{where}: unknown field {key!r}")


def check_text(text, where, errors, base):
    """Localized text: {language tag: text}. It must hold the baseLanguage; other languages are free."""
    if not isinstance(text, dict) or not text:
        errors.append(f"{where}: an object of language tag to text is required")
        return
    for lang, value in text.items():
        if not LANG.match(lang):
            errors.append(f"{where}: {lang!r} is not a language tag")
        if not isinstance(value, str) or not value.strip() or len(value) > MAX_TEXT:
            errors.append(f"{where}.{lang}: text of 1 to {MAX_TEXT} characters is required")
    if isinstance(base, str) and base not in text:
        errors.append(f"{where}: the baseLanguage {base!r} is missing")


def check_sources(sources, where, errors):
    if not isinstance(sources, dict):
        errors.append(f"{where}: not an object")
        return
    unknown(sources, {"steamWorkshop", "nexus", "github"}, where, errors)
    for key, number in (("steamWorkshop", "publishedFileId"), ("nexus", "modId")):
        item = sources.get(key)
        if item is None:
            continue
        here = f"{where}.{key}"
        if not isinstance(item, dict):
            errors.append(f"{here}: not an object")
            continue
        unknown(item, {number, "url"}, here, errors)
        if not isinstance(item.get(number), str) or not NUMBER.match(item[number]):
            errors.append(f"{here}: {number} must be a string of digits")
        if "url" in item:
            url = item["url"]
            if not (isinstance(url, str) and url.startswith(SOURCE_URL_PREFIX[key]) and len(url) <= 300 and " " not in url):
                errors.append(f"{here}: url must be an https address starting with {SOURCE_URL_PREFIX[key]}")
    github = sources.get("github")
    if github is not None:
        if not isinstance(github, dict):
            errors.append(f"{where}.github: not an object")
        else:
            unknown(github, {"repository"}, f"{where}.github", errors)
            if not isinstance(github.get("repository"), str) or not REPOSITORY.match(github["repository"]):
                errors.append(f"{where}.github: repository must be owner/name")


def check_target_list(targets, where, errors, versions_required):
    if not isinstance(targets, list) or not 1 <= len(targets) <= 4:
        errors.append(f"{where}: 1 to 4 entries are required")
        return
    for t, target in enumerate(targets):
        here = f"{where}[{t}]"
        if not isinstance(target, dict):
            errors.append(f"{here}: not an object")
            continue
        unknown(target, {"id", "versions"}, here, errors)
        check_id(target.get("id"), here, errors)
        if "versions" in target:
            check_versions(target["versions"], f"{here}.versions", errors)
        elif versions_required:
            errors.append(f"{here}: versions is required")


def check_latest(latest, kind, accepted, where, errors, base):
    """The newest release of the recommended item: what it is and what it works with."""
    if not isinstance(latest, dict):
        errors.append(f"{where}: not an object")
        return
    unknown(latest, {"version", "releasePage", "game", "targets", "pluginApi", "severity", "reason"}, where, errors)
    version = latest.get("version")
    if not isinstance(version, str) or len(version) > 50 or not PLAIN_VERSION.match(version):
        errors.append(f"{where}.version: a plain version such as 1.2.3 is required")
        version = None
    page = latest.get("releasePage")
    if "releasePage" in latest and not (isinstance(page, str) and len(page) <= 300 and ".." not in page and RELEASE_PAGE.match(page)):
        errors.append(f"{where}.releasePage: must be an https://github.com/<owner>/<repository>/releases page")
    for key in ("game", "pluginApi"):
        if key in latest:
            check_versions(latest[key], f"{where}.{key}", errors)
    if "pluginApi" in latest and kind != "plugin":
        errors.append(f"{where}.pluginApi: only a plugin has a plugin API range")
    if "targets" in latest:
        if latest["targets"] == []:
            pass
        else:
            check_target_list(latest["targets"], f"{where}.targets", errors, False)
    if "severity" in latest and latest["severity"] not in SEVERITIES:
        errors.append(f"{where}.severity: must be one of {sorted(SEVERITIES)}")
    if "reason" in latest:
        check_text(latest["reason"], f"{where}.reason", errors, base)
    if version and isinstance(accepted, str) and all(VERSION.match(p) for p in accepted.split()) and not in_range(accepted, version):
        errors.append(f"{where}.version: the latest version must be one that recommend.versions accepts")


def check_identity(mod, where, errors):
    """The registry id is the entry's own name. The MOD's manifest ids are separate: a list, or null when not known.
    An entry without the field is an older one whose id is also the manifest id."""
    if "manifestIds" in mod:
        ids = mod["manifestIds"]
        if ids is not None:
            if not (isinstance(ids, list) and 1 <= len(ids) <= 8 and len(set(ids)) == len(ids) and all(
                    isinstance(i, str) and ID.match(i) for i in ids)):
                errors.append(f"{where}: manifestIds must be null or 1 to 8 different ids")
            elif mod.get("manifestSource") not in MANIFEST_SOURCES:
                errors.append(f"{where}: manifestSource must be one of {sorted(MANIFEST_SOURCES)} when manifestIds is given")
            elif mod.get("manifestStatus") not in CLASSIFICATIONS:
                errors.append(f"{where}: manifestStatus (confirmed, inferred or unverified) is required when manifestIds is given")
        elif "manifestSource" in mod or mod.get("manifestStatus", "unverified") != "unverified":
            errors.append(f"{where}: manifestSource and a manifestStatus other than unverified are only for known manifestIds")
        if not (isinstance(mod.get("sources"), dict) and "steamWorkshop" in mod["sources"]) and not ids:
            errors.append(f"{where}: an entry with unknown manifestIds needs a Steam Workshop source to be found by")
    elif "manifestSource" in mod or "manifestStatus" in mod:
        errors.append(f"{where}: manifestSource and manifestStatus need manifestIds")
    status = mod.get("classification", "confirmed")
    if status not in CLASSIFICATIONS:
        errors.append(f"{where}: classification must be one of {sorted(CLASSIFICATIONS)}")
    elif status != "confirmed" and "syncPolicy" in mod:
        errors.append(f"{where}: an entry that is not confirmed cannot have a syncPolicy")
    elif status == "unverified" and mod.get("category", "unclassified") != "unclassified":
        errors.append(f"{where}: an unverified entry has no category")
    # Left out: a confirmed entry was checked by a person, any other was guessed by word rules.
    by = mod.get("classifiedBy", "human" if status == "confirmed" else "rules")
    if by not in CLASSIFIED_BY:
        errors.append(f"{where}: classifiedBy must be one of {sorted(CLASSIFIED_BY)}")
    elif (by == "human") != (status == "confirmed"):
        errors.append(f"{where}: only a confirmed entry is classified by a human, and an AI or word-rule judgement is never confirmed")
    if "confidence" in mod and (mod["confidence"] not in CONFIDENCES or by != "ai"):
        errors.append(f"{where}: confidence is high or medium, and only for an AI judgement")
    if "secondaryCategories" in mod:
        extra = mod["secondaryCategories"]
        if not (isinstance(extra, list) and 1 <= len(extra) <= 2 and len(set(extra)) == len(extra) and all(
                c in CATEGORIES and c != "unclassified" and c != mod.get("category") for c in extra)):
            errors.append(f"{where}: secondaryCategories is 1 or 2 different categories other than the main one")
        elif status != "inferred":
            errors.append(f"{where}: secondaryCategories only go with an inferred category")
    if "suggestedSyncPolicy" in mod:
        if mod["suggestedSyncPolicy"] not in SYNC_POLICIES:
            errors.append(f"{where}: suggestedSyncPolicy must be one of {sorted(SYNC_POLICIES)}")
        elif status == "confirmed" or by == "human":
            errors.append(f"{where}: a proposed sync policy is for entries that are not confirmed")
        elif status == "unverified":
            errors.append(f"{where}: an unverified entry has nothing to propose a sync policy for")
    if status != "confirmed":
        # Readers that only know the registry id (version 1.0 of DPS) match it against manifest ids. An id of this shape
        # cannot be one, so such a reader never takes a guess for a MOD it has installed.
        item = (mod.get("sources") or {}).get("steamWorkshop") if isinstance(mod.get("sources"), dict) else None
        if not (isinstance(mod.get("id"), str) and re.match(r"^ws-\d{1,20}$", mod["id"]) and isinstance(item, dict)
                and mod["id"] == "ws-" + str(item.get("publishedFileId"))):
            errors.append(f"{where}: an entry that is not confirmed has the id ws-<Steam Workshop item id> of its own item")


def check_mods(mods, base, errors):
    seen = set()
    workshop = set()
    for index, mod in enumerate(mods):
        where = f"mods[{index}]"
        if not isinstance(mod, dict):
            errors.append(f"{where}: not an object")
            continue
        unknown(mod, {"id", "name", "category", "syncPolicy", "sources", "versions", "reason", "verifiedGame", "classification",
                      "manifestIds", "manifestSource", "manifestStatus", "classifiedBy", "confidence", "secondaryCategories",
                      "suggestedSyncPolicy"}, where, errors)
        check_identity(mod, where, errors)
        if check_id(mod.get("id"), where, errors):
            if mod["id"] in seen:
                errors.append(f"{where}: id {mod['id']!r} is listed twice")
            seen.add(mod["id"])
        check_name(mod.get("name"), where, errors)
        if "category" in mod and mod["category"] not in CATEGORIES:
            errors.append(f"{where}: category must be one of {sorted(CATEGORIES)}")
        if "syncPolicy" in mod and mod["syncPolicy"] not in SYNC_POLICIES:
            errors.append(f"{where}: syncPolicy must be one of {sorted(SYNC_POLICIES)}")
        if "sources" in mod:
            check_sources(mod["sources"], f"{where}.sources", errors)
            item = mod["sources"].get("steamWorkshop") if isinstance(mod["sources"], dict) else None
            if isinstance(item, dict) and isinstance(item.get("publishedFileId"), str):
                if item["publishedFileId"] in workshop:
                    errors.append(f"{where}: Steam Workshop item {item['publishedFileId']} is listed twice")
                workshop.add(item["publishedFileId"])
        if "versions" in mod:
            check_versions(mod["versions"], f"{where}.versions", errors)
        if "reason" in mod:
            check_text(mod["reason"], f"{where}.reason", errors, base)
        if "verifiedGame" in mod and not (isinstance(mod["verifiedGame"], list) and all(
                isinstance(v, str) and 0 < len(v) <= 50 for v in mod["verifiedGame"])):
            errors.append(f"{where}: verifiedGame must be a list of version strings")


def check_recommendations(recommendations, base, errors):
    seen = set()
    for index, rec in enumerate(recommendations):
        where = f"recommendations[{index}]"
        if not isinstance(rec, dict):
            errors.append(f"{where}: not an object")
            continue
        unknown(rec, {"id", "targets", "game", "recommend", "severity", "reason", "fixedIn"}, where, errors)
        if check_id(rec.get("id"), where, errors):
            if rec["id"] in seen:
                errors.append(f"{where}: id {rec['id']!r} is listed twice")
            seen.add(rec["id"])
        targets = rec.get("targets")
        if not isinstance(targets, list) or not 1 <= len(targets) <= 4:
            errors.append(f"{where}: 1 to 4 targets are required")
        else:
            for t, target in enumerate(targets):
                here = f"{where}.targets[{t}]"
                if not isinstance(target, dict):
                    errors.append(f"{here}: not an object")
                    continue
                unknown(target, {"id", "versions"}, here, errors)
                check_id(target.get("id"), here, errors)
                if "versions" in target:
                    check_versions(target["versions"], f"{here}.versions", errors)
        if "game" in rec:
            check_versions(rec["game"], f"{where}.game", errors)
        what = rec.get("recommend")
        here = f"{where}.recommend"
        if not isinstance(what, dict):
            errors.append(f"{here}: required object")
        else:
            unknown(what, {"id", "name", "kind", "versions", "sources", "latest"}, here, errors)
            check_id(what.get("id"), here, errors)
            check_name(what.get("name"), here, errors)
            if what.get("kind") not in KINDS:
                errors.append(f"{here}: kind must be one of {sorted(KINDS)}")
            if "versions" in what:
                check_versions(what["versions"], f"{here}.versions", errors)
            if "sources" in what:
                check_sources(what["sources"], f"{here}.sources", errors)
            if "latest" in what:
                check_latest(what["latest"], what.get("kind"), what.get("versions"), f"{here}.latest", errors, base)
        if "fixedIn" in rec:
            check_target_list(rec["fixedIn"], f"{where}.fixedIn", errors, True)
        if rec.get("severity") not in SEVERITIES:
            errors.append(f"{where}: severity must be one of {sorted(SEVERITIES)}")
        check_text(rec.get("reason"), f"{where}.reason", errors, base)


def manifest_ids(mod):
    """The manifest ids an entry stands for: its own id when it is an older entry, else what it lists (maybe nothing)."""
    ids = mod.get("manifestIds", [mod.get("id")])
    return [i for i in ids if isinstance(i, str)] if isinstance(ids, list) else []


def sureness(mod):
    """How sure a finding by manifest id is: the less sure of the category and the manifest ids. 0 confirmed, 1 inferred, 2 not."""
    order = {"confirmed": 0, "inferred": 1, "unverified": 2}
    category = order.get(mod.get("classification", "confirmed"), 2)
    ids = order.get(mod.get("manifestStatus", "confirmed" if "manifestIds" not in mod else "unverified"), 2)
    return max(category, ids)


def needs_review(data):
    """Ids of the entries that contradict each other: the most certain entries for one manifest id disagree about the
    category or the policy. The order of the file never settles that."""
    groups = {}
    for mod in data.get("mods", []):
        for ident in manifest_ids(mod):
            groups.setdefault(ident.lower(), []).append(mod)
    flagged = []
    for ident, mods in groups.items():
        top = min(sureness(m) for m in mods)
        best = [m for m in mods if sureness(m) == top]
        if len({(m.get("category", "unclassified"), m.get("syncPolicy")) for m in best}) > 1:
            flagged.extend(m["id"] for m in best if m["id"] not in flagged)
    return flagged


def validate(data):
    errors = []
    if not isinstance(data, dict):
        return ["the file is not an object"]
    unknown(data, {"$schema", "schema", "updated", "baseLanguage", "mods", "recommendations"}, "root", errors)
    if data.get("schema") != 1:
        errors.append("schema must be 1")
    if not isinstance(data.get("updated"), str) or not DATE.match(data["updated"]):
        errors.append("updated must be YYYY-MM-DD")
    base = data.get("baseLanguage")
    if not isinstance(base, str) or not LANG.match(base):
        errors.append("baseLanguage must be a language tag")
        base = None
    mods, recommendations = data.get("mods"), data.get("recommendations")
    if not isinstance(mods, list) or not isinstance(recommendations, list):
        return errors + ["mods and recommendations must be lists"]
    check_mods(mods, base, errors)
    check_recommendations(recommendations, base, errors)
    return errors


def main():
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1] / "registry.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"cannot read {path}: {error}")
        return 1
    errors = validate(data)
    for error in errors:
        print(error)
    if not errors:
        review = needs_review(data)
        if review:
            print(f"{len(review)} entries need review (they disagree with another entry for the same MOD); readers give no answer for them")
    print("valid" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
