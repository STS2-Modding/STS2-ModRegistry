"""python -I -B tests/test_import.py: what the Workshop import writes, and what it leaves alone."""
import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import import_workshop as imp  # noqa: E402
import validate  # noqa: E402

RAW = (ROOT / "registry.json").read_text(encoding="utf-8")


def item(item_id, title, description="", tags=()):
    return {"publishedfileid": item_id, "title": title, "description": description, "tags": [{"tag": t} for t in tags],
            "result": 1, "consumer_app_id": imp.APP, "visibility": 0}


class Classify(unittest.TestCase):
    def test_tags_decide_and_stay_unconfirmed(self):
        self.assertEqual(imp.classify("Foo", "", ["Characters", "Audio"]), ("content", "inferred"))
        self.assertEqual(imp.classify("Foo", "", ["Tools & APIs"]), ("library", "inferred"))
        self.assertEqual(imp.classify("Foo", "", ["Cosmetics"]), ("character-skin", "inferred"))

    def test_title_words_come_first(self):
        self.assertEqual(imp.classify("Silent Skin Pack", "", ["Characters"])[0], "character-skin")
        self.assertEqual(imp.classify("MinionLib", "", [])[0], "library")

    def test_nothing_to_go_on_is_unverified(self):
        self.assertEqual(imp.classify("DaveMod", "a mod", []), ("unclassified", "unverified"))

    def test_never_confirmed(self):
        for title, tags in (("A", ["Characters"]), ("B", []), ("C Lib", [])):
            self.assertIn(imp.classify(title, "", tags)[1], ("inferred", "unverified"))


class Entries(unittest.TestCase):
    def test_registry_id_is_separate_from_manifest_ids(self):
        entry = imp.build_entry(item("111", "Foo"), {"111": ["FooMod", "FooExtra"]}, {})
        self.assertEqual(entry["id"], "ws-111")
        self.assertEqual(entry["manifestIds"], ["FooMod", "FooExtra"])
        self.assertEqual(entry["manifestSource"], "installed")
        self.assertEqual(entry["manifestStatus"], "confirmed")
        self.assertEqual(entry["sources"]["steamWorkshop"]["publishedFileId"], "111")
        self.assertNotIn("syncPolicy", entry)

    def test_unknown_manifest_id_is_null(self):
        entry = imp.build_entry(item("222", "Bar"), {}, {})
        self.assertIsNone(entry["manifestIds"])
        self.assertNotIn("manifestSource", entry)
        self.assertNotIn("manifestStatus", entry)

    def test_repository_is_used_only_when_it_is_this_mod(self):
        repos = {"items": {"333": ["x/BazMod", "x/BaseLib"]},
                 "manifests": {"x/BazMod": [{"id": "BazMod", "name": "Baz"}], "x/BaseLib": [{"id": "BaseLib", "name": "BaseLib"}]}}
        entry = imp.build_entry(item("333", "Baz Mod"), {}, repos)
        self.assertEqual(entry["manifestIds"], ["BazMod"])
        self.assertEqual(entry["sources"]["github"]["repository"], "x/BazMod")
        self.assertEqual((entry["manifestSource"], entry["manifestStatus"]), ("repository", "inferred"))  # a guess, apart from the category
        other = imp.build_entry(item("334", "Something Else"), {}, {"items": {"334": ["x/BaseLib"]}, "manifests": repos["manifests"]})
        self.assertIsNone(other["manifestIds"])

    def test_long_or_odd_titles_are_made_usable(self):
        self.assertEqual(len(imp.build_entry(item("5", "x" * 300), {}, {})["name"]), imp.NAME_LIMIT)
        self.assertEqual(imp.build_entry(item("6", "  \n "), {}, {})["name"], "Workshop 6")

    def test_only_visible_mods_of_this_game_are_taken(self):
        other = dict(item("7", "Other"), consumer_app_id=1)
        hidden = dict(item("8", "Hidden"), visibility=2)
        details = {i["publishedfileid"]: i for i in (item("9", "Fine"), other, hidden)}
        self.assertEqual([i["publishedfileid"] for i in imp.top_items(details, ["7", "8", "9"], 10)], ["9"])
        self.assertEqual(len(imp.top_items(details, ["9", "7"], 0)), 0)


class Merge(unittest.TestCase):
    def merged(self, items):
        entries = [imp.build_entry(i, {}, {}) for i in items]
        return imp.merge(RAW, json.loads(RAW), entries, "2030-01-02")

    def test_existing_text_is_untouched_and_the_result_is_valid(self):
        text, added = self.merged([item("900001", "New One", tags=["Cards"])])
        self.assertEqual(added, 1)
        data = json.loads(text)
        self.assertEqual(validate.validate(data), [])
        self.assertEqual(data["updated"], "2030-01-02")
        before = json.loads(RAW)["mods"]
        self.assertEqual(data["mods"][:len(before)], before)
        self.assertEqual(data["recommendations"], json.loads(RAW)["recommendations"])

    def test_an_item_that_is_already_listed_is_skipped(self):
        known = next(m for m in json.loads(RAW)["mods"] if "steamWorkshop" in m.get("sources", {}))
        wid = known["sources"]["steamWorkshop"]["publishedFileId"]
        text, added = self.merged([item(wid, "Changed Name")])
        self.assertEqual(added, 0)
        again = next(m for m in json.loads(text)["mods"] if m["id"] == known["id"])
        self.assertEqual(again, known)

    def test_running_twice_adds_nothing_more(self):
        text, _ = self.merged([item("900002", "Two")])
        data = json.loads(text)
        entries = [imp.build_entry(item("900002", "Two"), {}, {})]
        _, added = imp.merge(text, data, entries, "2030-01-03")
        self.assertEqual(added, 0)


class Rules(unittest.TestCase):
    def check(self, change):
        data = json.loads(RAW)
        entry = next(m for m in data["mods"] if m["id"].startswith("ws-") and m["manifestIds"])
        change(entry, data)
        return validate.validate(data)

    def test_refuses(self):
        cases = {
            "policy on an unconfirmed entry": lambda e, d: e.update(syncPolicy="shared"),
            "category on an unverified entry": lambda e, d: e.update(classification="unverified", category="content"),
            "unknown classification": lambda e, d: e.update(classification="sure"),
            "empty manifestIds": lambda e, d: e.update(manifestIds=[]),
            "same manifest id twice": lambda e, d: e.update(manifestIds=["A", "A"]),
            "bad manifest id": lambda e, d: e.update(manifestIds=["a b"]),
            "manifestIds without a source": lambda e, d: e.pop("manifestSource"),
            "manifestIds without a status": lambda e, d: e.pop("manifestStatus"),
            "unknown manifestStatus": lambda e, d: e.update(manifestStatus="sure"),
            "a status without ids": lambda e, d: e.update(manifestIds=None, manifestSource=None) or e.pop("manifestSource"),
            "unconfirmed entry with another kind of id": lambda e, d: e.update(id="Mine"),
            "unconfirmed entry named after another item": lambda e, d: e.update(id="ws-1"),
            "unknown manifestSource": lambda e, d: e.update(manifestSource="guess"),
            "unknown id and no Workshop item": lambda e, d: e.update(manifestIds=None, sources={"github": {"repository": "a/b"}}),
            "the same Workshop item twice": lambda e, d: d["mods"].append(copy.deepcopy(e) | {"id": "ws-other"}),
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.check(change), [])

    def test_accepts(self):
        self.assertEqual(self.check(lambda e, d: (e.update(manifestIds=None), e.pop("manifestSource"), e.pop("manifestStatus"))), [])
        self.assertEqual(self.check(lambda e, d: e.update(manifestIds=["A", "B"])), [])
        self.assertEqual(self.check(lambda e, d: d["mods"].append(copy.deepcopy(e) | {"id": "ws-999", "sources": {
            "steamWorkshop": {"publishedFileId": "999"}}})), [])  # the same MOD from another Workshop item


class Review(unittest.TestCase):
    def entry(self, ident, item, ids, category, status="inferred", manifest="confirmed"):
        return {"id": ident, "name": ident, "category": category, "classification": status, "manifestIds": ids,
                "manifestSource": "installed", "manifestStatus": manifest, "sources": {"steamWorkshop": {"publishedFileId": item}}}

    def flagged(self, *mods):
        return validate.needs_review({"mods": list(mods)})

    def test_entries_that_disagree_need_review_whatever_the_order(self):
        a, b = self.entry("ws-1", "1", ["Same"], "content"), self.entry("ws-2", "2", ["Same"], "audio")
        self.assertEqual(sorted(self.flagged(a, b)), ["ws-1", "ws-2"])
        self.assertEqual(sorted(self.flagged(b, a)), ["ws-1", "ws-2"])

    def test_agreeing_or_more_certain_entries_are_fine(self):
        a = self.entry("ws-1", "1", ["Same"], "content")
        self.assertEqual(self.flagged(a, self.entry("ws-2", "2", ["Same"], "content")), [])
        self.assertEqual(self.flagged(a, {"id": "Same", "name": "Same", "category": "audio", "syncPolicy": "optional"}), [])

    def test_manifest_ids_and_category_are_judged_apart(self):
        sure = self.entry("ws-1", "1", ["Same"], "content", status="confirmed", manifest="inferred")
        guess = self.entry("ws-2", "2", ["Same"], "audio", status="confirmed", manifest="confirmed")
        # Both categories are confirmed, but the first one's manifest id is only a guess: the second is more certain.
        self.assertEqual(self.flagged(sure, guess), [])
        self.assertEqual(validate.sureness(sure), 1)
        self.assertEqual(validate.sureness(guess), 0)

    def test_shipped_data_has_no_entry_to_review(self):
        self.assertEqual(validate.needs_review(json.loads(RAW)), [])


class OlderReaders(unittest.TestCase):
    """DPS 1.0 knows the registry id only: it takes an entry for an installed MOD when the id equals the MOD's manifest id.
    A guess must never be found that way."""

    def test_no_unconfirmed_entry_can_be_taken_for_a_manifest_id(self):
        data = json.loads(RAW)
        guesses = {m["id"].lower() for m in data["mods"] if m.get("classification", "confirmed") != "confirmed"}
        ids = set()
        for m in data["mods"]:
            ids |= {i.lower() for i in validate.manifest_ids(m)}
        for r in data["recommendations"]:
            ids |= {t["id"].lower() for t in r["targets"]} | {r["recommend"]["id"].lower()}
        self.assertEqual(guesses & ids, set())
        self.assertTrue(all(g.startswith("ws-") and g[3:].isdigit() for g in guesses))

    def test_an_older_reader_finds_what_it_found_before(self):
        data = json.loads(RAW)
        legacy = [m for m in data["mods"] if "manifestIds" not in m]
        self.assertGreaterEqual(len(legacy), 20)
        for m in legacy:
            self.assertEqual(m.get("classification", "confirmed"), "confirmed")
        self.assertTrue(all(m["id"] not in {x["id"] for x in data["mods"] if x not in legacy} for m in legacy))


class Shipped(unittest.TestCase):
    def test_every_imported_entry_is_unconfirmed_and_has_no_policy(self):
        for mod in json.loads(RAW)["mods"]:
            if mod["id"].startswith("ws-"):
                self.assertIn(mod["classification"], ("inferred", "unverified"))
                self.assertNotIn("syncPolicy", mod)
                self.assertIn("manifestIds", mod)
                if mod["manifestIds"]:
                    self.assertIn(mod["manifestStatus"], ("confirmed", "inferred", "unverified"))


if __name__ == "__main__":
    unittest.main()
