"""Validates registry.json, then writes dist/registry.json and dist/registry.schema.json (the fixed delivery path).

python tools/build_dist.py [output-folder]
"""
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import validate  # noqa: E402


def build(out):
    errors = validate.validate(json.loads((ROOT / "registry.json").read_text(encoding="utf-8")))
    if errors:
        raise ValueError("registry.json is not valid: " + "; ".join(errors))
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "registry.json", out / "registry.json")
    shutil.copyfile(ROOT / "schema" / "registry.schema.json", out / "registry.schema.json")


if __name__ == "__main__":
    try:
        build(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist")
    except ValueError as error:
        print(error)
        sys.exit(1)
