"""Makes sources.md of every country in broots/modules from its sources.json. Run it after a change of sources.json; the tests compare both.

usage: python3 ci/countries.py            write the pages
       python3 ci/countries.py --count    how many sources are found, opened and searched

One source is one entry. "level" is the point of it all:
  found     known from a link or a description; nobody of us has opened the source itself
  opened    the page of the source was opened and read; what it holds and asks for is confirmed
  searched  a real search returned a record or an image; "query" is what was typed, letter for letter, "example" what came back

Names, queries and titles stay in the language and the script of the source, written as codes (\\u0410) in the files. "broots sources --open" shows the letters.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

MODULES = Path(__file__).resolve().parent.parent / "broots" / "modules"
LEVELS = {"searched": "Searched: a record came back", "opened": "Opened: read, no search carried out", "found": "Found: not opened yet, check before you rely on it"}
FIELDS = ["id", "name", "native", "url", "owner", "territory", "years", "records", "name_search", "images", "gaps", "cost", "account", "browser", "program_access",
          "limits", "how", "level", "checked", "query", "example", "notes"]
LINES = [("holds", lambda one: "; ".join(part for part in (", ".join(one["records"]), one["territory"], one["years"]) if part)), ("kept by", "owner"),
         ("search by name", "name_search"), ("images of the originals", "images"), ("access", lambda one: "; ".join(part for part in (one["cost"], one["account"] and f"account: {one['account']}",
          one["browser"] and f"browser {one['browser']}") if part)), ("how", "how"), ("gaps", "gaps"), ("limits", "limits"), ("programs", "program_access"), ("searched for", "query"), ("result", "example"), ("note", "notes")]


def problems(sources):
    wrong, seen = [], set()
    for one in sources:
        number = one.get("id", "?")
        wrong += [f"{number}: {field} is missing" for field in FIELDS if field not in one]
        wrong += [f"{number}: unknown field {field}" for field in one if field not in FIELDS]
        if number in seen:
            wrong.append(f"{number}: is there twice")
        seen.add(number)
        if one.get("level") not in LEVELS:
            wrong.append(f"{number}: the level must be found, opened or searched")
        if (one.get("level") == "searched") != bool(one.get("example")):
            wrong.append(f"{number}: \"example\" belongs to searched sources, and every one of them has it")
        if one.get("level") == "searched" and not re.search(r"\w", one.get("query", "")) or re.search(r"([\"'])\s*\1|=(?=[:,\s]|$)", one.get("query", "")):
            wrong.append(f"{number}: \"query\" must hold the search as it was typed; nothing may be missing in it")
        if not re.match(r"https?://\S+$", one.get("url", "")) or not re.fullmatch(r"\d{4}-\d\d-\d\d", one.get("checked", "")):
            wrong.append(f"{number}: it needs an address and the day of the check")
    return wrong


def page(title, sources):
    out = [f"# {title}: sources", "", "Made by ci/countries.py from sources.json. The level says how far we went ourselves. "
           "Sites change: if one is gone, look for its name. No search result here is about your family."]
    for level, heading in LEVELS.items():
        chosen = [one for one in sources if one["level"] == level]
        if chosen:
            out += ["", f"## {heading}"]
        for one in chosen:
            native = f" ({one['native']})" if one["native"] and one["native"] != one["name"] else ""
            out += ["", f"### {one['name']}{native}", "", f"- id: {one['id']}", f"- link: {one['url']}", f"- checked: {one['checked']}"]
            for label, what in LINES:
                text = what(one) if callable(what) else one[what]
                if text:
                    out.append(f"- {label}: {' '.join(str(text).split())}")
    return coded("\n".join(out)) + "\n"


def coded(text):
    """Letters of other languages as codes. The files stay English for the reader, and nothing of the original is lost."""
    return re.sub(r"[^\x00-\x7f]", lambda one: json.dumps(one[0])[1:-1], text)


def main():
    failed = False
    for path in sorted(MODULES.glob("*/sources.json")):
        sources = json.loads(path.read_text(encoding="utf-8"))
        manifest = json.loads((path.parent / "broots-module.json").read_text(encoding="utf-8"))
        wrong = problems(sources)
        if wrong:
            print("\n".join(f"{path.parent.name}: {line}" for line in wrong))
            failed = True
        elif "--count" in sys.argv:
            count = Counter(one["level"] for one in sources)
            print(f"{manifest['title']}: {len(sources)} sources, {count['searched'] + count['opened']} opened, {count['searched']} of them with a search that returned a record")
        else:
            (path.parent / "sources.md").write_bytes(page(manifest["title"], sources).encode())
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
