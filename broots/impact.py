"""What rests on a parent-child link: which ancestors drop out if the link is wrong.

Reads the relationship-register.csv of a kinship case. Never writes to it.

An ancestor is lost only when no other path leads to them. The same couple can
enter a pedigree twice, and then one broken link does not remove them.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from . import textio

# A single direct record is a sound basis but not a corroborated one, so it is
# reported separately and can be treated as open with --strict-status.
SUPPORTED = {"single-source", "corroborated", "strongly-corroborated"}
CORROBORATED = {"corroborated", "strongly-corroborated"}
# Registers often say "biological-or-legal-as-recorded". Only an explicitly
# non-biological role takes a link out of the pedigree, and that is reported.
NON_BIOLOGICAL = {"legal", "adoptive", "foster", "guardianship", "guardian", "step", "household", "social", "godparent"}


OPEN = {"hypothesis", "unresolved", "unassessed"}
# Other ways to write the same relationship. They are not guessed at, only reported.
LOOKALIKES = {"child-of", "son-of", "daughter-of", "father-of", "mother-of", "parent", "child", "father", "mother"}


def clean(row, column):
    return (row.get(column) or "").strip()


def load_links(case_dir):
    """Return ({(child, parent): {"ids", "status", "against"}}, [notes on rows that were not used])."""
    path = Path(case_dir) / "relationship-register.csv"
    links, notes = {}, []
    for row in textio.table(path):
        kind, number = clean(row, "relationship_type").casefold(), clean(row, "relationship_id")
        if kind in LOOKALIKES:
            notes.append(f"{number}: skipped, write {kind} as parent-of")
        if kind != "parent-of":
            continue
        role, status = clean(row, "biological_legal_household").casefold(), clean(row, "status").casefold()
        status = status or "unassessed"
        if status == "contradicted" or role in NON_BIOLOGICAL:
            notes.append(f"{number}: left out as {'contradicted' if status == 'contradicted' else role}")
            continue
        parent, child = clean(row, "person_a_id"), clean(row, "person_b_id")
        if not parent or not child:
            notes.append(f"{number}: skipped, a person id is missing")
            continue
        if parent == child:
            raise ValueError(f"{number}: a person cannot be their own parent")
        if status not in SUPPORTED | OPEN:
            notes.append(f"{number}: unknown status {status!r}, treated as open")
        link = links.setdefault((child, parent), {"ids": [], "status": status, "against": []})
        if link["status"] != status:
            raise ValueError(f"{child} <- {parent}: two rows with different statuses")
        link["ids"].append(number)
        link["against"] += [one.strip() for one in clean(row, "contradicting_artifact_ids").replace(",", ";").split(";")
                            if one.strip() and one.strip() not in link["against"]]
    return links, notes


def find_cycle(links, root):
    """A person of this pedigree who is their own ancestor, or None."""
    return next((p for p in sorted(ancestors(links, root) | {root}) if p in ancestors(links, p)), None)


def circle(parents):
    """Somebody who is their own ancestor in {child: {parents}}, or None. Reads every link once."""
    state = {}
    for start in list(parents):
        if start in state:
            continue
        state[start], path = 1, [(start, iter(parents[start]))]
        while path:
            person, above = path[-1]
            up = next(above, None)
            if up is None:
                state[person] = 2
                path.pop()
            elif state.get(up) == 1:
                return up
            elif up not in state:
                state[up] = 1
                path.append((up, iter(parents.get(up, ()))))
    return None


def ancestors(links, root, without=frozenset()):
    parents = defaultdict(set)
    for child, parent in links:
        if (child, parent) not in without:
            parents[child].add(parent)
    found, queue = set(), [root]
    while queue:
        for parent in parents.get(queue.pop(), ()):
            if parent not in found:
                found.add(parent)
                queue.append(parent)
    return found


def impact(links, root, *wrong):
    """Ancestors of root that have no remaining path once these links are removed."""
    return ancestors(links, root) - ancestors(links, root, frozenset(wrong))


def review_queue(links, root, accepted=SUPPORTED):
    """Links of the pedigree below the accepted status, and those that a source speaks against whatever their status, the most consequential first."""
    line = ancestors(links, root) | {root}
    rows = []
    for link, row in links.items():
        if link[0] in line and (row["status"] not in accepted or row["against"]):
            rows.append({
                "relationship_id": "+".join(row["ids"]),
                "child": link[0], "parent": link[1],
                "status": row["status"], "against": row["against"],
                "lost_ancestors": len(impact(links, root, link)),
            })
    return sorted(rows, key=lambda r: (-r["lost_ancestors"], r["relationship_id"]))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots impact", description=__doc__.splitlines()[0])
    parser.add_argument("--case-dir", required=True)
    parser.add_argument("--root", required=True, help="person_id whose ancestors are examined")
    parser.add_argument("--link", action="append", help="relationship_id to test; repeat it to test several at once, such as both parents; without it, print the review queue")
    parser.add_argument("--strict-status", action="store_true", help="treat single-source links as open too")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        links, notes = load_links(args.case_dir)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for note in notes:
        print(f"note: {note}", file=sys.stderr)
    if args.root not in {person for link in links for person in link}:
        print(f"error: {args.root} has no usable parent link", file=sys.stderr)
        return 1
    looped = find_cycle(links, args.root)
    if looped:
        print(f"error: {looped} is recorded as their own ancestor; correct the register first", file=sys.stderr)
        return 1
    if args.link:
        line, wrong = ancestors(links, args.root) | {args.root}, []
        for number in args.link:
            key = next((key for key, row in links.items() if number in row["ids"]), None)
            if not key or key[0] not in line:
                print(f"error: {number} is not in the pedigree of {args.root}" if key else f"error: no usable parent link {number}", file=sys.stderr)
                return 1
            wrong.append(key)
        lost, names = sorted(impact(links, args.root, *wrong)), " and ".join(args.link)
        result = {"root": args.root, "link": args.link[0] if len(args.link) == 1 else args.link, "lost_ancestors": lost}
        text = f"If {names} {'is' if len(args.link) == 1 else 'are'} wrong, {len(lost)} ancestors of {args.root} drop out: {', '.join(lost) or 'none'}"
    else:
        result = review_queue(links, args.root, CORROBORATED if args.strict_status else SUPPORTED)
        text = "\n".join("{lost_ancestors:>4}  {relationship_id}  {child} <- {parent}  {status}".format(**row) + (f"  against it: {', '.join(row['against'])}" if row["against"] else "")
                         for row in result) or "No open links in this pedigree."
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
