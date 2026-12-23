"""python -I -B tests/test_apply.py: an AI's judgement is written as a judgement, never as something a person checked."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import apply_classification as app  # noqa: E402
import import_workshop as imp  # noqa: E402
import validate  # noqa: E402

RAW = (ROOT / "registry.json").read_text(encoding="utf-8")


def base():
    """The shipped file with two imported entries and one hand-checked entry that is also from the Workshop."""
    data = json.loads(RAW)
    item = lambda i, title, tags=(): {"publishedfileid": i, "title": title, "description": "", "tags": [{"tag": t} for t in tags]}  # noqa: E731
    entries = [imp.build_entry(item("900001", "Alpha", ["Cards"]), {}, {}), imp.build_entry(item("900002", "Beta"), {}, {})]
    text, _ = imp.merge(RAW, data, entries, "2030-01-01")
    return text


def run(results):
    text = base()
    new, changed = app.apply(text, json.loads(text), results, "2030-01-02")
    return text, new, changed


class Apply(unittest.TestCase):
    def test_a_sure_judgement_is_an_ai_judgement_and_never_confirmed(self):
        _, new, changed = run([{"id": "ws-900001", "category": "content", "secondary": ["audio", "content", "bogus"],
                                "confidence": "high", "syncSuggestion": "shared", "reason": "新しいカードを追加する。"}])
        data = json.loads(new)
        entry = next(m for m in data["mods"] if m["id"] == "ws-900001")
        self.assertEqual(changed, 1)
        self.assertEqual((entry["category"], entry["classification"], entry["classifiedBy"], entry["confidence"]),
                         ("content", "inferred", "ai", "high"))
        self.assertEqual(entry["secondaryCategories"], ["audio"])
        self.assertEqual(entry["suggestedSyncPolicy"], "shared")
        self.assertNotIn("syncPolicy", entry)
        self.assertEqual(entry["reason"], {"ja": "新しいカードを追加する。"})
        self.assertEqual(validate.validate(data), [])

    def test_a_judgement_the_ai_was_not_sure_of_is_not_made(self):
        _, new, _ = run([{"id": "ws-900001", "category": "content", "secondary": ["audio"], "confidence": "low",
                          "syncSuggestion": "shared", "reason": "説明が空。"},
                         {"id": "ws-900002", "category": "unclassified", "confidence": "high", "syncSuggestion": "shared"}])
        data = json.loads(new)
        for ident in ("ws-900001", "ws-900002"):
            entry = next(m for m in data["mods"] if m["id"] == ident)
            self.assertEqual((entry["category"], entry["classification"], entry["classifiedBy"]), ("unclassified", "unverified", "ai"))
            for key in ("confidence", "secondaryCategories", "suggestedSyncPolicy", "syncPolicy"):
                self.assertNotIn(key, entry)
        self.assertEqual(validate.validate(data), [])

    def test_hand_checked_and_older_entries_are_untouched_byte_for_byte(self):
        text, new, _ = run([{"id": i, "category": "audio", "confidence": "high", "syncSuggestion": "local", "reason": "x"}
                            for i in ("ws-900001", "ws-900002", "ModConfig", "BetterModMenu")])
        head = text[:text.index('    {\n      "id": "ws-')]
        self.assertTrue(new.startswith(head.replace('"updated": "2030-01-01"', '"updated": "2030-01-02"')))
        old = json.loads(text)["mods"]
        self.assertEqual(json.loads(new)["mods"][:len(old) - 2], old[:-2])
        self.assertEqual(json.loads(new)["recommendations"], json.loads(text)["recommendations"])

    def test_a_confirmed_entry_with_a_ws_id_is_left_alone(self):
        data = json.loads(base())
        entry = next(m for m in data["mods"] if m["id"] == "ws-900001")
        entry.update(classification="confirmed", classifiedBy="human", category="voice")
        entry.pop("manifestStatus", None)
        self.assertEqual(app.judge(entry, {"category": "audio", "confidence": "high"}, "ja"), entry)

    def test_running_twice_gives_the_same_text(self):
        res = [{"id": "ws-900001", "category": "interface", "confidence": "medium", "syncSuggestion": "local", "reason": "r"}]
        _, once, _ = run(res)
        again, changed = app.apply(once, json.loads(once), res, "2030-01-02")
        self.assertEqual((again, changed), (once, 0))

    def test_no_judgement_makes_anything_required(self):
        res = [{"id": "ws-900001", "category": "content", "confidence": "high", "syncSuggestion": "shared", "reason": "r"}]
        data = json.loads(run(res)[1])
        for m in data["mods"]:
            if m["id"].startswith("ws-"):
                self.assertNotIn("syncPolicy", m)


class Shared(unittest.TestCase):
    def mods(self, a_category, b_category, ids_a=("X", "Y"), ids_b=("X", "Y")):
        def entry(ident, category, ids):
            return {"id": ident, "name": ident, "category": category, "classification": "inferred", "classifiedBy": "ai",
                    "manifestIds": list(ids), "manifestSource": "repository", "manifestStatus": "inferred",
                    "sources": {"steamWorkshop": {"publishedFileId": ident[3:]}, "github": {"repository": "o/r"}}}
        return [entry("ws-1", a_category, ids_a), entry("ws-2", b_category, ids_b)]

    def test_one_repository_for_two_items_that_differ_is_not_known(self):
        out = app.unshare_repository_ids(self.mods("gameplay", "content"))
        self.assertEqual([m["manifestIds"] for m in out], [None, None])
        for m in out:
            self.assertNotIn("manifestSource", m)
            self.assertNotIn("manifestStatus", m)
            self.assertEqual(m["sources"]["github"]["repository"], "o/r")

    def test_two_branches_of_one_mod_that_agree_are_left_alone(self):
        mods = self.mods("content", "content")
        self.assertEqual(app.unshare_repository_ids(mods), mods)

    def test_different_mods_of_one_repository_are_left_alone(self):
        mods = self.mods("content", "library", ("A",), ("B",))
        self.assertEqual(app.unshare_repository_ids(mods), mods)


class Rules(unittest.TestCase):
    def check(self, change):
        data = json.loads(base())
        entry = next(m for m in data["mods"] if m["id"] == "ws-900001")
        change(entry)
        return validate.validate(data)

    def test_refuses(self):
        cases = {
            "an AI judgement that is confirmed": lambda e: e.update(classifiedBy="ai", classification="confirmed"),
            "a person's judgement that is a guess": lambda e: e.update(classifiedBy="human"),
            "unknown judge": lambda e: e.update(classifiedBy="robot"),
            "confidence on a rules guess": lambda e: e.update(confidence="high"),
            "bad confidence": lambda e: e.update(classifiedBy="ai", confidence="low"),
            "secondary equal to the main category": lambda e: e.update(secondaryCategories=[e["category"]]),
            "three secondaries": lambda e: e.update(secondaryCategories=["audio", "voice", "interface"]),
            "unknown secondary": lambda e: e.update(secondaryCategories=["bogus"]),
            "bad proposal": lambda e: e.update(suggestedSyncPolicy="required"),
            "a proposal on an unverified entry": lambda e: e.update(classification="unverified", category="unclassified", suggestedSyncPolicy="shared"),
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.check(change), [])

    def test_accepts(self):
        self.assertEqual(self.check(lambda e: e.update(classifiedBy="ai", confidence="medium", secondaryCategories=["audio"],
                                                       suggestedSyncPolicy="optional")), [])


class Shipped(unittest.TestCase):
    def test_every_imported_entry_says_who_judged_it(self):
        for m in json.loads(RAW)["mods"]:
            if m["id"].startswith("ws-"):
                self.assertIn(m.get("classifiedBy"), ("ai", "rules"))
                self.assertNotIn("syncPolicy", m)
                self.assertNotEqual(m["classification"], "confirmed")


if __name__ == "__main__":
    unittest.main()
