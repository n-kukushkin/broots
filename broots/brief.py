"""Where the research stands, on one page: enough to go on without reading the whole record again.

    broots brief [--case FOLDER | --notebook FILE] [--json]

Everything here is worked out from the files each time; nothing is stored. It says what it leaves out and where that lies.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from . import commits, inquiry, together
from .coverage import Coverage, rows_of
from .nextstep import Next
from .research import open_case

SECTIONS = ("Question", "Open questions", "Decisions of the person", "Next step")
LONG = 600  # letters of one section; the rest stays in the file


def fence_openers(lines):
    """Find possible openers in one reverse pass, even with many unmatched fences."""
    longest = {"`": 0, "~": 0}
    openers = {}
    for index in range(len(lines) - 1, -1, -1):
        item = lines[index].strip()
        marker = re.match(r"`{3,}|~{3,}", item)
        if not marker:
            continue
        run = marker[0]
        char = run[0]
        if char == "`" and "`" in item[len(run):]:
            continue
        if len(run) <= longest[char]:
            openers[index] = run
        if item == run:
            longest[char] = max(longest[char], len(run))
    return openers


def sections(folder):
    """The parts of family.md that are plain words of the person or the agent."""
    path = Path(folder) / "family.md"
    text = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    names = {name.casefold(): name for name in SECTIONS}
    parts = {name: [] for name in SECTIONS}
    corrections = []
    section, fence = "", ""
    lines = text.splitlines()
    openers = fence_openers(lines)
    for index, line in enumerate(lines):
        item = line.strip()
        if fence:
            if item.startswith(fence) and not item.strip(fence[0]):
                fence = ""
        elif index in openers:
            fence = openers[index]
        else:
            # In plain notes '# 5' can be a list reference. Only '##' ends them.
            title = re.match(r"(##?)\s+(.+)", item)
            if title and (title[1] == "##" or section not in names):
                section = title[2].casefold()
                if section in names:
                    parts[names[section]].append([])
                continue
            if section == "corrections" and re.match(r"[-*]\s", item):
                corrections.append(item[1:].strip())
        if section in names:
            parts[names[section]][-1].append(line)

    words = {}
    for name, blocks in parts.items():
        values = [value for block in blocks if (value := "\n".join(block).strip())]
        if values:
            words[name] = values[-1] if name == "Next step" else "\n\n".join(values)
    return words, corrections


def brief(folder):
    return commits.steady(folder, lambda: gathered(Path(folder)))


def gathered(folder):
    # Older callers may pass a single record. Keep that report isolated from siblings.
    case, seen = (open_case(folder), together.view(folder)) if folder.is_file() else together.selected(folder)
    words, corrections = sections(folder)
    first = next(iter(case.people), None)
    steps = Next(case, first) if first else None
    log = steps.log if steps else Coverage(case, rows_of(case))
    links = [link["standing"] for key, link in case.links.items() if key[0] == "parent-of"]
    line, now, known = [], [first] if first else [], set()
    while now and len(line) < 12:  # upwards from the first person, one generation in a line
        known |= set(now)
        up = [(parent, link["standing"]) for child in now for parent, link in case.parents.get(child, {}).items() if parent not in known]
        line += [[f"{case.name(parent)}" + ("" if standing == "proven" else f" ({standing})") for parent, standing in up]] if up else []
        now = list(dict.fromkeys(parent for parent, _ in up))
    return {"revision": seen.revision, "compared": list(seen.places), "contradictions": seen.hard, "words": words, "people": len(case.people), "sources": len(case.sources), "begins_with": case.name(first) if first else "", "ancestors": line,
            "links": {name: links.count(name) for name in ("proven", "disputed", "open")}, "next": [{"what": one.what, "why": one.why} for one in steps.steps[:2]] if steps else [],
            "searches": {"done": sum(1 for one in log.visits if one.outcome), "empty_and_not_reliable": sum(not one["reliable"] for one in log.negative), "planned": sum(1 for one in log.visits if not one.outcome)},
            "requests": [{"id": one["request"], "wanted": one["wanted"], "now": inquiry.advice(one)} for one in inquiry.requests(folder).values() if one["status"] not in ("closed", "declined")], "last_corrections": corrections[-3:]}


def shown(data):
    short = lambda text: text if len(text) <= LONG else text[:LONG].rsplit(" ", 1)[0] + " ... (goes on in family.md)"
    out = [f"State of the family, revision {data['revision']}: {data['people']} people, {data['sources']} sources. Links to parents: " + ", ".join(f"{count} {name}" for name, count in data["links"].items() if count)]
    out += ["", "MUST BE SETTLED FIRST", *(f"- {one}" for one in data["contradictions"][:5])] if data["contradictions"] else []
    for name, text in data["words"].items():
        out += ["", name.upper(), short(text)]
    out += ["", f"ANCESTORS of {data['begins_with']}", *(f"{at}: {'; '.join(one[:8])}{f' and {len(one) - 8} more' if len(one) > 8 else ''}" for at, one in enumerate(data["ancestors"], 1))] if data["ancestors"] else []
    out += ["", "THE PROGRAM PROPOSES", *(f"- {one['what']} Because {one['why']}." for one in data["next"])] if data["next"] else []
    out += ["", "LETTERS TO ARCHIVES", *(f"- {one['id']} {one['wanted']}: {one['now']}" for one in data["requests"])] if data["requests"] else []
    out += ["", "LAST CORRECTIONS", *(f"- {short(one)}" for one in data["last_corrections"])] if data["last_corrections"] else []
    searches = data["searches"]
    return "\n".join(out + ["", f"Searches: {searches['done']} done, {searches['planned']} planned, {searches['empty_and_not_reliable']} empty ones that prove little (coverage).",
                            "Not here: the cards, sources and searches themselves. One person: store person P-2. Words: store search \"...\". Before you change a card, read it in family.md."])


def notebook_counts(path):
    """Count a single trial snapshot, without projecting native research onto tables."""
    from .migrate import read_notebook
    from .notebook import REQUIRED

    book = read_notebook(path)
    counts = dict.fromkeys(REQUIRED, 0)
    for record in book["records"]:
        counts[record["kind"]] += 1
    return {"format": book["format"], "records": len(book["records"]), "by_kind": counts,
            "dependencies": len(book["dependencies"])}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots brief", description="Where the research stands, on one page.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--case")
    source.add_argument("--notebook", type=Path, help="count records and dependencies in one trial notebook only")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.notebook is not None:
            counts = notebook_counts(args.notebook)
            if args.json:
                print(json.dumps(counts, indent=2))
            else:
                print(f"Trial notebook only. {counts['records']} records, {counts['dependencies']} dependencies.")
                print("All states included. Other family files were not read.")
                for kind, count in counts["by_kind"].items():
                    print(f"{kind}: {count}")
            return 0
        data = brief("." if args.case is None else args.case)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else shown(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
