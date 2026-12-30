"""Is broots connected, which version, and what works in this place.

    broots about [--online] [--json]

An agent runs it when a person asks "are you really using broots?" and tells the answer in plain words. It sends nothing; --online asks
github.com for one page, to learn whether guides about countries and new versions can be fetched from here.
"""
import argparse
import ast
import json
import platform
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

from . import __version__

PACKAGE = Path(__file__).resolve().parent
NEWS = "https://raw.githubusercontent.com/n-kukushkin/broots/main/broots/__init__.py"


def way_of_installing():
    """Where this program lies. (kind, folder, how it is updated)"""
    if PACKAGE.parent.name == "program" and PACKAGE.parent.parent.name == ".broots":
        return "the copy inside this family folder", PACKAGE.parents[2], "comes with the skill or plugin: broots update FOLDER"
    source = PACKAGE.parent
    if (source / ".git").exists():
        return "a copy from GitHub", source, "git pull"
    if "plugins" in source.parts:
        return "a plugin", source, "the plugin list of your AI program"
    return "a copied skill", source, "install the new version over it"


def family_near(folder):
    for place in (folder, *folder.parents):
        try:
            installed = json.loads((place / ".broots" / "installed.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(installed, dict):
            return place, str(installed.get("version", "unknown"))
    return None, ""


def can_write(folder):
    try:
        with tempfile.TemporaryFile(dir=folder):
            return True
    except OSError:
        return False


def withdrawn(text, version):
    """Why this version should not be used any more, as the page on GitHub says. The page is data: it is read as a table and never run."""
    for line in ast.parse(text).body:
        names = line.targets if isinstance(line, ast.Assign) else [line.target] if isinstance(line, ast.AnnAssign) else []
        if any(getattr(name, "id", "") == "WITHDRAWN" for name in names):
            return str(ast.literal_eval(line.value).get(version, ""))[:300]
    raise ValueError("there is no list of withdrawn versions")


def newest():
    """The version on GitHub, why it could not be asked, and why ours was withdrawn."""
    try:
        with urllib.request.urlopen(NEWS, timeout=10) as answer:
            text = answer.read(20000).decode("utf-8", "replace")
    except (OSError, ValueError) as error:
        return "", str(error)[:120], ""
    there = text.partition('__version__ = "')[2].partition('"')[0] or "unknown"
    try:
        return there, "", withdrawn(text, __version__)
    except (ValueError, SyntaxError, MemoryError, RecursionError, AttributeError, TypeError):
        return there, "whether this version was withdrawn could not be read; look at the releases on GitHub", ""


def number(version):
    """0.10.0 is newer than 0.9.1."""
    return [int(part) for part in version.split(".") if part.isdigit()]


def look(online=False):
    here = Path.cwd()
    kind, source, updating = way_of_installing()
    family, version = family_near(here)
    data = {"broots": __version__, "installed_as": kind, "program": str(source), "update_by": updating, "python": platform.python_version(),
            "family_folder": str(family) if family else "", "family_version": version, "notes_begun": bool(family and (family / "family.md").is_file()), "can_write_here": can_write(here), "works": {}}
    works = data["works"]
    works["family record, checks, scheme of relations"] = "yes" if data["can_write_here"] else "no: this folder cannot be written to"
    works["family tree files (GEDCOM), family book"] = works["family record, checks, scheme of relations"]
    works["notes stay after this conversation"] = "only if this folder is on the person's computer or belongs to a project: the program cannot see that"
    if online:
        there, why, stop = newest()
        data["newest"], data["withdrawn"] = there, stop
        works["guides from GitHub, new versions"] = ("yes" + (f", but {why}" if why else "")) if there else f"no: {why}. The guides inside broots still work"
    else:
        works["guides from GitHub, new versions"] = "not asked: add --online"
    works["search on the web, reading pictures, a browser"] = "depends on the AI program, not on broots: the agent knows its own tools"
    return data


def shown(data):
    lines = [f"broots {data['broots']} is connected: {data['installed_as']}, {data['program']}", f"Python {data['python']}"]
    if data.get("withdrawn"):
        lines.insert(0, f"STOP: broots {data['broots']} was withdrawn by its makers: {data['withdrawn']} Tell the person, and do no research with it. Newest version: {data['newest']}, by: {data['update_by']}")
    if data["family_folder"]:
        old = "" if data["family_version"] == data["broots"] else f" (made by broots {data['family_version']}: run update)"
        begun = "" if data["notes_begun"] else ", not begun yet"
        lines.append(f"Family notes: {data['family_folder']}/family.md{begun}{old}")
    else:
        lines.append("Family notes: none in this folder or above it")
    if data.get("newest"):
        lines.append(f"Newest version on GitHub: {data['newest']}" + (f"; update by: {data['update_by']}" if number(data["newest"]) > number(data["broots"]) else ", nothing to update"))
    return "\n".join([*lines, "", "What works here:", *(f"  {what}: {answer}" for what, answer in data["works"].items())])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots about", description="Say whether broots is connected, which version, and what works here.")
    parser.add_argument("--online", action="store_true", help="also ask GitHub for the newest version; nothing about you is sent")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    data = look(args.online)
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else shown(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
