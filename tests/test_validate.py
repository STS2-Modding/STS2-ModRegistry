"""python -I -B tests/test_validate.py: the validator accepts the shipped data and refuses broken data; build_dist copies it."""
import copy
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_dist  # noqa: E402
import validate  # noqa: E402

GOOD = json.loads((ROOT / "registry.json").read_text(encoding="utf-8"))
REC = lambda d: d["recommendations"][0]  # noqa: E731
STEAM = lambda d: d["mods"][3]["sources"]["steamWorkshop"]  # noqa: E731  (ModConfig)
LATEST = lambda d: d["recommendations"][0]["recommend"]["latest"]  # noqa: E731
PLUGIN_LATEST = lambda d: d["recommendations"][-1]["recommend"]["latest"]  # noqa: E731
GITHUB = lambda d: d["mods"][0]["sources"]["github"]  # noqa: E731  (BetterModMenu)


def broken(change):
    data = copy.deepcopy(GOOD)
    change(data)
    return validate.validate(data)


class Validate(unittest.TestCase):
    def test_shipped_data_is_valid(self):
        self.assertEqual(validate.validate(GOOD), [])

    def test_other_languages_are_accepted(self):
        data = copy.deepcopy(GOOD)
        REC(data)["reason"]["pt-BR"] = "Texto."
        REC(data)["reason"]["tlh"] = "x"
        self.assertEqual(validate.validate(data), [])

    def test_base_language_is_not_fixed(self):
        data = copy.deepcopy(GOOD)
        data["baseLanguage"] = "fr"
        self.assertNotEqual(validate.validate(data), [])
        data["baseLanguage"] = "en"
        for item in data["mods"] + data["recommendations"]:
            if "reason" in item:
                # An entry with a reason in one language only (an AI's note) keeps it, now in the new base language.
                item["reason"]["en"] = item["reason"].pop("ja", "text")
        self.assertEqual(validate.validate(data), [])

    def test_refuses(self):
        cases = {
            "wrong schema": lambda d: d.update(schema=2),
            "no baseLanguage": lambda d: d.pop("baseLanguage"),
            "bad baseLanguage": lambda d: d.update(baseLanguage="Japanese"),
            "bad date": lambda d: d.update(updated="22-12-2026"),
            "unknown root field": lambda d: d.update(extra=1),
            "duplicate mod id": lambda d: d["mods"].append(copy.deepcopy(d["mods"][0])),
            "bad mod id": lambda d: d["mods"][0].update(id="a b"),
            "old category personal": lambda d: d["mods"][0].update(category="personal"),
            "bad syncPolicy": lambda d: d["mods"][0].update(syncPolicy="maybe"),
            "old share field": lambda d: d["mods"][0].update(share="on"),
            "bad version range": lambda d: REC(d)["targets"][0].update(versions="newer"),
            "no targets": lambda d: REC(d).update(targets=[]),
            "too many targets": lambda d: REC(d).update(targets=[{"id": "A"}] * 5),
            "bad severity": lambda d: REC(d).update(severity="urgent"),
            "unknown field": lambda d: REC(d).update(extra=1),
            "bad kind": lambda d: REC(d)["recommend"].update(kind="exe"),
            "duplicate recommendation": lambda d: d["recommendations"].append(copy.deepcopy(REC(d))),
            "reason is a plain string": lambda d: REC(d).update(reason="text"),
            "reason without baseLanguage": lambda d: REC(d).update(reason={"en": "text"}),
            "mod reason without baseLanguage": lambda d: d["mods"][0].update(reason={"en": "text"}),
            "bad language tag": lambda d: REC(d)["reason"].update({"Japanese": "x"}),
            "empty text": lambda d: REC(d)["reason"].update(en=" "),
            "text too long": lambda d: REC(d)["reason"].update(ja="x" * 301),
            "http steam url": lambda d: STEAM(d).update(url="http://steamcommunity.com/sharedfiles/filedetails/?id=1"),
            "wrong host steam url": lambda d: STEAM(d).update(url="https://example.com/"),
            "bad nexus url": lambda d: d["mods"][3]["sources"].update(nexus={"modId": "1", "url": "https://example.com/"}),
            "non-numeric publishedFileId": lambda d: STEAM(d).update(publishedFileId="abc"),
            "bad repository": lambda d: GITHUB(d).update(repository="no-slash"),
            "unknown source": lambda d: d["mods"][0]["sources"].update(gitlab={}),
            "unknown field in source": lambda d: GITHUB(d).update(url="https://github.com/a/b"),
            "recommend sources bad": lambda d: REC(d)["recommend"]["sources"]["github"].update(repository="x"),
            "name too long": lambda d: d["mods"][0].update(name="x" * 101),
            "latest without version": lambda d: LATEST(d).pop("version"),
            "latest version is a range": lambda d: LATEST(d).update(version=">=1.0.0"),
            "latest version unreadable": lambda d: LATEST(d).update(version="new"),
            "latest outside the accepted versions": lambda d: LATEST(d).update(version="0.9.0"),
            "latest unknown field": lambda d: LATEST(d).update(url="https://github.com/a/b/releases"),
            "release page over http": lambda d: LATEST(d).update(releasePage="http://github.com/a/b/releases"),
            "release page on another host": lambda d: LATEST(d).update(releasePage="https://example.com/a/b/releases"),
            "release page that is not releases": lambda d: LATEST(d).update(releasePage="https://github.com/a/b"),
            "release page with a query": lambda d: LATEST(d).update(releasePage="https://github.com/a/b/releases?x=1"),
            "release page with user info": lambda d: LATEST(d).update(releasePage="https://u@github.com/a/b/releases"),
            "release page climbing out": lambda d: LATEST(d).update(releasePage="https://github.com/a/b/releases/../../c"),
            "latest game range unreadable": lambda d: LATEST(d).update(game="new"),
            "latest targets too many": lambda d: LATEST(d).update(targets=[{"id": "A"}] * 5),
            "latest target without id": lambda d: LATEST(d).update(targets=[{"versions": "<1"}]),
            "plugin API range on a patch": lambda d: LATEST(d).update(pluginApi=">=0.2 <0.3"),
            "plugin API range unreadable": lambda d: PLUGIN_LATEST(d).update(pluginApi="x"),
            "latest severity unknown": lambda d: LATEST(d).update(severity="urgent"),
            "latest reason without baseLanguage": lambda d: LATEST(d).update(reason={"en": "text"}),
            "fixedIn empty": lambda d: REC(d).update(fixedIn=[]),
            "fixedIn without a version": lambda d: REC(d).update(fixedIn=[{"id": "A"}]),
            "fixedIn unknown field": lambda d: REC(d).update(fixedIn=[{"id": "A", "versions": ">=2", "x": 1}]),
            "fixedIn not a list": lambda d: REC(d).update(fixedIn={"id": "A", "versions": ">=2"}),
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.assertNotEqual(broken(change), [])

    def test_latest_release_data_is_accepted(self):
        def change(data):
            LATEST(data).update(severity="optional", reason={"ja": "x", "en": "y"}, targets=[])
            REC(data).update(fixedIn=[{"id": "RelicRewardChoice", "versions": ">=1.9.0"}])
            REC(data)["recommend"]["latest"]["releasePage"] = "https://github.com/STS2-Modding/RelicChoiceSyncFix/releases/tag/v1.0.0"
        data = copy.deepcopy(GOOD)
        change(data)
        self.assertEqual(validate.validate(data), [])

    def test_shipped_patches_and_plugins_have_a_release(self):
        for rec in GOOD["recommendations"]:
            what = rec["recommend"]
            self.assertEqual(what["latest"]["version"], "1.0.0", rec["id"])
            self.assertEqual(what["latest"]["releasePage"], f"https://github.com/{what['sources']['github']['repository']}/releases")
            self.assertEqual("pluginApi" in what["latest"], what["kind"] == "plugin", rec["id"])
            self.assertEqual(what["latest"]["game"], ">=0.115.0")

    def test_older_data_without_latest_stays_valid(self):
        data = copy.deepcopy(GOOD)
        for rec in data["recommendations"]:
            del rec["recommend"]["latest"]
        self.assertEqual(validate.validate(data), [])

    def test_range_helper(self):
        self.assertTrue(validate.in_range(">=1.0.0", "1.0.0"))
        self.assertTrue(validate.in_range(">=0.1 <0.3", "0.2"))
        self.assertFalse(validate.in_range(">=0.1 <0.3", "0.3"))
        self.assertFalse(validate.in_range("<=1.8.3", "1.8.4"))

    def test_schema_agrees(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema is not installed")
        schema = json.loads((ROOT / "schema" / "registry.schema.json").read_text(encoding="utf-8"))
        jsonschema.validate(GOOD, schema)
        for name, change in {
            "latest version range": lambda d: LATEST(d).update(version=">=1.0.0"),
            "release page elsewhere": lambda d: LATEST(d).update(releasePage="https://example.com/a/b/releases"),
            "fixedIn without version": lambda d: REC(d).update(fixedIn=[{"id": "A"}]),
            "unknown latest field": lambda d: LATEST(d).update(x=1),
        }.items():
            data = copy.deepcopy(GOOD)
            change(data)
            with self.subTest(name), self.assertRaises(jsonschema.ValidationError):
                jsonschema.validate(data, schema)

    def test_not_an_object(self):
        self.assertNotEqual(validate.validate([]), [])


class BuildDist(unittest.TestCase):
    def test_copies_registry_and_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            out = pathlib.Path(folder) / "dist"
            build_dist.build(out)
            self.assertEqual(json.loads((out / "registry.json").read_text(encoding="utf-8")), GOOD)
            schema = json.loads((out / "registry.schema.json").read_text(encoding="utf-8"))
            self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")


if __name__ == "__main__":
    unittest.main()
