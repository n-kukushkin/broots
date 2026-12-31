"""Create a private folder for one family, with instructions an AI agent reads by itself."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from . import __version__, textio
from .family import Record, into_git

PACKAGE = Path(__file__).resolve().parent
GUIDES = PACKAGE / "guides"
REGISTERS = PACKAGE / "registers"
OWN = ".broots/"
INSTALLED = OWN + "installed.json"
# A family folder may later be put under git. Nothing in it should leave by accident.
IGNORE = "# Private family data. Nothing here is meant for publication.\n*\n"
RUN = """# Runs broots from this folder: python3 run.py check
import os
import sys
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.realpath(__file__))
# A file of the family that happens to be called csv.py must not run instead of Python's own.
sys.path = [os.path.join(here, ".broots", "program")] + [p for p in sys.path if os.path.realpath(p or ".") != here]
from broots.__main__ import main
sys.exit(main())
"""


def check_place(folder, names, allow_git=False):
    """Stop before anything is written if the place is wrong."""
    source = PACKAGE.parent
    if (source / "pyproject.toml").exists() and (folder == source or source in folder.parents):
        raise ValueError("choose a folder outside the broots source, so that family data never mixes with the program")
    home = Path.home().resolve()
    if folder == home or folder in home.parents:
        raise ValueError(f"{folder} holds everything you have, and the instructions would reach all your other projects. "
                         "Choose a folder of its own, for example ~/family-history/gavrilov")
    for place in (folder, *folder.parents):
        if not allow_git and (place / ".git").exists():
            raise ValueError(f"{place} is a git repository, and family data could be published with it by accident. "
                             "Choose a folder elsewhere, for example ~/family-history/gavrilov. To use this one anyway add --allow-git")
    for name in names:
        for place in [folder / name, *(folder / name).parents]:
            if place == folder or folder not in place.parents:
                break
            if place.is_symlink() or place != folder / name and place.exists() and not place.is_dir():
                raise ValueError(f"{place} is a link or a file; nothing was changed")


def write_new(folder, files, allow_git=False):
    """Write all files or none. Existing files are never replaced."""
    folder = Path(folder).expanduser().resolve()
    check_place(folder, files, allow_git)
    taken = [name for name in files if (folder / name).exists()]
    # A start that was cut off left some of these very files. They are complete, because each is written in one step: go on from there.
    foreign = [name for name in taken if (folder / name).is_dir() or (folder / name).read_bytes() != files[name].encode("utf-8")]
    if foreign or len(taken) == len(files):
        raise ValueError(f"{folder} already has {', '.join((foreign or taken)[:5])}; nothing was changed. "
                         "To bring an older broots folder to this version use: update")
    new = [name for name in files if name not in taken]
    try:
        for name in new:
            put(folder / name, files[name])
    except BaseException:  # also Ctrl+C
        for name in new:
            (folder / name).unlink(missing_ok=True)
        raise
    return folder


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    textio.replace(path, text)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def family_files():
    """Everything broots puts into a family folder. The program itself goes along, so the folder works on its own."""
    files = {"AGENTS.md": (GUIDES / "start.md").read_text(encoding="utf-8"), "CLAUDE.md": "@AGENTS.md\n", ".gitignore": IGNORE, "run.py": RUN}
    for path in sorted(PACKAGE.rglob("*")):
        if path.suffix in (".py", ".md", ".csv", ".json") and path.is_file():
            files[f"{OWN}program/broots/{path.relative_to(PACKAGE).as_posix()}"] = path.read_text(encoding="utf-8")
    files[INSTALLED] = json.dumps({"version": __version__, "files": {name: digest(text) for name, text in files.items()}}, indent=1) + "\n"
    return files


def bring_up_to_date(folder):
    """Replace what broots wrote and nobody changed. Returns the files that were changed by hand and therefore kept."""
    folder = Path(folder).expanduser().resolve()
    if PACKAGE == folder / OWN / "program" / "broots":
        raise ValueError("this is the program inside the family folder; run update from the new version of broots")
    if (folder / "AGENTS.md").exists() and not (folder / INSTALLED).exists() and not (folder / "run.py").exists():
        raise ValueError(f"{folder} was not finished by broots start; nothing was changed. Run start again for this folder, it goes on where it stopped")
    if not (folder / "AGENTS.md").exists() or not (folder / "run.py").exists():
        raise ValueError(f"{folder} was not made by broots start; nothing was changed")
    files = family_files()
    check_place(folder, [*files, *(OWN + "new/" + name for name in files)], allow_git=True)
    known = {}
    if (folder / INSTALLED).exists():
        known = json.loads((folder / INSTALLED).read_text(encoding="utf-8"))
        known = known.get("files") if isinstance(known, dict) else None
        if not isinstance(known, dict):
            raise ValueError(f"{INSTALLED} is damaged; nothing was changed")
    # Do not mix locally edited program code with a new build. Check before
    # the first write, even when the caller skipped the optional preview.
    for name, text in files.items():
        if not name.startswith(OWN + "program/") or name.endswith(".md"):
            continue
        path = folder / name
        if path.exists():
            actual = hashlib.sha256(textio.bounded(path, 32 << 20)).hexdigest()
            if actual not in (known.get(name), digest(text)):
                raise ValueError("A packaged file has local edits. Review update --plan first. Nothing was changed.")
    kept = []
    for name, text in files.items():
        path = folder / name
        now = path.read_bytes().decode("utf-8", "replace") if path.exists() else None
        if now is None or now == text or name.startswith(OWN) and not name.endswith(".md") or digest(now) == known.get(name):
            put(path, text)
        else:
            put(folder / OWN / "new" / name, text)
            kept.append(name)
    for name in set(known) - set(files):
        # An old manifest is not evidence that a family file belongs to the program.
        parts = name.split("/")
        if any(part in ("", ".", "..") or "\\" in part or ":" in part for part in parts):
            continue
        if not (parts[:3] == [".broots", "program", "broots"] or
                len(parts) == 4 and parts[:2] == [".claude", "skills"] and parts[-1] == "SKILL.md"
                and parts[2] == "family-book"):
            continue
        path = folder / name
        if path.is_file() and path.resolve() == path and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest() == known[name]:
            path.unlink()
    return folder, kept


def failed(name, error):
    print(f"broots {name}: {error}", file=sys.stderr)
    return 2


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots start", description=__doc__)
    parser.add_argument("folder", help="new or existing folder for your family, for example ~/family-history/gavrilov")
    parser.add_argument("--allow-git", action="store_true", help="accept a folder inside a git repository")
    args = parser.parse_args(argv)
    place = Path(args.folder).expanduser()
    try:
        busy = place.is_dir() and any(one.is_dir() and not one.name.startswith(".") for one in place.iterdir())
        folder = write_new(args.folder, family_files(), args.allow_git)
    except (OSError, ValueError) as error:
        return failed("start", error)
    if busy:
        print(f"note: {folder} already has folders in it. If they are other projects, the family instructions will reach them too: "
              "better take a folder of its own", file=sys.stderr)
    print(f"Ready: {folder}\nOpen this folder in your AI agent and write what you know, for example:\n"
          "  I want to know the history of my great-grandfather on my father's side.")
    return 0


def update(argv=None):
    parser = argparse.ArgumentParser(prog="broots update", description="Bring a family folder to this version of broots. "
                                     "Your record, stories, documents and every instruction you changed stay as they are; local edits to packaged code stop the update.")
    parser.add_argument("folder")
    parser.add_argument("--plan", action="store_true", help="compare program manifests locally, print JSON and change nothing")
    args = parser.parse_args(argv)
    try:
        if args.plan:
            from .update_plan import plan
            print(json.dumps(plan(args.folder), sort_keys=True))
            return 0
        folder, kept = bring_up_to_date(args.folder)
    except (OSError, ValueError, KeyError) as error:
        return failed("update", error)
    print(f"{folder} now has broots {__version__}. Your record, stories and documents were not touched.")
    for name in kept:
        print(f"  kept, because you changed it: {name} (the new text is in {OWN}new/{name})")
    return 0


def case(argv=None):
    parser = argparse.ArgumentParser(prog="broots case", description="Create tables for a larger case. They have the same columns "
                                     "as kinship registers.")
    parser.add_argument("folder", help="folder for the tables, for example case")
    parser.add_argument("--from", dest="record", metavar="FILE", help="fill the tables from this family.md; the file stays as it is")
    args = parser.parse_args(argv)
    try:
        if args.record:
            record = Record(args.record)
            check_place(Path(args.folder).expanduser().resolve(), [], allow_git=True)
            record.write_case(Path(args.folder).expanduser())
            for note in into_git(args.folder, args.record) + record.notes:
                print(f"note: {note}", file=sys.stderr)
            folder = args.folder
        else:
            folder = write_new(args.folder, {path.name: path.read_text(encoding="utf-8") for path in sorted(REGISTERS.glob("*.csv"))}, True)
    except (OSError, ValueError) as error:
        return failed("case", error)
    print(f"Ready: {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
