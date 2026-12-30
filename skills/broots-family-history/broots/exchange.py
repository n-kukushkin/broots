"""A tree on its way out and between two installations of broots. Three exports, because one file cannot serve three readers:

  source     what the outside files said, without anything of ours
  research   the tree as it stands now. What you rejected is not in the family any more, so no program brings it back; every status, source,
             reason and rejected row travels in one record "_BROOTS", from which another broots restores the very same tables
  verified   only statements and links that have a proven status, and the people they are about

GEDCOM has no word for "rejected". So a rejected parent is taken out of the family of that child alone: the other parent and the other children stay
together. A program that does not know "_BROOTS" may drop it: then the decisions are lost, but the rejected ancestor does not come back.
If you rejected a couple, their common child gets two families with one parent each, because everybody reads two parents in one family as partners.
In "verified" a couple that is only not proven stays in one family with the child of both, without the wedding and with a note: for GEDCOM a family
is the people around a child, not a marriage, and torn apart full brothers would look like half-brothers.
"""
import hashlib
import json
from collections import defaultdict

from . import __version__
from .evidence import SUPPORTED
from .gedcom import Node

MARK, FORM = "_BROOTS", "1"
FAMILY = {"HUSB", "WIFE", "CHIL", "FAMC", "FAMS"}
TABLES = ("people", "facts", "links", "records")
UNDECIDED = {"imported", "unassessed", ""}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def content(records):
    """What the records say, whatever their order. The head belongs to the program that wrote the file."""
    return digest(sorted([node.xref, node.pack()] for node in records if node.tag not in ("HEAD", "TRLR", MARK)))


def copy_of(tree, facts):
    new = type(tree)(tree.folder)
    new.people, new.facts, new.links, new.records = [dict(row) for row in tree.people], [dict(fact) for fact in facts], [dict(row) for row in tree.links], list(tree.records)
    return new


def without(tree, keep_link, keep_fact):
    """A copy whose families hold only the links that keep_link(row) keeps. A family with nothing to leave out stays as it is, line by line."""
    new, ids = copy_of(tree, [fact for fact in tree.living_facts() if fact["kind"] in FAMILY or keep_fact(fact)]), {row["xref"]: row["person_id"] for row in tree.people}
    links, by = defaultdict(list), defaultdict(list)
    for row in tree.links:
        links[row["family"]].append(row)
    for fact in new.facts:
        by[fact["owner"]].append(fact)
    gone = set()  # rows by identity: two of them may say the same

    def drop(owner, kinds, value=None):
        gone.update(id(fact) for fact in by[owner] if fact["kind"] in kinds and (value is None or fact["value"] == value))

    def say(owner, kind, value):
        by[owner].append(new.new_fact(owner, kind, value))

    for family, rows in links.items():
        if all(map(keep_link, rows)):
            continue
        parents = [(fact["kind"], fact["value"]) for fact in by[family] if fact["kind"] in ("HUSB", "WIFE") and fact["value"] in ids]
        kept = {(row["parent_or_partner"], row["person"]) for row in rows if row["type"] == "parent-of" and keep_link(row)}
        couple = len(parents) > 1 and all(keep_link(row) for row in rows if row["type"] == "spouse-of")
        apart = any(row["status"] == "contradicted" for row in rows if row["type"] == "spouse-of")
        groups, whole = defaultdict(list), tuple(xref for _, xref in parents)
        for child in dict.fromkeys(fact["value"] for fact in by[family] if fact["kind"] == "CHIL" and fact["value"] in ids):
            group = tuple(xref for xref in whole if (ids[xref], ids[child]) in kept)
            for part in [(xref,) for xref in group] if apart and len(group) > 1 else [group]:
                groups[part].append(child)
        stays = whole if couple or groups.get(whole) else next(filter(None, groups), ())
        if not couple:
            drop(family, {fact["kind"] for fact in by[family]} - FAMILY)  # a wedding of two who were no couple
        for _, parent in parents:
            if parent not in stays:
                drop(family, ("HUSB", "WIFE"), parent)
                drop(parent, ("FAMS",), family)
        here = {fact["owner"]: fact for child in {child for children in groups.values() for child in children} for fact in by[child] if fact["kind"] == "FAMC" and fact["value"] == family}
        left = {child for group, children in groups.items() if group != stays or not group for child in children} - set(groups.get(stays, ()) if stays else ())
        for group, children in groups.items():
            if group == stays and group:
                continue
            place = new.free_number() if group else ""
            for kind, parent in parents if group else ():
                if parent in group:
                    say(place, kind, parent)
                    say(parent, "FAMS", place)
            for child in children:
                if child in left:
                    drop(family, ("CHIL",), child)
                    drop(child, ("FAMC",), family)
                if place:
                    say(place, "CHIL", child)
                    say(child, "FAMC", place)
                    if child in here:  # adopted here is adopted there
                        by[child][-1]["details"] = here[child]["details"]
        if not stays:
            drop(family, {fact["kind"] for fact in by[family]})
    new.facts = [fact for fact in new.facts if id(fact) not in gone]
    new.link()
    return new


def source(tree):
    """The statements as they came in, also those that we changed or took out since."""
    facts = []
    for fact in tree.facts:
        if fact["as_imported"]:
            value, date, place, details = json.loads(fact["as_imported"])
            facts.append(dict(fact, value=value, date=date, place=place, details=details, status="imported"))
    new, owners = copy_of(tree, facts), {fact["owner"] for fact in facts}
    new.people = [row for row in new.people if row["xref"] in owners or row["person_id"] and not any(fact["owner"] == row["xref"] for fact in tree.facts)]
    return new.records_out()


def visible(tree):
    return without(tree, lambda row: row["status"] != "contradicted", lambda fact: fact["status"] != "contradicted").records_out()


def says_all(tree, records):
    """Whether any program would get the same people, numbers, statements and links out of these records alone."""
    again = type(tree)(tree.folder)
    again.add([node for node in records], "")
    again.link()
    rows = lambda one: [[list(row.values()) for row in one.people], [[*said(fact), fact["fact_id"], fact["status"], fact["source_ids"], fact["why"], fact["as_imported"]] for fact in one.facts],
                        [list(row.values()) for row in one.links]]
    return rows(again) == rows(tree)


def research(tree, plain=False):
    records = visible(tree)
    if plain or says_all(tree, records):
        return records
    rows = [[table, *row.values()] for table in TABLES for row in getattr(tree, table)]
    mark = Node(MARK, "", [Node("_FORM", FORM), Node("_VERS", __version__), Node("_FAMILY", content(records)), Node("_SEAL", digest(rows)),
                           Node("NOTE", "Decisions for another broots: statuses, sources, reasons, and also what was rejected or taken out. Delete this record before you give the file to anybody else."),
                           *(Node("_ROW", json.dumps(row, ensure_ascii=False, separators=(",", ":"))) for row in rows)])
    at = next((n for n, node in enumerate(records) if node.tag == "TRLR"), len(records))
    return [*records[:at], mark, *records[at:]]


def verified(tree):
    """Names and sex of the people in it are shown so that they can be told apart; a name without a proven status is not proven by that."""
    proven = lambda row: row["status"] in SUPPORTED
    new = without(tree, proven, lambda fact: proven(fact) or fact["kind"] in ("NAME", "SEX") and fact["status"] != "contradicted")
    ids = {row["xref"] for row in tree.people}
    named = {fact["owner"] for fact in new.facts if fact["kind"] == "NAME" and proven(fact)}
    # of several names only the proven ones, and if none is proven the first
    first, facts = set(), []
    for fact in new.facts:
        if fact["kind"] == "NAME" and not proven(fact):
            if fact["owner"] in named or fact["owner"] in first:
                continue
            first.add(fact["owner"])
        facts.append(dict(fact))
    linked = {row["family"] for row in new.links}
    facts = [fact for fact in facts if fact["owner"] in ids or fact["owner"] in linked or proven(fact)]
    facts = [fact for fact in facts if fact["kind"] not in ("FAMC", "FAMS") or fact["value"] in linked]
    wanted = {fact["owner"] for fact in facts if proven(fact) or fact["kind"] in FAMILY} | {fact["value"] for fact in facts if fact["kind"] in FAMILY}
    new.facts, new.people = [fact for fact in facts if fact["owner"] in wanted], [row for row in new.people if row["xref"] in wanted]
    couples = {tuple(sorted((row["parent_or_partner"], row["person"]))) for row in new.links if row["type"] == "spouse-of" and proven(row)}
    unsure = {row["family"] for row in new.links if row["type"] == "spouse-of" and tuple(sorted((row["parent_or_partner"], row["person"]))) not in couples}
    out, below = new.records_out(), {}
    for fact in new.facts:
        if proven(fact):
            below.setdefault((fact["owner"], fact["kind"], fact["value"], fact["date"], fact["place"]), fact)
    for record in out:
        if record.xref in unsure:
            record.kids = [*record.kids, Node("NOTE", "Both are proven parents of a child here. That they were a couple is not proven.")]
        for kid in record.kids:
            fact = below.get((record.xref, kid.tag, kid.value, kid.get("DATE"), kid.get("PLAC")))
            if fact:
                kid.kids = [*kid.kids, Node("NOTE", f"{fact['status']}, source {fact['source_ids']} of the family record")]
    # sources and places that something in the file points to, and what those point to
    rest, needed, queue = {node.xref: node for node in out if node.xref}, set(), [node for node in out if node.tag in ("HEAD", "INDI", "FAM")]
    while queue:
        node = queue.pop()
        queue += node.kids
        if node.value in rest and node.value not in needed:
            needed.add(node.value)
            queue.append(rest[node.value])
    return [node for node in out if node.tag in ("HEAD", "TRLR", "INDI", "FAM") or node.xref in needed]


EXPORTS = {"source": source, "research": research, "verified": verified}


def unmark(tree_type, columns, records):
    """(records of any program, the tree that another broots wrote or None, what is wrong with it)."""
    plain, marks = [node for node in records if node.tag != MARK], [node for node in records if node.tag == MARK]
    if not marks:
        return plain, None, ""
    if len(marks) > 1 or marks[0].get("_FORM") != FORM:
        return plain, None, "the decisions in it are of a form that this version does not know: update broots"
    try:
        rows = [json.loads(node.value) for node in marks[0].kids if node.tag == "_ROW"]
        tree = tree_type("")
        for table, *values in rows:
            if table not in TABLES or len(values) != len(columns[table]) or not all(isinstance(value, str) for value in values):
                raise ValueError
            getattr(tree, table).append(dict(zip(columns[table], values)))
    except (ValueError, TypeError, KeyError):
        rows = None
    if rows is None or digest(rows) != marks[0].get("_SEAL"):
        return plain, None, "the decisions in it were damaged on the way and are not used"
    if content(plain) != marks[0].get("_FAMILY"):
        return plain, tree, "another program changed the family after broots wrote the file"
    return plain, tree, ""


def link_keys(tree):
    """Links by the numbers of the file, which are the same in both installations. Our own P-numbers may differ.
    The role belongs to the key: what proves an adoption proves no birth."""
    out = {row["person_id"]: row["xref"] for row in tree.people}
    return {(row["family"], row["type"], out.get(row["parent_or_partner"]), out.get(row["person"]), row["role"]): row for row in tree.links}


def adopt_numbers(tree, theirs):
    """The P-numbers of the other installation, because its family.md names people by them. People who are new in the file get the next free ones."""
    known = {row["xref"]: row["person_id"] for row in theirs.people}
    free = 1 + max([int(number.split("-")[1]) for number in known.values()], default=0)
    for row in tree.people:
        if row["xref"] in known:
            row["person_id"] = known[row["xref"]]
        else:
            row["person_id"], free = f"P-{free}", free + 1
    tree.link()


def said(fact):
    return fact["owner"], fact["kind"], fact["value"], fact["date"], fact["place"], fact["details"]


def decision(row):
    return [row["status"], row["source_ids"], row["why"]]


def pairs(ours, theirs):
    """(our row, their row) of every statement and link that both have."""
    waiting = defaultdict(list)
    for fact in theirs.facts:
        waiting[said(fact)].append(fact)
    late = []
    for fact in ours.facts:
        if waiting.get(said(fact)):
            yield fact, waiting[said(fact)].pop(0)
        elif fact["as_imported"]:
            late.append(fact)
    out = defaultdict(list)  # corrected there before it was taken out: known by what the file said
    for rest in waiting.values():
        for fact in rest:
            if fact["status"] == "removed" and fact["as_imported"]:
                out[fact["owner"], fact["kind"], fact["as_imported"]].append(fact)
    for fact in late:
        if out.get((fact["owner"], fact["kind"], fact["as_imported"])):
            yield fact, out[fact["owner"], fact["kind"], fact["as_imported"]].pop(0)
    mine, other = link_keys(ours), link_keys(theirs)
    for key in mine:
        if key in other:
            yield mine[key], other[key]


def decisions(ours, theirs):
    """Where the other installation decided something that we did not: [{our row, their decision, conflict}]."""
    return [{"row": mine, "ours": decision(mine), "theirs": decision(other), "conflict": mine["status"] not in UNDECIDED}
            for mine, other in pairs(ours, theirs) if other["status"] not in UNDECIDED and decision(mine) != decision(other)]


def taken_out(ours, theirs):
    """What the other installation took out of somebody whom we have, and we never had: without it the next file would bring it in as something new."""
    owners, met = {fact["owner"] for fact in ours.facts}, {id(other) for _, other in pairs(ours, theirs)}
    return [fact for fact in theirs.facts if fact["status"] == "removed" and fact["as_imported"] and fact["owner"] in owners and id(fact) not in met]


def own_numbers(tree):
    """People and families that somebody made here, not in a file: {number: something that stays the same}."""
    uids = {row["xref"]: row["uid"] or row["name"] for row in tree.people}
    members = defaultdict(set)
    for fact in tree.facts:
        if fact["kind"] in ("HUSB", "WIFE", "CHIL"):
            members[fact["owner"]].add(uids.get(fact["value"], fact["value"]))
    return {**{xref: uid for xref, uid in uids.items() if xref.startswith("@B")}, **{xref: frozenset(names) for xref, names in members.items() if xref.startswith("@B")}}


def renumber(ours, theirs):
    """Two installations may both have made a person @B1@. Then theirs gets the number under which we took them over before, or a free one."""
    mine, other, names = own_numbers(ours), own_numbers(theirs), {}
    used = {row["xref"] for tree in (ours, theirs) for row in tree.people + tree.records} | {fact["owner"] for tree in (ours, theirs) for fact in tree.facts}
    same = lambda have, who: have == who or isinstance(have, frozenset) and isinstance(who, frozenset) and len(have & who) > 1
    for number, who in other.items():
        ours_too = number if same(mine.get(number), who) else next((known for known, have in mine.items() if same(have, who)), None)
        if ours_too == number or not ours_too and number not in mine:
            continue
        names[number] = ours_too or next(free for free in (f"@B{n}@" for n in range(1, len(used) + 2)) if free not in used)
        used.add(names[number])
    if names:
        for row in theirs.people:
            row["xref"] = names.get(row["xref"], row["xref"])
        for fact in theirs.facts:
            fact["owner"], fact["value"] = names.get(fact["owner"], fact["owner"]), names.get(fact["value"], fact["value"])
            if fact["as_imported"]:
                fact["as_imported"] = json.dumps([names.get(value, value) for value in json.loads(fact["as_imported"])], ensure_ascii=False)
        for row in theirs.links:
            row["family"] = names.get(row["family"], row["family"])
    return names
