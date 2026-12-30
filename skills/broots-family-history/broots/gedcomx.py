"""Read one saved GEDCOM X JSON record into proposals for a case. Nothing is fetched, written or called proven.

A record says what its compiler or indexer states, not what happened. Every row proposed here is "unresolved", new people carry temporary
numbers, and a person of the case with the same name is only named as somebody to compare. Dates are read by dates.py, the standing of a
row by evidence.py. The format: https://github.com/FamilySearch/gedcomx/tree/master/specifications
"""
import argparse
import hashlib
import json
import re
import sys
import urllib.parse
from pathlib import Path

from . import dates
from .evidence import standing
from .names import name_pairs
from .research import KIND, open_case

GX = "http://gedcomx.org/"
LIMIT = 10_000_000  # bytes. One record is a few kilobytes
SOURCE = "new-S"
STATUS = "unresolved"
ROLES = {"BiologicalParent": "biological", "AdoptiveParent": "adoptive", "FosterParent": "foster", "StepParent": "step",
         "SociologicalParent": "social", "GuardianParent": "guardianship"}
ARK = re.compile(r"ark:/\d+/([123]:[123]):[A-Z0-9-]+", re.I)
# Members this program reads or knows to be of no use to a case. Any other one is named in the notes, so that nothing disappears unseen.
KNOWN = {
    "record": "id lang description persons relationships events sourceDescriptions links fields attribution collections recordDescriptors places agents documents groups".split(),
    "person": "id names gender facts living private principal identifiers fields links sources display evidence attribution notes extracted media confidence lang analysis".split(),
    "relationship": "id type person1 person2 facts identifiers links sources fields attribution notes confidence evidence lang extracted media analysis".split(),
}


def objects(value, where, notes):
    """The objects of a list. Anything else is reported and left out."""
    if value is None:
        return []
    if not isinstance(value, list):
        notes.append(f"{where}: expected a list, left out")
        return []
    found = [one for one in value if isinstance(one, dict)]
    if len(found) < len(value):
        notes.append(f"{where}: {len(value) - len(found)} entries are not objects, left out")
    return found


def text(value):
    return " ".join(value.split()) if isinstance(value, str) else ""


def member(value, key):
    return text(value.get(key)) if isinstance(value, dict) else ""


def short(uri):
    """http://gedcomx.org/Birth is Birth; data:,Ferryman is Ferryman."""
    uri = text(uri)
    if uri.startswith("data:,"):
        return urllib.parse.unquote(uri[6:]).strip()
    return uri.rstrip("/").rsplit("/", 1)[-1]


def unknown(value, what, where, notes):
    extra = sorted(set(value) - set(KNOWN[what]))
    if extra:
        notes.append(f"{where}: not read: {', '.join(extra)}")


def address(value):
    """A web address without its query, or empty."""
    value = text(value)
    return value.split("?")[0].split("#")[0] if value.startswith(("https://", "http://")) else ""


def formal_words(value):
    """A formal GEDCOM X date in words that dates.py reads, or empty. It is always written in the Gregorian calendar."""
    def simple(part):
        found = re.fullmatch(r"\+(\d{4}(?:-\d\d){0,2})(?:T.*)?", part)
        return found[1] if found else ""

    value = text(value)
    about, value = value.startswith("A"), value.removeprefix("A")
    first, slash, last = value.partition("/")
    if not slash:
        words = simple(first)
    elif not first:
        words = simple(last) and f"before {simple(last)}"
    elif not last:
        words = simple(first) and f"after {simple(first)}"
    else:
        words = f"{simple(first)} to {simple(last)}" if simple(first) and simple(last) else ""
    return f"about {words}" if about and words else words


def date_of_fact(value, where, notes):
    """The date column of a proposed row. What was written leads; the formal value of the compiler never replaces it."""
    original, formal = member(value, "original"), member(value, "formal")
    words = formal_words(formal)
    if formal and not words:
        notes.append(f"{where}: the formal date {formal!r} is not read")
    if not original:
        if words:
            notes.append(f"{where}: no date as written; {words!r} is the compiler's formal value, its calendar not confirmed by a record")
        return words
    written = dates.of(original)
    if written.unread:
        notes.append(f"{where}: the date {original!r} is not read" + (f"; the compiler reads it as {words!r}, not used" if words else ""))
    elif written and words:
        stated = dates.of(f"{words} gregorian")
        if stated and dates.apart(written, stated):
            old = written.day and not dates.apart(written.loose(), stated)  # thirteen days matter for a day, not for a year
            notes.append(f"{where}: written {original!r}, the formal value says {words!r}" + (": may be the old calendar" if old else ": they disagree"))
    return original


def names_of(person, where, notes):
    """Every way the name is written, the preferred one first."""
    found = []
    for name in sorted(objects(person.get("names"), f"{where}.names", notes), key=lambda one: one.get("preferred") is not True):
        for form in objects(name.get("nameForms"), f"{where}.names.nameForms", notes):
            full = text(form.get("fullText")) or " ".join(filter(None, (member(part, "value") for part in objects(form.get("parts"), f"{where}.parts", notes))))
            if full:
                found.append(full)
    as_written = []
    for holder in [person] + objects(person.get("names"), f"{where}.names", []):
        for one in objects(holder.get("fields"), f"{where}.fields", notes):
            if short(one.get("type")) == "Name":
                as_written += [member(v, "text") for v in objects(one.get("values"), f"{where}.fields.values", notes) if short(v.get("type")) == "Original"]
    return list(dict.fromkeys(found + [name for name in as_written if name]))


def own_link(person):
    """The lasting link of one person, or empty."""
    identifiers = person.get("identifiers")
    links = identifiers.get(GX + "Persistent") if isinstance(identifiers, dict) else None
    return next(filter(None, map(address, links if isinstance(links, list) else [links])), "")


def arks_and_source(document, notes):
    """(address of the record, addresses of images, title, citation). ARK links are recognised wherever the site keeps them."""
    record, images, title, citation = "", [], "", ""
    for one in objects(document.get("sourceDescriptions"), "sourceDescriptions", notes):
        about, kind = address(one.get("about")), short(one.get("resourceType"))
        ark = ARK.search(about)
        if kind == "DigitalArtifact" or ark and ark[1] == "3:1":
            images.append(about)
        elif kind == "Record" or ark and ark[1] == "1:2":
            record = record or about
            title = title or next((member(v, "value") for v in objects(one.get("titles"), "titles", notes)), "")
            citation = citation or next((member(v, "value") for v in objects(one.get("citations"), "citations", notes)), "")
    links = document.get("links")
    own = address(member(links.get("self"), "href")) if isinstance(links, dict) else ""
    record = record or (own if ARK.search(own) else "")
    for one in objects(document.get("fields"), "fields", notes):
        if short(one.get("type")) != "ExtData":
            continue
        for value in objects(one.get("values"), "fields.values", notes):
            try:
                data = json.loads(value.get("text", ""))
            except (TypeError, ValueError, RecursionError):
                continue
            image = address(member(data, "IMAGE_ARK"))
            if image:
                images.append(image)
    return record, list(dict.fromkeys(images)), title, citation


def read(document):
    """Proposals out of one GEDCOM X JSON object."""
    if not isinstance(document, dict):
        raise ValueError("a GEDCOM X record is a JSON object")
    if "entries" in document:
        raise ValueError("this is a list of search results; save one record")
    notes, events, links = [], [], []
    unknown(document, "record", "the record", notes)
    observed = objects(document.get("persons"), "persons", notes)
    if not observed:
        raise ValueError("no persons in this file")
    record, images, title, citation = arks_and_source(document, notes)

    def event(kind, people, date, place, value="", note=""):
        name = KIND.get(kind.casefold(), kind.casefold() or "other")
        events.append({"event_id": f"new-E{len(events) + 1}", "person_id": ";".join(people), "event_type": name + (f": {value}" if value else ""),
                       "date": date, "place_name": place, "artifact_ids": SOURCE, "status": STATUS, **({"note": note} if note else {})})

    def facts_of(holder, people, where):
        for fact in objects(holder.get("facts"), f"{where}.facts", notes):
            kind = short(fact.get("type"))
            if kind in ROLES:
                continue
            date = date_of_fact(fact.get("date"), f"{where} {kind or 'fact'}", notes)
            place, value = member(fact.get("place"), "original"), text(fact.get("value"))
            if date or place or value:
                event(kind, people, date, place, value)
            else:
                notes.append(f"{where}: {kind or 'a fact'} without date, place or value")

    people, numbers = [], {}
    for index, person in enumerate(observed, 1):
        number, where = f"new-{index}", f"new-{index}"
        own = text(person.get("id"))
        if own in numbers:
            raise ValueError(f"two people carry the id {own!r}")
        if own:
            numbers[own] = number
        unknown(person, "person", where, notes)
        written = names_of(person, where, notes)
        if not written:
            notes.append(f"{where}: no name")
        living = person.get("living")
        sex = short(person["gender"].get("type")) if isinstance(person.get("gender"), dict) else ""
        occupations = [member(f, "value") for f in objects(person.get("facts"), f"{where}.facts", []) if short(f.get("type")) == "Occupation"]
        people.append({"person_id": number, "preferred_label": written[0] if written else "?", "names_as_written": "; ".join(written),
                       "sex": {"Male": "M", "Female": "F"}.get(sex, ""), "living_status": {True: "living", False: "deceased"}.get(living, "unknown") if isinstance(living, bool) else "unknown",
                       "occupation_or_status": "; ".join(filter(None, occupations)), "principal": person.get("principal") is True,
                       "link_in_record": own_link(person), "source_artifact_ids": SOURCE})
        facts_of(person, [number], where)

    def resolve(reference):
        resource = member(reference, "resource")
        if resource.startswith("#"):
            return numbers.get(resource[1:])
        found = [p["person_id"] for p in people if p["link_in_record"] and p["link_in_record"] == address(resource)]
        return found[0] if len(found) == 1 else None

    for index, row in enumerate(objects(document.get("relationships"), "relationships", notes), 1):
        where = f"relationship {index}"
        unknown(row, "relationship", where, notes)
        a, b = resolve(row.get("person1")), resolve(row.get("person2"))
        if not a or not b or a == b:
            notes.append(f"{where}: does not join two people of this record, left out")
            continue
        kind = short(row.get("type"))
        if kind not in ("ParentChild", "Couple"):
            notes.append(f"{where}: {a} and {b} are joined by {kind or 'no type'!r}; no link is proposed")
            continue
        told = {ROLES[short(f.get("type"))] for f in objects(row.get("facts"), f"{where}.facts", notes) if short(f.get("type")) in ROLES}
        if len(told) > 1:
            notes.append(f"{where}: the record calls {a} to {b} {' and '.join(sorted(told))}; settle this before adding the link")
            continue
        links.append({"relationship_id": f"new-R{len(links) + 1}", "person_a_id": a, "relationship_type": "parent-of" if kind == "ParentChild" else "spouse-of", "person_b_id": b,
                      "biological_legal_household": told.pop() if told else "biological-or-legal-as-recorded" if kind == "ParentChild" else "",
                      "supporting_artifact_ids": SOURCE, "status": STATUS, "rationale": "stated in one record; not checked against the image"})
        facts_of(row, [a, b], where)

    # Only those an event is about go into its row: every person named there is taken to have had the event.
    for index, one in enumerate(objects(document.get("events"), "events", notes), 1):
        where, kind = f"event {index}", short(one.get("type"))
        main, others = [], []
        for role in objects(one.get("roles"), f"{where}.roles", notes):
            who = resolve(role.get("person"))
            if not who:
                notes.append(f"{where}: a participant is not a person of this record")
            elif short(role.get("type")) == "Principal":
                main.append(who)
            else:
                others.append(f"{who} as {short(role.get('type')) or 'participant'}")
        date = date_of_fact(one.get("date"), f"{where} {kind}", notes)
        note = ", ".join(others)
        if not main:
            notes.append(f"{where}: {kind or 'event'} {date} names nobody as principal; not proposed" + (f" ({note})" if note else ""))
        else:
            event(kind, main, date, member(one.get("place"), "original"), note=note)

    source = {"artifact_id": SOURCE, "source_title": title or "GEDCOM X record", "source_url_or_path": record, "source_type": "index",
              "summary": citation, "person_ids": ";".join(p["person_id"] for p in people), "provenance_level": "index",
              "access_notes": "images, not read: " + " ".join(images) if images else "", "status": STATUS}
    proposals = {"source": source, "people": people, "links": links, "events": events, "notes": notes}
    assert all(standing(row) == "open" for row in links + events)
    return proposals


def load(path):
    path = Path(path)
    if path.stat().st_size > LIMIT:
        raise ValueError(f"{path.name}: over {LIMIT // 1_000_000} MB; save one record to one file")
    content = path.read_bytes()
    if content.lstrip()[:1] == b"<":
        raise ValueError(f"{path.name}: this looks like XML or a web page; only GEDCOM X JSON is read")
    try:
        document = json.loads(content.decode("utf-8-sig"))
    except UnicodeDecodeError:
        raise ValueError(f"{path.name}: not a UTF-8 text") from None
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.name}: not complete JSON, line {error.lineno}") from None
    except RecursionError:
        raise ValueError(f"{path.name}: nested too deeply") from None
    proposals = read(document)
    proposals["source"]["sha256"] = hashlib.sha256(content).hexdigest()
    proposals["source"]["source_url_or_path"] = proposals["source"]["source_url_or_path"] or path.name
    return proposals


def compare(proposals, case):
    """Name people of the case who share a name with somebody of the record. A name is no proof that two people are one."""
    known = {person.id: set().union(*(name_pairs(name) for name in (person.name, *person.also) if name)) for person in case.people.values()}
    for new in proposals["people"]:
        pairs = set().union(set(), *(name_pairs(name) for name in new["names_as_written"].split("; ") if name))
        pairs = {pair for pair in pairs if pair[1]}  # one word alone says too little
        born = [dates.of(e["date"]) for e in proposals["events"] if e["event_type"] == "birth" and e["person_id"] == new["person_id"]]
        new["compare_with"] = []
        for person, theirs in known.items():
            if not pairs & theirs:
                continue
            stated = [event.date for event in case.by[person]["birth"] if event.date and event.standing != "refuted"] if person in case.by else []
            apart = any(dates.apart(a.loose(), b.loose()) for a in born if a for b in stated)
            new["compare_with"].append({"person_id": person, "name": case.people[person].name, "birth_dates": "disagree" if apart else "do not exclude" if born and stated else "not compared"})
    return proposals


def report(proposals):
    source, lines = proposals["source"], ["Proposals only: nothing was written, nothing is proven.", ""]
    lines += [f"Source: {source['source_title']} ({source['source_url_or_path']})", "", "People"]
    for person in proposals["people"]:
        lines.append(f"  {person['person_id']} {person['preferred_label']}" + (" (principal)" if person["principal"] else "") + (" (living)" if person["living_status"] == "living" else ""))
        lines += [f"      same name as {one['person_id']} {one['name']}; birth dates: {one['birth_dates']}" for one in person.get("compare_with", [])]
    if proposals["links"]:
        lines += ["", "Links, all unresolved"]
        lines += [f"  {row['person_a_id']} {row['relationship_type']} {row['person_b_id']}" + (f" ({row['biological_legal_household']})" if row["biological_legal_household"] else "") for row in proposals["links"]]
    if proposals["events"]:
        lines += ["", "Events"]
        lines += [f"  {row['person_id']} {row['event_type']} {row['date']} {row['place_name']}".rstrip() + (f" ({row['note']})" if row.get("note") else "") for row in proposals["events"]]
    if proposals["notes"]:
        lines += ["", "Look at this"] + [f"  {note}" for note in proposals["notes"]]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots gedcomx", description=__doc__.splitlines()[0])
    parser.add_argument("record", help="one record saved as GEDCOM X JSON")
    parser.add_argument("--case", help="family.md, registers or a tree folder: name the people there who share a name")
    parser.add_argument("--json", action="store_true", help="the rows of the registers, for an agent")
    args = parser.parse_args(argv)
    try:
        proposals = load(args.record)
        if args.case:
            compare(proposals, open_case(args.case))
    except (OSError, ValueError) as error:
        print(f"broots gedcomx: {error}", file=sys.stderr)
        return 2
    print(json.dumps(proposals, ensure_ascii=False, indent=1) if args.json else report(proposals))
    return 0


if __name__ == "__main__":
    sys.exit(main())
