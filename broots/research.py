"""One open case for every program: people, links, dated events, sources and searches, whatever the family is written in.

open_case(PLACE) reads family.md, a folder of registers or a tree made from a GEDCOM file, and gives the same Research. It writes nothing and
judges nothing: what a statement is worth is asked of evidence.py, what a date means of dates.py.
"""
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import commits, dates
from .evidence import NON_BIOLOGICAL, Tie, clean, read_rows, relations, split_ids, standing, status_of, ties
from .family import Record, date_of
from .tree import Tree, node_of, tells_death

# What programs and people call the same event.
KINDS = {"birth": "birt born birth", "christening": "chr bapm bapt christening christened baptism baptised baptized", "death": "deat died death",
         "burial": "buri crem burial buried cremation", "marriage": "marr married marriage wedding", "divorce": "div divorce divorced",
         "residence": "resi lived residence census cens", "probate": "prob will probate", "adoption": "adop adoption"}
KIND = {word: kind for kind, words in KINDS.items() for word in words.split()}
QUIET = {"NAME", "SEX", "FAMC", "FAMS", "HUSB", "WIFE", "CHIL", "OBJE", "SOUR", "NOTE", "CHAN", "_UPD", "RIN", "_UID", "UID"}


@dataclass
class Person:
    id: str
    name: str
    sex: str = ""  # M, F or empty: the record does not say
    living: str = "unknown"
    also: tuple = ()  # other ways the name is written


@dataclass
class Event:
    id: str
    kind: str
    people: tuple
    date: dates.Span
    place: str = ""
    sources: tuple = ()
    standing: str = "open"
    words: str = ""  # as the record calls it
    spot: tuple = ()  # latitude, longitude

    def shown(self):
        return ", ".join(part for part in (self.date.text, self.place) if part)


@dataclass
class Source:
    """What the programs ask of a source today. A tree names neither a kind nor people: that is "not said", and "next" relies on it."""
    id: str
    kind: str = ""  # as written, for example "family memory"
    people: tuple = ()


@dataclass
class Search:
    """One line of the search log, as somebody wrote it. What it proves is for coverage.py to say."""
    id: str
    when: str = ""
    people: tuple = ()
    goal: str = ""
    query: str = ""
    filters: str = ""
    source: str = ""
    result: str = ""
    found: tuple = ()  # numbers of sources
    blocker: str = ""
    next: str = ""
    scope: str = ""


def ids_in(text):
    return tuple(filter(None, re.split(r"[;,\s]+", text or "")))


def searches(rows):
    """The rows of search-log.csv."""
    get = lambda row, name: " ".join((row.get(name) or "").split())
    return [Search(get(row, "search_id"), get(row, "timestamp"), ids_in(row.get("target_person_ids")), get(row, "research_goal"), get(row, "query"), get(row, "filters"), get(row, "source_or_domain"),
                   get(row, "result_status"), ids_in(row.get("artifact_ids")), get(row, "blocker"), get(row, "next_step"), get(row, "scope")) for row in rows]


@dataclass
class Research:
    place: str
    people: dict = field(default_factory=dict)
    links: dict = field(default_factory=dict)  # as evidence.relations gives them
    events: list = field(default_factory=list)
    sources: dict = field(default_factory=dict)  # id: Source
    searches: list = field(default_factory=list)  # Search, in the order of the log
    notes: list = field(default_factory=list)
    rejected: set = field(default_factory=set)  # (parent, child, role): links that somebody looked at and rejected, and nothing else supports. Role None: of any kind

    def index(self):
        """Events by person and kind, parents and partners. Call it again after a change."""
        self.by, self.parents, self.partners = defaultdict(lambda: defaultdict(list)), defaultdict(dict), defaultdict(dict)
        for event in self.events:
            for person in event.people:
                self.by[person][event.kind].append(event)
        for (kind, a, b), link in self.links.items():
            if kind == "parent-of":
                self.parents[b][a] = link
            else:
                self.partners[a][b] = self.partners[b][a] = link
        return self

    def name(self, person):
        one = self.people.get(person)
        return f"{person} {one.name}".strip() if one else person

    def add(self, event):
        """The same event told twice, by the row of the person and by a row of its own, is one event."""
        for old in self.events_of.get((event.people, event.kind), []):
            if event.kind != "other" and old.date.text.casefold() == event.date.text.casefold() and (not old.place or not event.place or old.place in event.place or event.place in old.place):
                old.place, old.spot, old.sources = old.place or event.place, old.spot or event.spot, old.sources or event.sources
                return
        self.events.append(event)
        self.events_of.setdefault((event.people, event.kind), []).append(event)

    events_of: dict = field(default_factory=dict, repr=False)


def split_names(text):
    return [name.strip() for name in text.split(";") if name.strip()]  # not at commas: "Oak, Ann" is one name


def from_tables(tables, place):
    """Rows of the registers, by the name of the file."""
    case = Research(str(place))
    spots = {clean(row, "place_name"): (float(row["latitude"]), float(row["longitude"])) for row in tables.get("place-register.csv", []) if str(row.get("latitude") or "") and str(row.get("longitude") or "")}
    for row in tables["person-register.csv"]:
        person = clean(row, "person_id")
        case.people[person] = Person(person, clean(row, "preferred_label"), clean(row, "sex")[:1].upper(), clean(row, "living_status").casefold() or "unknown",
                                     tuple(dict.fromkeys(split_names(clean(row, "names_as_written")) + split_names(clean(row, "normalized_name_variants")))))
    for row in tables.get("claims-register.csv", []):
        kind, about = KIND.get(clean(row, "claim_type").casefold(), ""), split_ids(clean(row, "subject_person_ids"))
        if kind in ("birth", "death") and len(about) == 1:
            said = clean(row, "claim_text").partition(":")[2].strip() or clean(row, "claim_text")
            when = date_of(said)
            case.add(Event(clean(row, "claim_id"), kind, tuple(about), dates.of(when) if re.search(r"\d", when) else dates.NONE, said[len(when):].strip(" ,") if re.search(r"\d", when) else said,
                           tuple(split_ids(clean(row, "artifact_ids"))), standing(row), clean(row, "claim_text")))
    for row in tables.get("event-register.csv", []):
        where = clean(row, "place_name")
        case.add(Event(clean(row, "event_id"), KIND.get(clean(row, "event_type").casefold(), "other"), tuple(split_ids(clean(row, "person_id"))), dates.of(clean(row, "date")), where,
                       tuple(split_ids(clean(row, "artifact_ids"))), standing(row), clean(row, "event_type"), spots.get(where, ())))
    told = {(person, event.kind) for event in case.events for person in event.people}
    for row in tables["person-register.csv"]:
        for column, kind in (("birth_estimate", "birth"), ("death_estimate", "death")):
            if clean(row, column) and (clean(row, "person_id"), kind) not in told:
                case.add(Event(f"{clean(row, 'person_id')} {column}", kind, (clean(row, "person_id"),), dates.of(clean(row, column)), words=column))
    told = ties(tables.get("relationship-register.csv", []))
    case.links, notes = relations(told)
    case.notes += notes
    case.rejected = {(tie.a, tie.b, tie.role if tie.role in NON_BIOLOGICAL else "" if tie.role else None) for tie in told if tie.kind == "parent-of" and tie.status == "contradicted"}
    for (_, a, b), link in case.links.items():
        lost = [person for person in (a, b) if person not in case.people]
        if lost:
            raise ValueError(f"{link['ids'][0]}: there is no person {lost[0]} in person-register.csv")
    case.sources = {one: Source(one, row.get("source_type") or "", ids_in(row.get("person_ids")))
                    for row in tables.get("artifact-register.csv", []) for one in [clean(row, "artifact_id")]}
    case.searches = searches(tables.get("search-log.csv", []))
    return case.index()


def from_tree(tree, place):
    case, ids, couples = Research(str(place)), {row["xref"]: row["person_id"] for row in tree.people}, defaultdict(list)
    case.people = {row["person_id"]: Person(row["person_id"], row["name"]) for row in tree.people}
    facts, denied = tree.living_facts(), []
    for fact in facts:
        if fact["kind"] in ("HUSB", "WIFE") and fact["value"] in ids:
            couples[fact["owner"]].append(ids[fact["value"]])
        elif fact["kind"] == "NAME" and fact["owner"] in ids:
            person, name = case.people[ids[fact["owner"]]], " ".join(fact["value"].replace("/", " ").split())
            if name and name != person.name and name not in person.also:
                person.also += (name,)
        elif fact["kind"] == "SEX" and fact["owner"] in ids and fact["value"][:1].upper() in ("M", "F"):
            case.people[ids[fact["owner"]]].sex = fact["value"][0].upper()
    for fact in facts:
        about = (ids[fact["owner"]],) if fact["owner"] in ids else tuple(couples.get(fact["owner"], ()))
        if fact["kind"] in QUIET or not about:
            continue
        when, where = fact["date"], fact["place"]
        if fact["details"] and not (when and where):  # a date with something below it stays in the details
            node = node_of(fact)
            when, where = when or node.get("DATE"), where or node.get("PLAC")
        if fact["owner"] in ids and tells_death(fact):
            case.people[about[0]].living = "deceased"
        elif fact["kind"] in ("DEAT", "BURI", "CREM"):
            denied.append((about[0], f"{case.name(about[0])}: \"{fact['kind']} {fact['value']} {fact['date']}\" does not say that this person died; treated as perhaps living"))
            continue
        if when or where:
            words = fact["value"] if fact["value"] not in ("", "Y") else ""
            row = dict(fact, status="unresolved" if fact["status"] == "imported" else fact["status"])
            case.events.append(Event(fact["fact_id"], KIND.get(fact["kind"].casefold(), "other"), about, dates.of(when), where, tuple(split_ids(fact["source_ids"])), standing(row),
                                     " ".join((words or fact["kind"]).split())))
    case.notes += [note for person, note in denied if case.people[person].living == "unknown"]
    case.links, _ = relations(Tie(f"{row['parent_or_partner']} {row['person']}".strip(), clean(row, "type").casefold(), clean(row, "parent_or_partner"), clean(row, "person"), clean(row, "role").casefold(),
                                  "unresolved" if row["status"] == "imported" else status_of(row), tuple(split_ids(clean(row, "source_ids"))), why=clean(row, "why"))
                              for row in tree.links if row["parent_or_partner"] != row["person"])
    case.rejected = {(row["parent_or_partner"], row["person"], row["role"]) for row in tree.links if row["type"] == "parent-of" and row["status"] == "contradicted"}
    case.sources = {row["xref"]: Source(row["xref"]) for row in tree.records if row["kind"] == "SOUR"}
    return case.index()


REGISTERS = {"person-register.csv": "person_id", "claims-register.csv": "claim_id", "event-register.csv": "event_id", "place-register.csv": "place_id",
             "relationship-register.csv": "relationship_id", "artifact-register.csv": "artifact_id", "search-log.csv": "search_id"}


def open_registers(folder):
    """The registers of a folder, whatever else lies there."""
    folder = Path(folder)
    return from_tables({name: read_rows(folder / name, key, name == "person-register.csv") for name, key in REGISTERS.items()}, folder)


def open_case(place="."):
    """The case in a folder or a file. A tree leads for people and links once there is one; name family.md itself to read that."""
    path = Path(place)
    return commits.steady(path.parent if path.is_file() else path, lambda: read_case(path))


def source(path):
    """Choose by the entry file, never by which sources happened to parse successfully."""
    if path.is_file():
        return "family.md", path
    for folder in (path, path / "tree"):
        if (folder / "people.csv").is_file():
            return "the tree", folder
    if (path / "person-register.csv").is_file():
        return "the registers", path
    if (path / "family.md").is_file():
        return "family.md", path / "family.md"
    raise ValueError(f"{path}: no family.md, no registers and no tree here")


def read_case(path):
    name, path = source(path)
    if name == "the tree":
        return from_tree(Tree.load(path), path)
    if name == "the registers":
        return open_registers(path)
    record = Record(path)
    if record.errors:
        raise ValueError(f'{path.name} needs corrections first; run "check"\n  ' + "\n  ".join(record.errors[:5]))
    return from_tables(record.tables(), path)


def biological(link):
    return link["role"] not in NON_BIOLOGICAL
