"""One family in two or three places at once: family.md, the tree and the registers. Says where they contradict each other; chooses nothing.

The places share one numbering: P-12 is the same person everywhere. family.md may hold fewer people than the tree, that is no mistake.
view() is the one answer that every program, and later every service, asks before it writes something down for others: what was read, what could not be
read, what contradicts, and the revision of all of it.
"""
import hashlib
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import commits, dates
from .coverage import alike, family_name
from .names import PATRONYMIC, name_words, unnamed
from .research import REGISTERS, open_case, open_registers, source
from .tree import COLUMNS

WORDS = {"deceased": "dead", "living": "living", "unknown": "not known"}


@dataclass
class View:
    folder: Path
    places: dict = field(default_factory=dict)  # {name: Research}: read and compared
    missing: list = field(default_factory=list)  # names of places that are not there. That is no mistake
    invalid: dict = field(default_factory=dict)  # {name: why it cannot be read}. That is one, and never passed over
    hard: list = field(default_factory=list)  # what cannot both be true
    soft: list = field(default_factory=list)  # what one place knows and the other does not
    lives: list = field(default_factory=list)  # people who live in one place and are dead in the other
    revision: str = ""

    def as_data(self):
        return {"revision": self.revision, "compared": list(self.places), "missing": self.missing, "invalid": self.invalid, "conflicts": self.hard, "differences": self.soft}


def files(folder, record="family.md"):
    """{name of the place: the files that make it}, as far as they are there."""
    folder = Path(folder)
    tree = folder if (folder / "people.csv").is_file() else folder / "tree"
    found = {"family.md": [folder / record], "the tree": [tree / f"{name}.csv" for name in COLUMNS], "the registers": [folder / name for name in REGISTERS]}
    return {name: [path for path in paths if path.is_file()] for name, paths in found.items()}


def revision(folder, record="family.md"):
    """A short digest of everything the family is written in. The same words, the same revision, on any computer."""
    return revision_of(written(folder, record))


def written(folder, record="family.md"):
    """[(place, name of the file, sha256)] of everything the family is written in."""
    found = {**files(folder, record), "stories": [path for path in (Path(folder) / "stories").glob("*.md") if not path.name.startswith(".")]}
    return [(place, path.name, hashlib.sha256(path.read_bytes()).hexdigest()) for place, paths in found.items() for path in paths]


def revision_of(digests):
    """The same out of (place, name of the file, sha256), for whoever has read the files already."""
    return hashlib.sha256("".join(f"{place} {name} {mark}\n" for place, name, mark in sorted(digests)).encode("utf-8")).hexdigest()[:12]


def script(words):
    return {unicodedata.name(word[0], "?").split()[0] for word in words}


def one_name(one, other):
    """"" when two cards may bear one name; "two people" when they share nothing; otherwise a question that only a person can answer."""
    names = [[name for name in (who.name, *who.also) if not unnamed(name)] for who in (one, other)]
    words = [{word for name in side for word in name_words(name)} for side in names]
    if not all(words):
        return ""
    if not script(words[0]) & script(words[1]):
        return "the names are in different letters and were not compared"
    if not words[0] & words[1]:
        return "two people"
    given = [{word for name in side for word in name_words(name) if word != family_name(name) and not PATRONYMIC.fullmatch(word)} - {family_name(name) for name in side} for side in names]
    if all(given) and not any(a == b or min(len(a), len(b)) == 1 and a[0] == b[0] or alike(a, b) for a in given[0] for b in given[1]):
        return "the family name agrees, the given name does not"
    return ""


def rejects(case, parent, child, link):
    """This place has looked at the link and rejected it, and holds no other of the same two people."""
    return parent not in case.parents.get(child, {}) and any((parent, child, role) in case.rejected for role in (None, link["role"]))


def differences(first, a, second, b):
    """([what cannot both be true], [what one place knows and the other does not])."""
    hard, soft = [], []
    for person in [one for one in a.people if one in b.people]:
        one, other = a.people[person], b.people[person]
        doubt = one_name(one, other)
        if doubt == "two people":
            hard.append(f"{person} is {one.name} in {first} and {other.name} in {second}: one number for two people. Give the person in {first} the number that {second} uses")
            continue
        if doubt:
            soft.append(f"{person} is {one.name} in {first} and {other.name} in {second}: {doubt}. Is it one person? Then write the other name under \"written as\"")
        if {one.living, other.living} == {"living", "deceased"}:
            hard.append(f"{person} {one.name} is {WORDS[one.living]} in {first} and {WORDS[other.living]} in {second}")
        for kind in ("birth", "death"):
            mine, theirs = ([event for event in case.by[person][kind] if event.date and event.standing != "refuted"] for case in (a, b))
            if mine and theirs and all(dates.apart(x.date, y.date) for x in mine for y in theirs):
                soft.append(f"{person} {one.name}, {kind}: {mine[0].date.text} in {first}, {theirs[0].date.text} in {second}")
        for parent, link in a.parents.get(person, {}).items():
            if parent in b.people:
                mirror = b.parents.get(person, {}).get(parent)
                if mirror is None and not rejects(b, parent, person, link):
                    soft.append(f"{a.name(parent)} is a parent of {a.name(person)} in {first}, not in {second}")
                elif mirror and (link["standing"] == "proven") != (mirror["standing"] == "proven"):
                    sure, open_ = (first, second) if link["standing"] == "proven" else (second, first)
                    soft.append(f"{a.name(parent)} as a parent of {a.name(person)} is proven in {sure}, not in {open_}")
        if person in b.parents:
            soft += [f"{b.name(parent)} is a parent of {b.name(person)} in {second}, not in {first}" for parent in b.parents[person]
                     if parent in a.people and parent not in a.parents.get(person, {}) and not rejects(a, parent, person, b.parents[person][parent])]
    for one, case, name, theirs in ((first, a, second, b), (second, b, first, a)):
        for child, above in sorted(case.parents.items()):
            hard += [f"{case.name(parent)} as a parent of {case.name(child)} was rejected in {name} and still stands in {one}" for parent, link in sorted(above.items()) if rejects(theirs, parent, child, link)]
    return hard, soft


def view(folder, record="family.md"):
    """Every place of one folder, read and compared in pairs. record: another name of the file that stands for family.md."""
    return commits.steady(folder, lambda: compared(folder, record))


def compared(folder, record):
    seen, there = View(Path(folder), revision=revision(folder, record)), files(folder, record)
    for name, paths in there.items():
        if not paths:
            seen.missing.append(name)
            continue
        try:
            seen.places[name] = open_registers(folder) if name == "the registers" else open_case(paths[0] if name == "family.md" else paths[0].parent)
        except (OSError, ValueError, KeyError) as error:
            seen.invalid[name] = str(error).splitlines()[0] if str(error) else type(error).__name__
    seen.hard = [f"{name} cannot be read and was compared with nothing: {why}" for name, why in seen.invalid.items()]
    found = list(seen.places.items())
    for at, (first, a) in enumerate(found):
        for second, b in found[at + 1:]:
            more, less = differences(first, a, second, b)
            seen.hard += more
            seen.soft += less
            seen.lives += [person for person in a.people if person in b.people and {a.people[person].living, b.people[person].living} == {"living", "deceased"}]
    return seen


def alive(seen):
    """Rows of everybody who lives, or was born less than 110 years ago, according to any place. A book that is made from one place must know them all."""
    year = date.today().year - 110
    recent = lambda case, person: any(event.date.last and event.date.last.year >= year for event in case.by[person]["birth"])
    return [{"person_id": one.id, "preferred_label": "; ".join((one.name, *one.also)), "living_status": "living"} for case in seen.places.values() for one in case.people.values()
            if one.living == "living" or one.living != "deceased" and recent(case, one.id)]


def look(folder):
    """([what cannot both be true], [what one place knows and the other does not])."""
    seen = view(folder)
    return seen.hard, seen.soft


def selected(place):
    """Use the very same read for the answer and its warnings, including explicit family.md."""
    path = Path(place)
    folder = path if path.is_dir() else path.parent if path.name == "family.md" else None
    if folder is None:
        return open_case(path), View(path.parent)

    def read():
        name, _ = source(path)
        seen = view(folder)
        # Preserve the full diagnostic for a broken primary, never substitute a secondary.
        return (seen.places[name] if name in seen.places else open_case(path)), seen

    return commits.steady(folder, read)


def for_person(place, person):
    case, seen = selected(place)
    if not case.people:
        raise ValueError("the record has no people yet")
    count = len(seen.hard) + len(seen.soft)
    note = f"note: family.md and the other tables of this folder say different things in {count} places; this answer uses only one of them. See: check" if count else ""
    return case, person or next(iter(case.people)), note
