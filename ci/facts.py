"""Numbers and names that the documents take from the program: python3 ci/facts.py [--write] [--touched REVISION]

In a Markdown file <!--tests-->450<!--/--> is filled in from here, so nobody counts by hand and nobody copies. ci/check.py refuses a file that is not up to
date. It also looks whether every command that a document names exists, and whether all manifests name the same version.
--touched v0.12.0 lists what has changed since then and which documents and pictures speak of it. Nothing listed: no editor is needed.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from broots import __version__  # noqa: E402
from broots.__main__ import COMMANDS  # noqa: E402

MARK = re.compile(r"<!--([a-z ]+)-->(.*?)<!--/-->")
WORDS = "no one two three four five six seven eight nine ten eleven twelve".split()
OLD = ("CHANGELOG.md", "docs/ROADMAP.md")  # they also speak of what was and what will be


def facts():
    read = lambda name: {path.parent.name: json.loads(path.read_text(encoding="utf-8")) for path in sorted((ROOT / "broots/modules").glob(f"*/{name}.json"))}
    word = lambda number: WORDS[number] if number < len(WORDS) else str(number)
    holders, sources, offices = read("holders"), read("sources"), read("offices")
    tests = sum(len(re.findall(r"^ +def test_", path.read_text(encoding="utf-8"), re.M)) for path in (ROOT / "tests").glob("test_*.py"))
    names = [name.capitalize() for name in sources]
    return {"version": __version__, "tests": str(tests // 50 * 50), "commands": str(len(COMMANDS)), "places": str(sum(map(len, holders.values()))), "countries": word(len(holders)),
            "countries with sources": word(len(sources)), "country names": ", ".join(names[:-1]) + " and " + names[-1], "institutions": word(sum(len(one["institutions"]) for one in offices.values())),
            "kinship": json.loads((ROOT / "broots/upstream.lock.json").read_text(encoding="utf-8"))["kinship"]["version"].lstrip("v")}


def texts():
    return [path for path in sorted(ROOT.rglob("*.md")) if not {".git", ".review", "build", "private"} & set(path.relative_to(ROOT).parts)]


def filled(text, known):
    return MARK.sub(lambda found: f"<!--{found[1]}-->{known.get(found[1], '?')}<!--/-->", text)


def problems():
    known, found = facts(), []
    for path in texts():
        name, text = path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8")
        if text != filled(text, known):
            found.append(f"{name}: a number has changed. Run python3 ci/facts.py --write")
        if name not in OLD:
            fenced = "\n".join(re.findall(r"^```(?:sh|text)?\n(.*?)^```", text, re.M | re.S))
            say = r"(?:python3 (?:-B )?(?:run\.py|-m broots)|broots) ([a-z]+)(?=[ `\n]|$)"
            for command in {*re.findall("`" + say, text), *re.findall("^" + say, fenced, re.M)} - set(COMMANDS):
                found.append(f"{name}: there is no command \"broots {command}\"")
    listed = set(re.findall(r"^\| `broots ([a-z]+)`", (ROOT / "docs/COMMANDS.md").read_text(encoding="utf-8"), re.M))
    found += [f"docs/COMMANDS.md: broots {name} is {'missing' if name in COMMANDS else 'gone from the program'}" for name in sorted(listed ^ set(COMMANDS))]
    found += [f"python3 run.py: broots {name} is not in the list of commands" for name in COMMANDS if not re.search(rf"^  {name}\b", (ROOT / "broots/__main__.py").read_text(encoding="utf-8"), re.M)]
    if json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))["version"] != __version__:
        found.append(f".codex-plugin/plugin.json: the version is not {__version__}")
    if (newest := re.search(r"^## (\S+?),", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)[1]) != __version__:
        found.append(f"CHANGELOG.md begins with {newest}, the program is {__version__}")
    heads = [re.search(r"^description: (.+)$", (ROOT / name).read_text(encoding="utf-8"), re.M)[1] for name in ("SKILL.md", ".codex-plugin/skills/broots-family-history/SKILL.md")]
    if heads[0] != heads[1]:
        found.append("the two SKILL.md describe broots in different words")
    return found


# What a program draws or prints that stands in a picture, and who makes the picture.
SHOWN = {"ci/demo.py, the book and its pictures": r"broots/(?:book|chapters|charts|look|prose|names|kin)\.py|broots/land\.json|examples/ancona-rosario/",
         "ci/pictures.py, letter.png": r"broots/(?:inquiry|offices)\.py", "ci/pictures.py, continue.png": r"broots/(?:brief|nextstep)\.py|examples/ancona-rosario/"}


def touched(since, names=None):
    """{changed program: [documents that name it]}, [pictures to look at again]"""
    if names is None:
        names = subprocess.run(["git", "diff", "--name-only", f"{since}...HEAD"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout.split()
    documents = {path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8") for path in texts() if path.name != "CHANGELOG.md"}
    modules = {}
    for command, module in COMMANDS.items():
        modules.setdefault(module.__module__.rpartition(".")[2], []).append(command)
    found = {}
    for name in names:
        if not re.match(r"broots/.+\.(?:py|json|md)$|SKILL\.md$|run\.py$", name):
            continue
        stem = Path(name).stem
        words = [re.escape(name), re.escape(Path(name).name), *(rf"(?:broots|run\.py) {one}\b" for one in modules.get(stem, []))]
        found[name] = sorted(one for one, text in documents.items() if one != name and re.search("|".join(words), text))
    return found, [picture for picture, pattern in SHOWN.items() if any(re.match(pattern, name) for name in names)]


if __name__ == "__main__":
    if "--touched" in sys.argv:
        programs, pictures = touched(sys.argv[sys.argv.index("--touched") + 1])
        print("\n".join(f"{name}: {', '.join(where) or 'no document names it'}" for name, where in programs.items()) or "nothing that users or documents see has changed")
        print("Look again: " + "; ".join(pictures) if pictures else "No picture shows it.")
        sys.exit()
    if "--write" in sys.argv:
        for one in texts():
            before = one.read_text(encoding="utf-8")
            if before != (after := filled(before, facts())):
                one.write_text(after, encoding="utf-8")
    print("\n".join(problems()) or "the documents agree with the program")
    sys.exit(bool(problems()))
