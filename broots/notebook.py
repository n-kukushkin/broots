"""Versioned research records. No assumptions about a spreadsheet, agent or country."""
import json
from collections import defaultdict, deque

FORMAT = "broots.notebook/1"
# Observations, identity decisions and conclusions are deliberately distinct.
REQUIRED = {
    "person": (), "document": (), "assertion": (), "relationship": (),
    "event": (), "place": (), "activity": (),
    "identity": ("person", "state"), "hypothesis": ("text",),
    "conclusion": ("text", "state"), "contradiction": ("text", "state"),
    "question": ("text", "state"), "expected_document": ("description",),
    "answer": ("question", "verbatim"), "decision": ("outcome", "reason"),
    "date_note": ("text",), "task": ("goal", "state"),
    "review": ("reviewer", "finding"), "monitor": ("source", "state"),
    "correspondence": ("direction", "state"),
}


def blank():
    return {"format": FORMAT, "records": [], "dependencies": [], "adapters": {}}


def validate(book):
    if not isinstance(book, dict) or set(book) != set(blank()) or book["format"] != FORMAT:
        raise ValueError("Unknown notebook format")
    if not isinstance(book["adapters"], dict) or not all(isinstance(book[k], list) for k in ("records", "dependencies")):
        raise ValueError("Invalid notebook structure")
    seen = set()
    for record in book["records"]:
        if not isinstance(record, dict) or set(record) != {"kind", "id", "fields"}:
            raise ValueError("A record needs a kind, id and fields")
        kind, key, fields = record["kind"], record["id"], record["fields"]
        if not isinstance(kind, str) or kind not in REQUIRED or not isinstance(key, str) or not key.strip():
            raise ValueError("Unknown record kind or empty id")
        if (kind, key) in seen:
            raise ValueError(f"Duplicate {kind} id")
        seen.add((kind, key))
        if not isinstance(fields, dict) or not all(isinstance(v, str) for v in fields.values()):
            raise ValueError("Keep original field values as strings")
        for name in REQUIRED[kind]:
            if not fields.get(name, "").strip():
                raise ValueError(f"{kind} needs {name}")
    for record in book["records"]:
        if record["kind"] == "identity" and ("person", record["fields"]["person"]) not in seen:
            raise ValueError("An identity must refer to an existing person")
        if record["kind"] == "answer" and ("question", record["fields"]["question"]) not in seen:
            raise ValueError("An answer must refer to an existing question")
    for edge in book["dependencies"]:
        if not isinstance(edge, list) or len(edge) != 2 or not all(
                isinstance(ref, list) and len(ref) == 2 and all(isinstance(v, str) for v in ref)
                and tuple(ref) in seen for ref in edge):
            raise ValueError("A dependency must link two existing records")
    return book


def affected(book, kind, key):
    """List dependent records once, even when the evidence forms a loop. Never change status."""
    links = defaultdict(list)
    for source, target in validate(book)["dependencies"]:
        links[tuple(source)].append(tuple(target))
    if not any(r["kind"] == kind and r["id"] == key for r in book["records"]):
        raise ValueError("Unknown starting record")
    queue = deque([(kind, key)])
    seen = set(queue)
    while queue:
        for target in links[queue.popleft()]:
            if target not in seen:
                seen.add(target)
                queue.append(target)
                yield target


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def loads(text):
    return validate(json.loads(text, object_pairs_hook=unique))
