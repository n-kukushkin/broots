"""Put the one skill of this repository into the form in which the catalogues of agents take it.

    python3 ci/pack.py OUT.zip       the file for Claude Cowork and claude.ai, and for a release
    python3 ci/pack.py OUT-FOLDER    the same as files: the branch "plugin" is made of it with every release

Every one of them looks for skills/NAME/SKILL.md with a small manifest of its own beside it. The repository keeps its skill at the root, so all of it is put
together here, out of SKILL.md, broots/ and .codex-plugin/plugin.json, and no second copy lies in the main branch. Only what an installed skill needs goes in.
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


README = """# broots, the installed form

This branch is made by a program from https://github.com/n-kukushkin/broots with every release. Please change nothing here: suggest changes there.

broots is an open skill for AI agents that researches a family history together with a person: from one sentence about a grandmother, over documents with their sources, to a family book.
It runs on the computer of the person, needs no account and sends nothing anywhere by itself. How it is installed: https://github.com/n-kukushkin/broots/blob/main/docs/INSTALL.md
"""


def manifests():
    """One description for all, taken from the manifest of Codex, in the words that each catalogue knows."""
    codex = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8")) | {"version": __version__, "skills": "./skills/"}
    plain = {key: codex[key] for key in ("name", "version", "description", "author", "homepage", "repository", "license", "keywords")}
    yield ".claude-plugin/plugin.json", plain
    yield ".codex-plugin/plugin.json", codex
    yield ".cursor-plugin/plugin.json", plain
    yield "gemini-extension.json", {key: codex[key] for key in ("name", "version", "description")}


def contents():
    for name, data in manifests():
        yield name, json.dumps(data, indent=2).encode() + b"\n"
    yield "README.md", README.encode()
    yield "LICENSE", (ROOT / "LICENSE").read_bytes()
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


def lay_out(out):
    """Into a new folder, or over the last package in one that git keeps."""
    if out.exists() and any(path.name != ".git" for path in out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    for name, data in contents():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_bytes(data)
    return out


if __name__ == "__main__":
    print((pack if sys.argv[1].endswith(".zip") else lay_out)(Path(sys.argv[1])))
