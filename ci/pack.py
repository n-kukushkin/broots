"""Make the file that is uploaded to Claude as a plugin: python3 ci/pack.py OUT.zip

Claude Cowork and claude.ai look for skills in skills/NAME/SKILL.md. The repository keeps its one skill at the root, so the package is put together
here and no second copy lies in git. Only what an installed skill needs goes in.
"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from broots import __version__  # noqa: E402

SKILL = "skills/broots-family-history/"
TOP = ("SKILL.md", "run.py", "LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.md", "PRIVACY.md", "CHANGELOG.md")


def contents():
    listed = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"][0]
    plugin = {key: listed[key] for key in ("name", "description", "author", "license", "homepage", "keywords")} | {"version": __version__}
    yield ".claude-plugin/plugin.json", json.dumps(plugin, indent=2).encode() + b"\n"
    for name in TOP:
        yield SKILL + name, (ROOT / name).read_bytes()
    for path in sorted((ROOT / "broots").rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and not path.name.startswith("."):
            yield SKILL + path.relative_to(ROOT).as_posix(), path.read_bytes()


def pack(out):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as package:
        for name, data in contents():
            entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))  # the same files give the same package
            entry.compress_type, entry.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            package.writestr(entry, data)
    return out


if __name__ == "__main__":
    print(pack(Path(sys.argv[1])))
