"""One family in two or three places at once: family.md, the tree and the registers. Says where they contradict each other; chooses nothing.

The places share one numbering: P-12 is the same person everywhere. family.md may hold fewer people than the tree, that is no mistake.
"""
from pathlib import Path

from . import dates
from .names import name_words, unnamed
from .research import open_case
from .tree import Tree

WORDS = {"deceased": "dead", "living": "living", "unknown": "not known"}


def places(folder):
    """{name of the place: Research} for everything that can be read here."""
    folder, found = Path(folder), {}
    for name, path, there in (("family.md", folder / "family.md", folder / "family.md"), ("the tree", folder / "tree", folder / "tree" / "people.csv"), ("the registers", folder, folder / "person-register.csv")):
        if there.is_file():
            try:
                if name == "the registers" and "the tree" in found:
                    continue  # a folder with both is led by its tree
                found[name] = open_case(path)
            except (OSError, ValueError, KeyError):
                continue  # each place is checked by its own program
    return found


def rejected(name, case):
    """{(parent, child)} that this place has looked at and rejected."""
    if name == "the tree":
        rows = [(row["parent_or_partner"], row["person"]) for row in Tree.load(case.place).links if row["type"] == "parent-of" and row["status"] == "contradicted"]
        return set(rows) - {(a, b) for b, above in case.parents.items() for a in above}
    return set()


def differences(first, a, second, b):
    """([what cannot both be true], [what one place knows and the other does not])."""
    hard, soft = [], []
    for person in [one for one in a.people if one in b.people]:
        one, other = a.people[person], b.people[person]
        words = [{word for name in (who.name, *who.also) if not unnamed(name) for word in name_words(name)} for who in (one, other)]
        if all(words) and not words[0] & words[1]:
            hard.append(f"{person} is {one.name} in {first} and {other.name} in {second}: one number for two people. Give the person in {first} the number that {second} uses")
            continue
        if {one.living, other.living} == {"living", "deceased"}:
            hard.append(f"{person} {one.name} is {WORDS[one.living]} in {first} and {WORDS[other.living]} in {second}")
        for kind in ("birth", "death"):
            mine, theirs = ([event for event in case.by[person][kind] if event.date and event.standing != "refuted"] for case in (a, b))
            if mine and theirs and all(dates.apart(x.date, y.date) for x in mine for y in theirs):
                soft.append(f"{person} {one.name}, {kind}: {mine[0].date.text} in {first}, {theirs[0].date.text} in {second}")
        for parent, link in a.parents.get(person, {}).items():
            if parent in b.people:
                mirror = b.parents.get(person, {}).get(parent)
                if mirror is None and (parent, person) not in rejected(second, b):
                    soft.append(f"{a.name(parent)} is a parent of {a.name(person)} in {first}, not in {second}")
                elif mirror and (link["standing"] == "proven") != (mirror["standing"] == "proven"):
                    sure, open_ = (first, second) if link["standing"] == "proven" else (second, first)
                    soft.append(f"{a.name(parent)} as a parent of {a.name(person)} is proven in {sure}, not in {open_}")
        if person in b.parents:
            soft += [f"{b.name(parent)} is a parent of {b.name(person)} in {second}, not in {first}" for parent in b.parents[person]
                     if parent in a.people and parent not in a.parents.get(person, {}) and (parent, person) not in rejected(first, a)]
    for (one, other, case), (name, theirs) in zip(((first, second, a), (second, first, b)), ((second, b), (first, a))):
        for parent, child in sorted(rejected(name, theirs)):
            if parent in case.parents.get(child, {}):
                hard.append(f"{case.name(parent)} as a parent of {case.name(child)} was rejected in {name} and still stands in {one}")
    return hard, soft


def look(folder):
    """The same for all places of one folder, in pairs."""
    found, hard, soft = list(places(folder).items()), [], []
    for at, (first, a) in enumerate(found):
        for second, b in found[at + 1:]:
            more, less = differences(first, a, second, b)
            hard += more
            soft += less
    return hard, soft


def warning(folder):
    """One line for programs that read only one of the places."""
    folder = Path(folder)
    if not folder.is_dir():
        return ""
    hard, soft = look(folder)
    return f"note: family.md and the other tables of this folder say different things in {len(hard) + len(soft)} places; this answer uses only one of them. See: check" if hard or soft else ""
