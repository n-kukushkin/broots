"""What rests on a parent-child link: which ancestors drop out if the link is wrong.

Reads relationships from one notebook or a case directory. Never writes to either.

An ancestor is lost only when no other path leads to them. The same couple can
enter a pedigree twice, and then one broken link does not remove them.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from .evidence import CORROBORATED, SAFE_ID, SUPPORTED, Tie, circle, clean, read_rows, relations, split_ids, ties


def load_links(case_dir):
    """({(child, parent): link}, notes): the parents by birth, or by what the record leaves open. What a link holds: evidence.relations."""
    path = Path(case_dir) / "relationship-register.csv"
    return parent_links(ties(read_rows(path, "relationship_id", required=True)))


def notebook_ties(path):
    """Use the same evidence rules with no CSV projection or sibling files."""
    from .migrate import read_notebook

    for record in read_notebook(path)["records"]:
        if record["kind"] != "relationship":
            continue
        key, fields = record["id"], record["fields"]
        if not SAFE_ID.fullmatch(key):
            raise ValueError("Invalid relationship identifier for impact")
        yield Tie(key, clean(fields, "kind").casefold(), clean(fields, "from"), clean(fields, "to"),
                  role=clean(fields, "role").casefold(), status=clean(fields, "state").casefold() or "unassessed",
                  sources=tuple(split_ids(clean(fields, "supports"))),
                  against=tuple(split_ids(clean(fields, "challenges"))), why=clean(fields, "reason"),
                  alternatives=tuple(split_ids(clean(fields, "alternatives"))))


def parent_links(statements):
    found, notes = relations(statements)
    links = {}
    for (kind, parent, child), link in found.items():
        if kind == "parent-of" and link["role"]:
            notes += [f"{number}: left out as {link['role']}" for number in link["ids"]]
        elif kind == "parent-of":
            links[child, parent] = link
    return links, notes


def parents_of(links, without=frozenset()):
    parents = defaultdict(set)
    for child, parent in links:
        if (child, parent) not in without:
            parents[child].add(parent)
    return parents


def find_cycle(links, root):
    """A person of this pedigree who is their own ancestor, or None."""
    parents, line = parents_of(links), ancestors(links, root) | {root}
    return circle({person: parents[person] for person in sorted(line) if person in parents})


def ancestors(links, root, without=frozenset()):
    parents, found, queue = parents_of(links, without), set(), [root]
    while queue:
        for parent in parents.get(queue.pop(), ()):
            if parent not in found:
                found.add(parent)
                queue.append(parent)
    return found


def impact(links, root, *wrong):
    """Ancestors of root that have no remaining path once these links are removed."""
    return ancestors(links, root) - ancestors(links, root, frozenset(wrong))


def lost_by_each(links, root, wanted):
    """{link: how many ancestors drop out without it}, for many links in one walk over the pedigree.

    Everybody is placed below the last point that every way from root to them passes. Such a point may be a person or a
    wanted link. The ancestors a link carries are then those placed below it. Needs a pedigree without a circle.
    """
    line = ancestors(links, root) | {root}
    parents, children = defaultdict(list), defaultdict(list)
    for child, parent in links:
        if child in line:
            parents[child].append(parent)
            children[parent].append(child)
    waiting = {person: len(children[person]) for person in line}
    order, above, depth = [root], {root: None}, {root: 0}
    for person in order:  # grows while it is read: a person comes after all their descendants
        for parent in parents[person]:
            waiting[parent] -= 1
            if waiting[parent]:
                continue
            ways = []
            for child in children[parent]:
                if (child, parent) in wanted:
                    above[child, parent], depth[child, parent] = child, depth[child] + 1
                    ways.append((child, parent))
                else:
                    ways.append(child)
            meet = ways[0]
            for way in ways[1:]:
                while meet != way:
                    if depth[meet] >= depth[way]:
                        meet = above[meet]
                    else:
                        way = above[way]
            above[parent], depth[parent] = meet, depth[meet] + 1
            order.append(parent)
    carried = defaultdict(int)
    for person in reversed(order[1:]):
        place = above[person]
        carried[place] += carried[person] + 1
        if place in wanted:
            carried[above[place]] += carried[place]
    return {link: carried[link] for link in wanted if link[0] in line}


def review_queue(links, root, accepted=SUPPORTED):
    """Links of the pedigree that are not proven, or not as well as asked for, the most consequential first."""
    lost = lost_by_each(links, root, {link for link, row in links.items() if row["standing"] != "proven" or row["status"] not in accepted})
    rows = [{"relationship_id": "+".join(links[link]["ids"]), "child": link[0], "parent": link[1], "status": links[link]["status"],
             "standing": links[link]["standing"], "against": links[link]["against"], "lost_ancestors": number} for link, number in lost.items()]
    return sorted(rows, key=lambda r: (-r["lost_ancestors"], r["relationship_id"]))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots impact", description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--case-dir")
    source.add_argument("--notebook", type=Path, help="read relationship records from a trial notebook only")
    parser.add_argument("--root", required=True, help="person_id whose ancestors are examined")
    parser.add_argument("--link", action="append", help="relationship_id to test; repeat it to test several at once, such as both parents; without it, print the review queue")
    parser.add_argument("--strict-status", action="store_true", help="treat single-source links as open too")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.notebook is not None:
            links, notes = parent_links(notebook_ties(args.notebook))
        else:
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
