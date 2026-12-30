"""Where the research stands, on one page: enough to go on without reading the whole record again.

    broots brief [--case FOLDER] [--json]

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


def sections(folder):
    """The parts of family.md that are plain words of the person or the agent."""
    path = Path(folder) / "family.md"
    text = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    blocks = re.split(r"^[ \t]*##?[ \t]+(.*)$", text, flags=re.M)
    found, corrections, questions = {}, [], []
    names = {name.casefold(): name for name in SECTIONS}
    for heading, body in zip(blocks[1::2], blocks[2::2]):
        name = heading.strip().casefold()
        if name == "corrections":
            for line in body.splitlines():
                item = line.strip()
                if re.match(r"[-*]\s", item):
                    corrections.append(item[1:].strip())
        elif name == "open questions":
            if body.strip():
                questions.append(body.strip())
        elif name in names:
            found[names[name]] = body.strip()
    found["Open questions"] = "\n\n".join(questions)
    return {name: found[name] for name in SECTIONS if found.get(name)}, corrections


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


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots brief", description="Where the research stands, on one page.")
    parser.add_argument("--case", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = brief(args.case)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else shown(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
