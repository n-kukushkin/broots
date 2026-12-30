"""The family tree of broots: open tables, with GEDCOM as the door in and out.

The folder "tree" holds the tree itself. Any program can read it:
  people.csv      one line for each person: our number, the number in the outside file, name
  facts.csv       one line for each statement about a person or a couple
  links.csv       one line for each parent of each child and for each couple, with its own proof
  records.csv     everything else in the file: sources, notes, places, the head
  imports/        every file that was taken in, untouched
  journal.jsonl   every change: when, why, before, after. "undo" reads it

What comes from a file is "imported": somebody says so. It becomes more only
when you name a source with "set". A new export of the outside tree never
overwrites what you changed: "compare" shows both, "take" takes what you choose.
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import re
import sys
import uuid
from collections import Counter, defaultdict
from pathlib import Path

from . import commits, dates, exchange, gedcom, textio
from .evidence import NON_BIOLOGICAL, OPEN, SUPPORTED, circle
from .family import NOT_A_DEATH, into_git, known_death, not_yet
from .gedcom import Node

COLUMNS = {
    "people": ["person_id", "xref", "uid", "name"],
    "facts": ["fact_id", "owner", "kind", "value", "date", "place", "details", "order", "status", "source_ids", "why", "origin", "as_imported"],
    "links": ["parent_or_partner", "type", "person", "role", "family", "status", "source_ids", "why"],
    "records": ["xref", "kind", "value", "details", "origin"],
}
LARGEST = 300_000_000  # bytes of a GEDCOM file: more than a million people
KEYS = {"facts": ("fact_id",), "people": ("person_id",), "links": ("family", "type", "parent_or_partner", "person"), "records": ("xref", "kind")}
STATUSES = {"imported", "contradicted", *SUPPORTED, *OPEN}
PARENTS = {"HUSB": "father", "WIFE": "mother"}
POINTERS = {"HUSB": "INDI", "WIFE": "INDI", "CHIL": "INDI", "FAMC": "FAM", "FAMS": "FAM"}
# When the outside program last touched a record says nothing about the family.
NOISE = {"_UPD", "CHAN", "RIN"}
WEB = re.compile(r"https?://", re.I)
NO_NAME = {"FORM", "TYPE", "MEDI", "_POSITION"}  # said of a picture, but many pictures share it
WORDS = {"BIRT": "born", "DEAT": "died", "NAME": "name", "MARR": "married", "DIV": "divorced", "BURI": "buried", "CHR": "christened", "BAPM": "baptised",
         "RESI": "lived", "OCCU": "work", "NOTE": "note", "SEX": "sex", "OBJE": "picture", "SOUR": "source", "EVEN": "event",
         "CHIL": "child", "HUSB": "husband", "WIFE": "wife", "FAMC": "child in family", "FAMS": "partner in family"}


def pack(nodes):
    return json.dumps([node.pack() for node in nodes], ensure_ascii=False, separators=(",", ":")) if nodes else ""


def unpack(text):
    return [Node.unpack(row) for row in json.loads(text)] if text else []


def said(fact):
    """What a statement says, without our own remarks."""
    return [fact["value"], fact["date"], fact["place"], fact["details"]]


def fact_of(owner, node, origin):
    """A statement as a row. Date and place get their own columns when they are plain; everything else stays in "details"."""
    own = {}
    for tag, column in (("DATE", "date"), ("PLAC", "place")):
        found = [kid for kid in node.kids if kid.tag == tag]
        own[column] = found[0].value if len(found) == 1 and found[0].value and not found[0].kids else ""
    rest = [kid for kid in node.kids if not (kid.tag == "DATE" and own["date"] or kid.tag == "PLAC" and own["place"])]
    order = " ".join(kid.tag for kid in node.kids) if len(rest) < len(node.kids) else ""
    row = dict(owner=owner, kind=node.tag, value=node.value, **own, details=pack(rest), order=order, status="imported", source_ids="", why="", origin=origin)
    return dict(row, as_imported=json.dumps(said(row), ensure_ascii=False))


def node_of(fact):
    rest, kids = unpack(fact["details"]), []
    plain = {"DATE": fact["date"], "PLAC": fact["place"]}
    for tag in fact["order"].split():
        if plain.get(tag):
            kids.append(Node(tag, plain.pop(tag)))
        else:
            kids += [rest.pop(next(i for i, kid in enumerate(rest) if kid.tag == tag))] if any(kid.tag == tag for kid in rest) else []
    kids[:0] = [Node(tag, value) for tag, value in plain.items() if value]
    return Node(fact["kind"], fact["value"], kids + rest)


class Tree:
    """The tables in memory. Nothing is written before save()."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.people, self.facts, self.links, self.records = [], [], [], []
        self.revision = ""  # of the tables on the disk when they were read; empty for a tree that is not there yet

    @classmethod
    def load(cls, folder):
        if not Path(folder).is_dir():
            raise ValueError(f"{folder} is missing. Begin with: tree import FILE.ged")
        return commits.steady(folder, lambda: cls(folder).read())

    def read(self):
        tree = self
        tree.revision = tree.on_disk()
        for name, columns in COLUMNS.items():
            path = tree.folder / f"{name}.csv"
            if not path.is_file():
                raise ValueError(f"{path} is missing. Begin with: tree import FILE.ged")
            with open(path, encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            if rows and set(columns) - set(rows[0]):
                raise ValueError(f"{path}: a column is missing: {', '.join(sorted(set(columns) - set(rows[0])))}")
            setattr(tree, name, [{column: row[column] or "" for column in columns} for row in rows])
        return tree

    def on_disk(self):
        """A digest of the tables and the journal as they lie there now."""
        files = [self.folder / name for name in (*(f"{name}.csv" for name in COLUMNS), "journal.jsonl")]
        there = [(path.name, path.read_bytes()) for path in files if path.is_file()]
        return hashlib.sha256(b"".join(f"{name} {len(data)}\n".encode() + data for name, data in there)).hexdigest() if there else ""

    def save(self, why, before):
        """Write every table, and what changed into the journal. Returns the number of the change.
        Refused when somebody else has written since these tables were read: their work would be lost."""
        self.folder.mkdir(parents=True, exist_ok=True)
        with commits.alone(self.folder):
            commits.recover(self.folder)
            if self.on_disk() != self.revision:
                raise ValueError(f"nothing was saved: {self.folder} was changed by somebody else after it was read. Read it again and repeat the change")
            journal, files = self.folder / "journal.jsonl", {}
            old = journal.read_bytes() if journal.exists() else b""
            number = 1 + old.count(b"\n")
            for name, columns in COLUMNS.items():
                text = io.StringIO()
                table = csv.DictWriter(text, columns, lineterminator="\n")
                table.writeheader()
                table.writerows(getattr(self, name))
                files[f"{name}.csv"] = text.getvalue().encode("utf-8")
            entry = {"change": number, "time": datetime.datetime.now().isoformat(timespec="seconds"), "why": why, "rows": changes_between(before, self)}
            files[journal.name] = old + (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8")
            commits.swap(self.folder, files)
            self.revision = self.on_disk()
        return number

    def snapshot(self):
        return {name: {key_of(name, row): dict(row) for row in getattr(self, name)} for name in COLUMNS}

    def keep(self, data):
        """The file as it came, under a name that says when and which."""
        folder = self.folder / "imports"
        folder.mkdir(parents=True, exist_ok=True)
        mark = hashlib.sha256(data).hexdigest()[:8]
        name = next((path.name for path in folder.glob(f"*-{mark}.ged")), f"{datetime.date.today()}-{mark}.ged")
        if not (folder / name).exists() or (folder / name).read_bytes() != data:  # a computer that stopped has left a part of it
            textio.replace_bytes(folder / name, data)
        return name

    def add(self, records, origin):
        """Take records in. Numbers of our own are never used twice."""
        person, fact = (1 + max([int(row[key].split("-")[1]) for row in rows], default=0) for rows, key in ((self.people, "person_id"), (self.facts, "fact_id")))
        for record in records:
            if record.tag not in ("INDI", "FAM") or not record.xref or record.value or record.tag == "FAM" and not record.kids:
                self.records.append(dict(xref=record.xref, kind=record.tag, value=record.value, details=pack(record.kids), origin=origin))
                continue
            if record.tag == "INDI":
                self.people.append(dict(person_id=f"P-{person}", xref=record.xref, uid=record.get("_UID") or record.get("UID"), name=shown(record.get("NAME"))))
                person += 1
            for kid in record.kids:
                self.facts.append(dict(fact_id=f"T-{fact}", **fact_of(record.xref, kid, origin)))
                fact += 1

    def link(self):
        """One row for each parent of each child, out of the families. What was proved about a link stays."""
        ids = {row["xref"]: row["person_id"] for row in self.people}
        known = {key_of("links", row): row for row in self.links}
        families = defaultdict(list)
        for fact in self.living_facts():
            if fact["kind"] in ("HUSB", "WIFE", "CHIL"):
                families[fact["owner"]].append((fact["kind"], ids.get(fact["value"])))
        # GEDCOM writes the kind of a tie at the child: adopted, foster.
        ties = {(fact["owner"], fact["value"]): node_of(fact).get("PEDI").lower() for fact in self.living_facts() if fact["kind"] == "FAMC" and fact["details"]}
        numbers, self.links, seen = {person: xref for xref, person in ids.items()}, [], set()
        for family, members in families.items():
            pair = [(person, PARENTS[kind]) for kind, person in members if kind in PARENTS and person]
            rows = [(parent, "parent-of", child, ties.get((numbers[child], family), "")) for parent, _ in pair for kind, child in members if kind == "CHIL" and child]
            rows += [(pair[0][0], "spouse-of", other, "") for other, _ in pair[1:]]
            for one, kind, other, role in rows:
                row = dict(parent_or_partner=one, type=kind, person=other, role={"birth": "", "adopted": "adoptive"}.get(role, role), family=family, status="imported", source_ids="", why="")
                if key_of("links", row) in seen:
                    continue  # the same child twice in one family
                seen.add(key_of("links", row))
                old = known.get(key_of("links", row))
                if old and old["role"] == row["role"]:
                    row.update({key: old[key] for key in ("status", "source_ids", "why")})
                elif old and old["status"] != "imported":  # what proves or refutes an adoption says nothing about a birth
                    row["why"] = f"as {old['role'] or 'parent by birth'} it was: {'; '.join(filter(None, (old['status'], old['source_ids'], old['why'])))}"
                self.links.append(row)

    def living_facts(self):
        return [fact for fact in self.facts if fact["status"] != "removed"]

    def records_out(self):
        """Back to GEDCOM records, out of the tables alone."""
        below = defaultdict(list)
        for fact in self.living_facts():
            below[fact["owner"]].append(node_of(fact))
        people = [row["xref"] for row in self.people]
        rest = [Node(row["kind"], row["value"], unpack(row["details"]), row["xref"]) for row in self.records]
        people_known = set(people)
        return ([node for node in rest if node.tag == "HEAD"] + [Node("INDI", "", below.get(xref, []), xref) for xref in people]
                + [Node("FAM", "", kids, xref) for xref, kids in below.items() if xref not in people_known]
                + [node for node in rest if node.tag not in ("HEAD", "TRLR")] + [node for node in rest if node.tag == "TRLR"])

    def problems(self):
        """Pointers that lead nowhere or back only one way, and people who are their own ancestors."""
        kinds = {row["xref"]: "INDI" for row in self.people}
        kinds.update({fact["owner"]: "FAM" for fact in self.living_facts() if fact["owner"] not in kinds})
        kinds.update({row["xref"]: row["kind"] for row in self.records if row["xref"]})
        there, found = {(fact["owner"], fact["kind"], fact["value"]) for fact in self.living_facts() if fact["kind"] in POINTERS}, []
        for owner, kind, value in sorted(there):
            if kinds.get(value) != POINTERS[kind]:
                found.append(f"{owner} {kind} {value}: there is no such record")
            elif not any((value, back, owner) in there for back in {"HUSB": ["FAMS"], "WIFE": ["FAMS"], "CHIL": ["FAMC"], "FAMC": ["CHIL"], "FAMS": ["HUSB", "WIFE"]}[kind]):
                found.append(f"{owner} {kind} {value}: the other record does not say so")
        roles = Counter((fact["owner"], fact["kind"]) for fact in self.living_facts() if fact["kind"] in PARENTS)
        found += [f"{owner} has {times} {kind}" for (owner, kind), times in roles.items() if times > 1]
        parents = defaultdict(set)
        for row in self.links:
            if row["type"] == "parent-of" and row["role"] not in NON_BIOLOGICAL:
                parents[row["person"]].add(row["parent_or_partner"])
        looped = circle(parents)
        return found + ([f"{looped}: is recorded as their own ancestor"] if looped else [])

    def new_fact(self, owner, kind, value="", date="", place="", why="", source="", status=""):
        number = 1 + max([int(fact["fact_id"].split("-")[1]) for fact in self.facts], default=0)
        fact = dict(fact_id=f"T-{number}", **fact_of(owner, Node(kind, value, [Node(tag, text) for tag, text in (("DATE", date), ("PLAC", place)) if text]), "ours"))
        fact.update(as_imported="", why=why, source_ids=source, status=status or "unassessed")
        self.place(fact)
        return fact

    def place(self, fact):
        """Beside its like: the order of children, names and marriages in a file means something."""
        near = [at for at, row in enumerate(self.facts) if row["owner"] == fact["owner"]]
        same = [at for at in near if self.facts[at]["kind"] == fact["kind"]]
        later = [at for at in same if int(self.facts[at]["fact_id"][2:]) > int(fact["fact_id"][2:])]
        self.facts.insert(later[0] if later else (same or near or [len(self.facts) - 1])[-1] + 1, fact)

    def free_number(self):
        used = {row["xref"] for row in self.people + self.records} | {fact["owner"] for fact in self.facts}
        return next(number for number in (f"@B{n}@" for n in range(1, len(used) + 2)) if number not in used)

    def values(self, owner, kind):
        return [fact["value"] for fact in self.living_facts() if fact["owner"] == owner and fact["kind"] == kind]

    def new_person(self, name, sex="", **proof):
        xref, number = self.free_number(), 1 + max([int(row["person_id"].split("-")[1]) for row in self.people], default=0)
        self.people.append(dict(person_id=f"P-{number}", xref=xref, uid=uuid.uuid4().hex.upper(), name=shown(name)))
        self.new_fact(xref, "NAME", name, **proof)
        if sex:
            self.new_fact(xref, "SEX", sex, **proof)
        return self.people[-1]

    def join(self, one, kind, other, **proof):
        """Put two people into one family. Returns the others whom this touches: the children of a family all get the new parent."""
        a, b = one["xref"], other["xref"]
        if a == b:
            raise ValueError("nobody can be related to themselves")
        sex = (self.values(a, "SEX") or [""])[0][:1].upper()
        place = {"M": "HUSB", "F": "WIFE"}.get(sex)
        if kind == "parent-of":
            for family in self.values(b, "FAMC"):
                if a in self.values(family, "HUSB") + self.values(family, "WIFE"):
                    raise ValueError(f"{one['name']} is a parent of {other['name']} already")
                free = [role for role in PARENTS if not self.values(family, role) and role == (place or role)]
                if free:
                    self.new_fact(family, free[0], a, **proof)
                    break
            else:
                if self.values(b, "FAMC"):
                    raise ValueError(f"{other['name']} has such a parent already. Say what is wrong there first: tree set \"PARENT CHILD\" --status contradicted")
                family = self.free_number()
                self.new_fact(family, place or "HUSB", a, **proof)
                self.new_fact(family, "CHIL", b, **proof)
                self.new_fact(b, "FAMC", family, **proof)
        else:
            theirs = {"HUSB": "WIFE", "WIFE": "HUSB"}.get(place) or ("HUSB" if (self.values(b, "SEX") or [""])[0][:1].upper() == "M" else "WIFE")
            family = self.free_number()
            self.new_fact(family, {"HUSB": "WIFE", "WIFE": "HUSB"}[theirs], a, **proof)
            self.new_fact(family, theirs, b, **proof)
            self.new_fact(b, "FAMS", family, **proof)
        self.new_fact(a, "FAMS", family, **proof)
        self.link()
        for row in self.links:
            if (row["parent_or_partner"], row["person"]) in ((one["person_id"], other["person_id"]), (other["person_id"], one["person_id"])) and row["family"] == family:
                row.update(status=proof.get("status") or "unassessed", source_ids=proof.get("source", ""), why=proof.get("why", ""))
        names = {row["xref"]: row["name"] for row in self.people}
        return [names.get(child, child) for child in self.values(family, "CHIL") if child != b] if kind == "parent-of" else []


def take_decisions(tree, theirs, chosen, old_rows, old_links):
    """Take statuses, sources and reasons of another installation over. Returns those that were left because we have decided otherwise."""
    now, left, uids = exchange.link_keys(tree), [], {row["xref"]: row["uid"] for row in theirs.people}
    for person in tree.people:
        person["uid"] = person["uid"] or uids.get(person["xref"], "")  # by this we know them again next time
    for one in chosen:
        if one["conflict"]:
            left.append(one)
            continue
        row = one["row"]
        if one["ours"] is None:
            continue  # below: it is not in our tables yet
        if "family" in row:  # links are made anew from the families after every take
            row = next(new for new in tree.links if key_of("links", new) == key_of("links", row))
        row.update(zip(("status", "source_ids", "why"), one["theirs"]))
    new = {id(fact) for fact in tree.facts if id(fact) not in old_rows} | {id(row) for key, row in now.items() if key not in old_links}
    for mine, other in exchange.pairs(tree, theirs):
        if id(mine) in new:  # what came in just now brings its decision along
            mine.update({key: other[key] for key in ("status", "source_ids", "why")})
    wanted, before = {id(one["row"]) for one in chosen if one["ours"] is None}, {fact["owner"] for fact in tree.facts if id(fact) in old_rows}
    number = 1 + max([int(fact["fact_id"].split("-")[1]) for fact in tree.facts], default=0)
    for number, fact in enumerate([fact for fact in exchange.taken_out(tree, theirs) if id(fact) in wanted or fact["owner"] not in before], number):
        tree.place(dict(fact, fact_id=f"T-{number}"))
    tree.link()  # without what they took out
    return left


def key_of(name, row):
    if name == "records" and not row["xref"]:  # the head is one; notes without a number are told apart by what they say
        return row["kind"], "" if row["kind"] in ("HEAD", "TRLR") else hashlib.sha256((row["value"] + row["details"]).encode()).hexdigest()[:12]
    return tuple(row[column] for column in KEYS[name])


def changes_between(before, tree):
    after, rows = tree.snapshot(), []
    for name in COLUMNS:
        for key in {**before[name], **after[name]}:
            old, new = before[name].get(key), after[name].get(key)
            if old != new:
                rows.append({"table": name, "key": list(key), "before": old, "after": new})
    return rows


def shown(name):
    return " ".join(name.replace("/", " ").split())


def brief(what):
    """[value, date, place, details] for a person to read."""
    value, date, place, details = what
    inside = [f"{WORDS.get(node.tag, node.tag)}: {' '.join(node.value.split())[:60]}" for node in unpack(details) if node.value and node.tag not in NOISE]
    return ", ".join(part for part in [" ".join(value.split())[:80], date, place, *inside[:3]] if part) or "yes"


def without_address(what):
    """[value, date, place, details] of a picture with its web address taken out, or None if there is no address or nothing else tells which picture it is."""
    if not what:
        return None
    value, date, place, details = what
    names, rest = [], []

    def clear(node):
        if node.tag == "FILE" and WEB.match(node.value):
            names.append(re.split(r"[?#]", node.value)[0].rstrip("/").rpartition("/")[2])
            node.value = ""
        elif len(node.value.strip()) > 2 and node.tag not in NO_NAME:  # nor do marks such as "Y" tell which picture it is
            rest.append(node.value)
        for kid in node.kids:
            clear(kid)

    nodes = unpack(details)
    for node in nodes:
        clear(node)
    if not names:
        return None
    return [value, date, place, pack(nodes), [] if rest or value else names]  # nothing but an address: then the name of the file has to be the same


def compare(tree, records, settled=()):
    """What another version of the outside tree says differently: [{number, about, kind, change, ours, theirs, conflict}]. The numbers hold for this file and this tree.
    settled: ids of our facts that the other installation took out with a reason. That is its decision, not a line that is missing."""
    ids, ours = {row["xref"]: row for row in tree.people}, defaultdict(list)
    for fact in tree.facts:
        if fact["kind"] not in NOISE:
            ours[fact["owner"]].append(fact)
    have = {(row["kind"], row["xref"]): row for row in tree.records}
    theirs = {record.xref: record for record in records if record.tag in ("INDI", "FAM") and record.xref}
    shared = [row for row in tree.people if row["xref"] in theirs]
    other = [row for row in shared if row["uid"] and (theirs[row["xref"]].get("_UID") or theirs[row["xref"]].get("UID") or row["uid"]) != row["uid"]]
    if other or tree.people and len(shared) * 2 < min(len(tree.people), sum(record.tag == "INDI" for record in theirs.values())):
        raise ValueError(f"this file numbers its people differently ({len(other)} numbers mean somebody else, {len(shared)} of {len(tree.people)} are known). "
                         "It is another tree or another program: import it into a folder of its own")
    found = []

    def note(about, kind, change, mine, new, fact=None, conflict=False):
        found.append(dict(number=len(found) + 1, about=about, kind=kind, change=change, ours=mine, theirs=new, conflict=conflict, fact=fact))

    for xref, record in theirs.items():
        if xref not in ours:
            note(xref, record.tag, "new", None, shown(record.get("NAME")) or "family")
            continue
        new = defaultdict(list)
        for kid in record.kids:
            if kid.tag not in NOISE:
                new[kid.tag].append(fact_of(xref, kid, ""))
        old = defaultdict(list)
        for fact in ours[xref]:
            old[fact["kind"]].append(fact)
        for kind in dict.fromkeys([*new, *old]):
            come, mine = list(new[kind]), []
            for fact in old[kind]:  # what they said before, or what we both say now, is no news
                was = json.loads(fact["as_imported"]) if fact["as_imported"] else None
                same = next((one for one in come if said(one) == was), None) or next((one for one in come if said(one) == said(fact)), None)
                if same:
                    come.remove(same)
                elif was is not None and fact["status"] != "removed" and id(fact) not in settled:
                    mine.append(fact)
            moved = []  # pictures that the site only gave another address, as many sites do in every export
            for fact in mine if kind == "OBJE" else []:
                bare = without_address(said(fact))
                same = bare and next((one for one in come if without_address(said(one)) == bare), None)
                if same:
                    come.remove(same)
                    moved.append((same, fact))
            for one, fact in moved:
                mine.remove(fact)
                note(xref, kind, "changed", said(fact), said(one), fact, said(fact) != json.loads(fact["as_imported"]) or fact["status"] != "imported")
                found[-1]["address_only"] = True
            for i in range(max(len(come), len(mine))):
                one, fact = come[i] if i < len(come) else None, mine[i] if i < len(mine) else None
                note(xref, kind, "changed" if one and fact else "new" if one else "gone", said(fact) if fact else None, said(one) if one else None, fact,
                     bool(fact) and (said(fact) != json.loads(fact["as_imported"]) or fact["status"] != "imported"))
    for xref in ours:
        if xref not in theirs and any(fact["as_imported"] and fact["status"] != "removed" for fact in ours[xref]):
            own = any(fact["status"] not in ("imported", "removed") or not fact["as_imported"] for fact in ours[xref])
            note(xref, "INDI" if xref in ids else "FAM", "gone", ids[xref]["name"] if xref in ids else "family", None, conflict=own)
    for record in records:
        if record.xref and record.tag not in ("INDI", "FAM"):
            row = have.get((record.tag, record.xref))
            if not row or (row["value"], row["details"]) != (record.value, pack(record.kids)):
                note(record.xref, record.tag, "changed" if row else "new", row and row["value"], record.value or record.get("TITL"))
                bare = row and record.tag == "OBJE" and without_address([row["value"], "", "", row["details"]])
                if bare and bare == without_address([record.value, "", "", pack(record.kids)]):
                    found[-1]["address_only"] = True
    return found


def ranges(numbers):
    """1, 2, 3, 7 as "1-3,7", the way take --change reads it."""
    out = []
    for number in numbers:
        if out and out[-1][1] == number - 1:
            out[-1][1] = number
        else:
            out.append([number, number])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def take(tree, records, chosen, origin):
    """Take chosen differences over. Returns those that were left because we have changed the same statement."""
    by, left = {record.xref: record for record in records if record.xref}, []
    facts = {fact["fact_id"]: fact for fact in tree.facts}
    number = 1 + max([int(key.split("-")[1]) for key in facts], default=0)
    for one in chosen:
        if one["conflict"]:
            left.append(one)
        elif one["kind"] in ("INDI", "FAM"):
            if one["change"] == "new":
                tree.add([by[one["about"]]], origin)
                number = 1 + max(int(fact["fact_id"].split("-")[1]) for fact in tree.facts)
            else:
                tree.facts = [fact for fact in tree.facts if fact["owner"] != one["about"]]
                tree.people = [row for row in tree.people if row["xref"] != one["about"]]
        elif not isinstance(one["theirs"], list) and one["change"] != "gone":  # a source, a note, a place
            record = by[one["about"]]
            row = dict(xref=record.xref, kind=record.tag, value=record.value, details=pack(record.kids), origin=origin)
            tree.records = [old for old in tree.records if (old["xref"], old["kind"]) != (row["xref"], row["kind"])] + [row]
        elif one["change"] == "gone":
            tree.facts.remove(one["fact"])
        else:
            new = next(fact for fact in (fact_of(one["about"], kid, origin) for kid in by[one["about"]].kids if kid.tag == one["kind"]) if said(fact) == one["theirs"])
            if one["fact"]:
                one["fact"].update(new)
            else:
                tree.place(dict(fact_id=f"T-{number}", **new))
                number += 1
    names = {fact["owner"]: shown(fact["value"]) for fact in reversed(tree.facts) if fact["kind"] == "NAME" and fact["status"] != "removed"}
    for row in tree.people:
        row["name"] = names.get(row["xref"], row["name"])
    tree.link()
    return left


def undo(tree, number=None):
    """Put the rows of one change back. Refused where a later change touched the same row."""
    entries = [json.loads(line) for line in open(tree.folder / "journal.jsonl", encoding="utf-8")]
    undone = {int(entry["why"].split()[1]) for entry in entries if entry["why"].startswith("undo ")}
    entry = next((one for one in reversed(entries) if (one["change"] == number if number else one["change"] not in undone and not one["why"].startswith("undo "))), None)
    if not entry or entry["change"] == 1:
        raise ValueError("there is no such change" if not entry else "change 1 is the first import: to begin again remove the folder yourself")
    now = tree.snapshot()
    for row in entry["rows"]:
        if now[row["table"]].get(tuple(row["key"])) != row["after"]:
            raise ValueError(f"change {entry['change']} cannot be undone alone: {row['table']} {' '.join(row['key'])} was changed again later. Undo the later change first")
    for name in COLUMNS:
        back = {tuple(row["key"]): row["before"] for row in entry["rows"] if row["table"] == name}
        rows = [back.pop(key_of(name, row), row) if key_of(name, row) in back else row for row in getattr(tree, name)]
        missing = [row for row in back.values() if row]
        setattr(tree, name, [row for row in rows if row] + (missing if name != "facts" else []))
        for row in missing if name == "facts" else ():
            tree.place(row)
    return entry


def find_person(tree, text):
    exact = [row for row in tree.people if text in (row["person_id"], row["xref"], row["xref"].strip("@"))]
    found = exact or [row for row in tree.people if text.casefold() in row["name"].casefold()]
    if len(found) != 1:
        some = "".join(f"\n  {row['person_id']} {row['name']}" for row in found[:10])
        raise ValueError(f"{len(found)} people fit {text!r}{some}")
    return found[0]


def tells_death(fact):
    """Only "Y", a date, a place, a cause, an age or a source says that somebody died. "1 DEAT N", an empty "1 DEAT", a note or a date still to come does not. In doubt the person counts as living."""
    if fact["kind"] not in ("DEAT", "BURI", "CREM"):
        return False
    node, said = node_of(fact), fact["value"].strip().casefold()
    when = fact["date"] or node.get("DATE")
    grave = fact["kind"] != "DEAT" and re.search(r"[^\W\d_]{3}", said) and not NOT_A_DEATH.search(said)  # an address or a description of the grave
    if said not in ("", "y", "yes", "true") and not grave or when and not_yet(when):
        return False
    return bool(said or fact["place"] or known_death(when) or dates.of(when) or any(node.get(tag) for tag in ("PLAC", "CAUS", "AGE", "SOUR")))


def dead(facts):
    return any(map(tells_death, facts))


def case_tables(tree, title):
    """Rows for the registers, so that the book and "impact" work on an imported tree. Everything rests on one source: the file."""
    by, people, claims = defaultdict(list), [], []
    for fact in tree.living_facts():
        by[fact["owner"]].append(fact)
    status = {"imported": "unresolved"}
    for row in tree.people:
        facts = by[row["xref"]]
        names = [fact["value"] for fact in facts if fact["kind"] == "NAME"]
        first = {kind: next((fact for fact in facts if fact["kind"] == kind), None) for kind in ("BIRT", "DEAT")}
        people.append({"person_id": row["person_id"], "preferred_label": row["name"] or "unknown", "living_status": "deceased" if dead(facts) else "unknown",
                       "names_as_written": ";".join(dict.fromkeys(f"{name.split('/')[1]}, {name.split('/')[0].strip()}" for name in names if name.count("/") == 2 and name.split("/")[1].strip() and name.split("/")[0].strip())),
                       "birth_estimate": first["BIRT"]["date"] if first["BIRT"] else "", "death_estimate": first["DEAT"]["date"] if first["DEAT"] else ""})
        for fact in facts:
            if fact["kind"] in WORDS and fact["kind"] not in ("NAME", "SEX", "OBJE", "SOUR", "FAMC", "FAMS") and (fact["date"] or fact["place"] or fact["value"] not in ("", "Y")):
                words = ", ".join(part for part in (" ".join(fact["value"].split()) if fact["value"] != "Y" else "", fact["date"], fact["place"]) if part)
                claims.append({"claim_id": f"C-{len(claims) + 1}", "claim_text": f"{WORDS[fact['kind']].capitalize()}: {words}", "subject_person_ids": row["person_id"],
                               "claim_type": {"BIRT": "birth", "DEAT": "death"}.get(fact["kind"], "fact"), "artifact_ids": "S-1", "status": status.get(fact["status"], fact["status"]),
                               "rationale": fact["why"]})
    links = [{"relationship_id": f"R-{n}", "person_a_id": row["parent_or_partner"], "relationship_type": row["type"], "person_b_id": row["person"],
              "biological_legal_household": row["role"], "supporting_artifact_ids": "S-1", "status": status.get(row["status"], row["status"]), "rationale": row["why"]}
             for n, row in enumerate(tree.links, 1)]
    source = {"artifact_id": "S-1", "source_title": title, "source_type": "online tree", "person_ids": ";".join(row["person_id"] for row in people), "independence_group": "S-1",
              "summary": "A family tree file. It says what somebody believed, and proves nothing by itself."}
    return {"person-register.csv": people, "relationship-register.csv": links, "claims-register.csv": claims, "artifact-register.csv": [source]}


def checked(status, source):
    if status and status not in STATUSES:
        raise ValueError(f"the status must be one of: {', '.join(sorted(STATUSES))}")
    if status in SUPPORTED and not source:
        raise ValueError("a proven status needs --source with the number of the source in your record")


def line_of(tree, person, side=""):
    """Every ancestor of a person, nearest first, one line each: how far up, whose parent, and what the link rests on."""
    people = {row["person_id"]: row for row in tree.people}
    parents, sexes, dates = defaultdict(list), {}, defaultdict(dict)
    for row in tree.links:
        if row["type"] == "parent-of":
            parents[row["person"]].append(row)
    for fact in tree.living_facts():
        sexes.setdefault(fact["owner"], fact["value"][:1]) if fact["kind"] == "SEX" else None
        if fact["kind"] in ("BIRT", "DEAT"):
            dates[fact["owner"]].setdefault(fact["kind"], ", ".join(part for part in (fact["date"], fact["place"]) if part))
    want = {"father": "M", "mother": "F"}.get(side)
    out, seen, level = [], {person["person_id"]}, [person["person_id"]]
    for up in range(1, len(people) + 1):
        above = []
        for child in level:
            for row in parents[child]:
                one = row["parent_or_partner"]
                xref = people[one]["xref"]
                if row["status"] == "contradicted" or up == 1 and want and sexes.get(xref) != want:
                    continue
                again = one in seen
                born, died = (dates[xref].get(kind, "") for kind in ("BIRT", "DEAT"))
                proof = "; ".join(part for part in (row["role"], row["status"], row["source_ids"]) if part)
                out.append(f"{up:>3}  {one} {people[one]['name'] or 'unknown'}, parent of {child}  [{proof}]" + ("  see above" if again else f"  born {born or '?'}; died {died or '?'}"))
                if not again:
                    seen.add(one)
                    above.append(one)
        level = above
        if not level:
            break
    return out


def as_record(tree, person):
    """The lines of a person and of their parents and partners for family.md. All of it is a lead, so every link is only possible."""
    people, wanted = {row["person_id"]: row for row in tree.people}, [person["person_id"]]
    near = [row for row in tree.links if row["status"] != "contradicted" and (row["person"] == wanted[0] or row["type"] == "spouse-of" and row["parent_or_partner"] == wanted[0])]
    wanted += dict.fromkeys(row["parent_or_partner"] if row["person"] == wanted[0] else row["person"] for row in near)
    out = []
    for number in dict.fromkeys(wanted):
        facts = [fact for fact in tree.living_facts() if fact["owner"] == people[number]["xref"]]
        out += ["", f"### {number} {people[number]['name'] or 'unknown'}", "- living: " + ("no" if dead(facts) else "unknown")]
        for kind, word in (("BIRT", "born"), ("DEAT", "died")):
            one = next((fact for fact in facts if fact["kind"] == kind), {"date": "", "place": ""})
            if one["date"] or one["place"]:
                out.append(f"- {word}: {', '.join(part for part in (one['date'].capitalize() if one['date'][:1].isalpha() else one['date'].title(), one['place']) if part)}")
        if number == wanted[0]:
            for row in near:
                other, word = (row["parent_or_partner"], "parent" if row["type"] == "parent-of" else "spouse") if row["person"] == number else (row["person"], "spouse")
                out.append(f"- {word}: {other}{' ' + row['role'] if row['role'] in NON_BIOLOGICAL else ''} possibly")
    return "\n".join(out[1:])


def write_new(path, data):
    path = Path(path)
    if path.exists():
        raise ValueError(f"{path} exists already; nothing was changed")
    with open(path, "xb") as handle:
        handle.write(data)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots tree", description="A family tree in open tables, with GEDCOM in and out. You do not need one to begin: "
                                     "for a first question family.md is enough.")
    parser.add_argument("--tree", default="tree", help="folder of the tree; default: tree")
    todo = parser.add_subparsers(dest="do", required=True, metavar="WHAT")
    one = todo.add_parser("import", help="take a GEDCOM file in; the file itself is kept untouched")
    one.add_argument("file")
    one = todo.add_parser("export", help="write the tree as a new GEDCOM file")
    one.add_argument("file")
    one.add_argument("--as", dest="form", choices=list(exchange.EXPORTS), default="research", help="research (default): as it stands now, without what you rejected, and with your decisions for another broots; "
                     "source: what the outside file said; verified: only what has a proven status")
    one.add_argument("--plain", action="store_true", help="for another program or a site: without the record that carries your decisions and reasons")
    one = todo.add_parser("compare", help="what a newer GEDCOM of the same tree says differently")
    one.add_argument("file")
    one.add_argument("--json", action="store_true")
    one = todo.add_parser("take", help="take chosen differences of a newer GEDCOM over")
    one.add_argument("file")
    which = one.add_mutually_exclusive_group(required=True)
    which.add_argument("--change", help="numbers from compare, for example 3,7,12-20")
    which.add_argument("--all", action="store_true", help="everything except what we have changed ourselves")
    one.add_argument("--why", default="")
    one = todo.add_parser("show", help="one person with every statement, its number and its proof")
    one.add_argument("person", help="P-12, a number of the file, or a part of the name")
    one.add_argument("--record", action="store_true", help="print the lines for family.md, with parents and partners")
    one = todo.add_parser("line", help="all ancestors of one person, nearest first, with what each link rests on")
    one.add_argument("person")
    one.add_argument("--side", choices=["father", "mother"], default="")
    one = todo.add_parser("survey", help="what the tree knows about its own evidence, and where to go first")
    one.add_argument("person", nargs="?", help="whose ancestors matter; default: the first person of the file")
    one.add_argument("--json", action="store_true")
    one.add_argument("--references", action="store_true", help="every archive reference found in the file, with the person and the statement")
    one = todo.add_parser("set", help="correct a statement or a link, or name its source")
    one.add_argument("what", help="T-12 for a statement; \"P-2 P-1\" for the link from parent to child or between partners")
    for name in ("value", "date", "place", "status", "source"):
        one.add_argument(f"--{name}")
    one.add_argument("--remove", action="store_true", help="take the statement out of the tree; it stays in the table and is not brought back by a newer file")
    one.add_argument("--why", required=True)
    for name, text in (("add", "a person who is not in the tree yet"), ("say", "a new statement about a person"), ("link", "join two people: P-2 parent-of P-1, or P-2 spouse-of P-3")):
        one = todo.add_parser(name, help=text)
        if name == "add":
            one.add_argument("name", help="as in GEDCOM, the surname between strokes: \"Ada /Oak/\"")
            one.add_argument("--sex", default="", choices=["M", "F", "X", "U"])
        elif name == "say":
            one.add_argument("person")
            one.add_argument("kind", help="a GEDCOM tag: BIRT, DEAT, RESI, OCCU, NOTE and so on")
            one.add_argument("--value", default="")
            one.add_argument("--date", default="", help="as in GEDCOM: 12 MAY 1901, ABT 1900")
            one.add_argument("--place", default="")
        else:
            one.add_argument("one")
            one.add_argument("how", choices=["parent-of", "spouse-of"])
            one.add_argument("other")
        one.add_argument("--status", default="")
        one.add_argument("--source", default="")
        one.add_argument("--why", required=True)
    todo.add_parser("check", help="people, links and pointers that do not fit together")
    todo.add_parser("log", help="every change with its number")
    one = todo.add_parser("undo", help="take the last change back, or the one with this number")
    one.add_argument("change", nargs="?", type=int)
    one = todo.add_parser("case", help="tables for \"book\" and \"impact\", made from the tree into a new folder")
    one.add_argument("folder")
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (OSError, ValueError, RecursionError) as error:
        print(f"broots tree: {error or type(error).__name__}", file=sys.stderr)
        return 2


def run(args):
    folder = Path(args.tree)
    if args.do == "import":
        if (folder / "people.csv").exists():
            raise ValueError(f"{folder} holds a tree already. For a newer file of the same tree use compare and take; for another tree add --tree OTHER")
        data = textio.bounded(args.file, LARGEST)
        records, healed = gedcom.read(data)
        records, theirs, wrong = exchange.unmark(Tree, COLUMNS, records)
        tree = Tree(folder)
        before = tree.snapshot()
        order = lambda nodes: sorted((node.xref, node.tag, node.value, pack(node.kids)) for node in nodes)
        whole = theirs and not wrong
        if whole:  # written by broots and untouched since: the same tables, with every decision
            tree.people, tree.facts, tree.links, tree.records = theirs.people, theirs.facts, theirs.links, theirs.records
        else:
            tree.add(records, f"{datetime.date.today()}-{hashlib.sha256(data).hexdigest()[:8]}.ged")
            tree.link()
        if wrong:
            print(f"note: {wrong}", file=sys.stderr)
        if theirs and wrong:  # the family of the file leads; decisions go with the statements that are still the same
            exchange.adopt_numbers(tree, theirs)
            for mine, other in exchange.pairs(tree, theirs):
                mine.update({key: other[key] for key in ("status", "source_ids", "why")})
            there = exchange.link_keys(tree)
            names = {row["xref"]: row["name"] for row in theirs.people}
            kept = {id(other) for _, other in exchange.pairs(tree, theirs)}
            lost = [f"{names.get(fact['owner'], fact['owner'])} {WORDS.get(fact['kind'], fact['kind'])}: {brief(said(fact))}: {fact['status']}. {fact['why']}" for fact in theirs.facts
                    if id(fact) not in kept and fact["kind"] not in POINTERS and fact["status"] not in exchange.UNDECIDED]
            lost += [f"{names.get(a, a)} {kind} {names.get(b, b)}{' (' + role + ')' if role else ''}: {row['status']}. {row['why']}" for (family, kind, a, b, role), row in exchange.link_keys(theirs).items()
                    if (family, kind, a, b, role) not in there and row["status"] not in exchange.UNDECIDED]
            print("\n".join(["Decided before, and not in the family of this file:"] * bool(lost) + [f"  {line}" for line in lost]))
        if order(records) != order(exchange.visible(tree) if whole else tree.records_out()):
            raise ValueError("the tables do not give back what the file says; nothing was taken in. Please report this as a mistake of broots, without the file")
        tree.keep(data)
        tree.save(f"import {Path(args.file).name}", before)
        for note in into_git(folder, args.file):
            print(f"note: {note}", file=sys.stderr)
        count = Counter(row["type"] for row in tree.links)
        decided = sum(row["status"] not in exchange.UNDECIDED for row in tree.links + tree.facts)
        print(f"{len(tree.people)} people, {count['parent-of']} links from parent to child, {count['spouse-of']} couples, {len(tree.facts)} statements. "
              + (f"{decided} of them came with a decision from another broots; the others are" if decided else "All are") + " \"imported\": leads until a source proves them. Next: tree survey")
        print("\n".join([f"healed: {what}: {times}" for what, times in healed.items()] + [f"does not fit: {line}" for line in tree.problems()[:20]]
                        or ["The file had no mistakes that had to be healed."]))
        pictures = sum(fact["kind"] == "OBJE" for fact in tree.facts)
        if pictures:
            print(f"{pictures} pictures are named in the file. A GEDCOM holds their addresses, not the pictures: download them while the site still has them.")
        return 0
    tree = Tree.load(folder)
    before, old = tree.snapshot(), set(tree.problems())
    ids = {row["xref"]: row for row in tree.people}
    label = lambda xref: f"{ids[xref]['person_id']} {ids[xref]['name']}" if xref in ids else xref
    if args.do == "survey":
        from . import leads  # it reads trees itself
        survey = leads.Survey(tree, find_person(tree, args.person)["person_id"] if args.person else None)
        if args.references:
            print("\n".join(f"{survey.case.name(lead.person)}, {lead.event or 'note'} [{lead.fact}]: {lead.text}{'  (doubtful)' if lead.doubt else ''}" for lead in survey.leads if lead.kind == "reference") or "No references found.")
        else:
            print(json.dumps(survey.data(), ensure_ascii=False, indent=1) if args.json else survey.report())
        return 0
    if args.do == "export":
        by = defaultdict(list)
        for fact in tree.living_facts():
            by[fact["owner"]].append(fact)
        records = exchange.research(tree, args.plain) if args.form == "research" else exchange.EXPORTS[args.form](tree)
        there = [node.xref for node in records if node.tag == "INDI"]
        write_new(args.file, gedcom.write(records))
        print(f"{args.file}, {args.form}: {len(there)} people. {sum(not dead(by[xref]) for xref in there)} of them have no record of a death and may be alive: do not publish the file or give it to strangers.")
        rejected = sum(row["status"] == "contradicted" for row in tree.links)
        if args.form == "source" and (rejected or any(row["status"] not in exchange.UNDECIDED for row in tree.facts)):
            print(f"This is only what the outside file said: your corrections are not in it, and {rejected} links that you rejected are there again.")
        if args.form == "research":
            print(f"{rejected} links that you rejected are left out of the families." * bool(rejected) + (f" The record {exchange.MARK} at the end carries every decision and reason to another broots, also what was rejected or taken out. For a site or anybody else: --plain."
                  if any(node.tag == exchange.MARK for node in records) else " Your decisions and reasons are not in the file." * bool(rejected or args.plain)))
        if args.form == "verified":
            print(f"{len(tree.people) - len(there)} people are left out, because nothing about them has a proven status.")
    elif args.do in ("compare", "take"):
        data = textio.bounded(args.file, LARGEST)
        records, theirs, wrong = exchange.unmark(Tree, COLUMNS, gedcom.read(data)[0])
        if theirs and wrong:
            raise ValueError(f"{wrong}. Import it into a folder of its own (--tree OTHER) and look at both")
        if wrong:
            print(f"note: {wrong}", file=sys.stderr)
        if theirs:  # their whole tree, also the links they rejected: a rejection is a decision, not a change of the family
            exchange.renumber(tree, theirs)
            theirs.link()
            records = theirs.records_out()
        found = compare(tree, records, {id(mine) for mine, other in exchange.pairs(tree, theirs) if other["status"] == "removed"} if theirs else ())
        kinds = {id(fact): fact["kind"] for fact in tree.facts}
        out = {row["person_id"]: row["xref"] for row in tree.people}
        for one in exchange.decisions(tree, theirs) if theirs else ():
            row = one["row"]
            found.append(dict(one, number=len(found) + 1, about=row.get("owner") or out[row["parent_or_partner"]], kind=kinds.get(id(row)) or f"{row['type']} {row['person']}", change="decision", fact=None))
        for fact in exchange.taken_out(tree, theirs) if theirs else ():
            found.append(dict(row=fact, number=len(found) + 1, about=fact["owner"], kind=fact["kind"], change="decision", ours=None, theirs=exchange.decision(fact), conflict=False, fact=None))
        if args.do == "compare":
            if args.json:
                print(json.dumps([{key: value for key, value in one.items() if key not in ("fact", "row")} for one in found], ensure_ascii=False, indent=1))
                return 0
            text = lambda what: brief(what) if isinstance(what, list) and len(what) == 4 else what
            moved = [one["number"] for one in found if one.get("address_only") and not one["conflict"]]
            for one in found:
                if one["number"] in moved:
                    continue
                print(f"{one['number']:>5}  {label(one['about'])}  {WORDS.get(one['kind'], one['kind'])}: " + {"new": f"new: {text(one['theirs'])}", "gone": f"not in the file any more: {text(one['ours'])}",
                      "changed": f"{text(one['ours'])}  ->  {text(one['theirs'])}", "decision": f"{'; '.join(filter(None, map(str, one['ours'] or [])))}  ->  {'; '.join(filter(None, map(str, one['theirs'] or [])))}"}[one["change"]] + ("  [we changed it too: both stay to be looked at]" if one["conflict"] else ""))
            if moved:
                print(f"Pictures where only the web address is another one: {len(moved)}. Numbers {ranges(moved)}")
            print(f"{len(found)} differences, {sum(one['conflict'] for one in found)} where we have changed the same. Nothing was changed.")
            return 0
        chosen = found
        if args.change:
            wanted = set()
            for part in args.change.split(","):
                start, _, end = part.strip().partition("-")
                wanted |= set(range(int(start), int(end or start) + 1))
            chosen = [one for one in found if one["number"] in wanted]
            if wanted - {one["number"] for one in found}:
                raise ValueError("there is no difference with the number " + ", ".join(map(str, sorted(wanted - {one["number"] for one in found})[:5])))
        old_rows = {id(row) for row in tree.facts + tree.links}
        old_links = set(exchange.link_keys(tree))
        left = take(tree, records, [one for one in chosen if one["change"] != "decision"], tree.keep(data))
        if theirs:
            left += take_decisions(tree, theirs, [one for one in chosen if one["change"] == "decision"], old_rows, old_links)
        new = [line for line in tree.problems() if line not in old]
        if new:
            raise ValueError("nothing was taken: the tree would no longer fit together. Take the other side of these too:\n  " + "\n  ".join(new[:20]))
        number = tree.save(args.why or f"take from {Path(args.file).name}", before)
        print(f"change {number}: {len(chosen) - len(left)} differences taken, {len(left)} left because we have changed the same statement.")
    elif args.do == "show":
        person = find_person(tree, args.person)
        if args.record:
            print(as_record(tree, person))
            return 0
        print(f"{person['person_id']} {person['name']}   {person['xref']}")
        for fact in tree.facts:
            if fact["owner"] == person["xref"] and fact["kind"] not in NOISE and not fact["kind"].startswith("_UID"):
                print(f"  {fact['fact_id']}  {WORDS.get(fact['kind'], fact['kind'])}: {brief(said(fact))}  [{'; '.join(part for part in (fact['status'], fact['source_ids'], fact['why']) if part)}]")
        names = {row["person_id"]: row["name"] for row in tree.people}
        for row in tree.links:
            if person["person_id"] in (row["parent_or_partner"], row["person"]):
                a, b = row["parent_or_partner"], row["person"]
                print(f"  {a} {names[a]} {row['type']} {b} {names[b]}  [{'; '.join(part for part in (row['role'], row['status'], row['source_ids'], row['why']) if part)}]")
    elif args.do == "line":
        found = line_of(tree, find_person(tree, args.person), args.side)
        print("\n".join(found or ["No parents are recorded."]))
        proven = sum(any(f"[{word}" in one or f"; {word}" in one for word in SUPPORTED) for one in found)
        print(f"{len(found)} links to ancestors, {proven} of them with a proven status." if found else "")
    elif args.do == "set":
        pair = args.what.split()
        rows = [row for row in tree.facts if row["fact_id"] == args.what] or [row for row in tree.links if len(pair) == 2 and [row["parent_or_partner"], row["person"]] == pair]
        if not rows:
            raise ValueError(f"there is no statement or link {args.what}. Numbers: tree show PERSON")
        checked(args.status, args.source or rows[0]["source_ids"])
        for row in rows:
            if "fact_id" not in row and (args.remove or args.value is not None or args.date is not None or args.place is not None):
                raise ValueError("a link has a status, a source and a reason. To change who is related, correct the outside tree or its GEDCOM and take it over")
            if row.get("kind") in POINTERS:
                raise ValueError("this statement holds a family together. Say what you think of the link itself: tree set \"PARENT CHILD\" --status ...")
            row.update({key: getattr(args, key) for key in ("value", "date", "place", "status") if getattr(args, key) is not None})
            row["why"] = args.why
            if args.source:
                row["source_ids"] = args.source
            if args.remove:
                row["status"] = "removed"
        for row in tree.people:
            if any(fact["owner"] == row["xref"] and fact["kind"] == "NAME" for fact in rows if "fact_id" in fact):
                row["name"] = next((shown(fact["value"]) for fact in tree.living_facts() if fact["owner"] == row["xref"] and fact["kind"] == "NAME"), "")
        tree.link()
        print(f"change {tree.save(args.why, before)}")
    elif args.do in ("add", "say", "link"):
        checked(args.status, args.source)
        proof = {"status": args.status, "source": args.source, "why": args.why}
        if args.do == "add":
            person = tree.new_person(args.name, args.sex, **proof)
            said_now = f"{person['person_id']} {person['name']}"
        elif args.do == "say":
            if not args.kind.isupper() or args.kind in POINTERS or not (args.value or args.date or args.place):
                raise ValueError("say what: a tag such as BIRT and --value, --date or --place. People are joined with link")
            fact = tree.new_fact(find_person(tree, args.person)["xref"], args.kind, args.value, args.date, args.place, **proof)
            said_now = f"{fact['fact_id']} {brief(said(fact))}"
        else:
            touched = tree.join(find_person(tree, args.one), args.how, find_person(tree, args.other), **proof)
            said_now = "joined" + (f". Children of the same family now have this parent too: {', '.join(touched)}. If that is wrong: tree undo" if touched else "")
        if set(tree.problems()) - old:
            raise ValueError("nothing was changed, it would not fit together: " + "; ".join(sorted(set(tree.problems()) - old)[:5]))
        print(f"change {tree.save(args.why, before)}: {said_now}")
    elif args.do == "check":
        found = tree.problems()
        print("\n".join(found + [f"{len(tree.people)} people, {len(tree.links)} links, {len(found)} problems."]))
        return int(bool(found))
    elif args.do == "log":
        for line in open(folder / "journal.jsonl", encoding="utf-8"):
            entry = json.loads(line)
            print(f"{entry['change']:>4}  {entry['time']}  {len(entry['rows'])} rows  {entry['why']}")
    elif args.do == "undo":
        entry = undo(tree, args.change)
        print(f"change {tree.save('undo ' + str(entry['change']), before)}: change {entry['change']} is taken back")
    elif args.do == "case":
        registers, out = Path(__file__).resolve().parent / "registers", Path(args.folder)
        if out.exists() and any(out.iterdir()):
            raise ValueError(f"{out} is not empty; nothing was changed")
        out.mkdir(parents=True, exist_ok=True)
        for name, rows in case_tables(tree, "Family tree file " + (tree.records[0]["origin"] if tree.records else "")).items():
            with open(out / name, "w", encoding="utf-8", newline="") as handle:
                table = csv.DictWriter(handle, (registers / name).read_text(encoding="utf-8").strip().split(","))
                table.writeheader()
                table.writerows(rows)
        print(f"{out}: made from the tree. Correct the tree, not these tables, and make them again.")
    return 0
