"""Read the people and kinship statements of one validated snapshot."""
from .evidence import SAFE_ID, Tie, clean, relations, split_ids


def statements(book):
    """Use the same evidence rules with no CSV projection or sibling files."""
    for record in book["records"]:
        if record["kind"] != "relationship":
            continue
        key, fields = record["id"], record["fields"]
        if not SAFE_ID.fullmatch(key):
            raise ValueError("Invalid relationship identifier")
        yield Tie(key, clean(fields, "kind").casefold(), clean(fields, "from"), clean(fields, "to"),
                  role=clean(fields, "role").casefold(), status=clean(fields, "state").casefold() or "unassessed",
                  sources=tuple(split_ids(clean(fields, "supports"))),
                  against=tuple(split_ids(clean(fields, "challenges"))), why=clean(fields, "reason"),
                  alternatives=tuple(split_ids(clean(fields, "alternatives"))))


def for_person(path, person):
    from .migrate import read_notebook
    from .research import Person, Research

    book = read_notebook(path)
    case = Research(str(path))
    for record in book["records"]:
        if record["kind"] == "person":
            key = record["id"]
            if not SAFE_ID.fullmatch(key):
                raise ValueError("Invalid person identifier")
            case.people[key] = Person(key, clean(record["fields"], "label"))
    if not case.people:
        raise ValueError("The notebook has no people")
    case.links, notes = relations(statements(book))
    for _, first, second in case.links:
        if first not in case.people or second not in case.people:
            raise ValueError("A relationship refers to a missing person in this notebook")
    return case.index(), person or next(iter(case.people)), "\n".join("note: " + note for note in notes)
