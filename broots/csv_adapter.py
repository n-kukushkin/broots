"""Legacy broots tables and kinship interchange. See THIRD_PARTY_NOTICES.md."""
import csv
import io

from . import notebook

# The order matters only on the way out to a spreadsheet.
LAYOUT = {
    "artifact-register.csv": ("document", {
        "artifact_id": "id",
        "captured_at": "captured",
        "source_title": "title",
        "source_url_or_path": "location",
        "source_type": "kind",
        "repository_or_archive": "repository",
        "archival_reference": "reference",
        "record_date": "date",
        "place_as_written": "place",
        "language_script": "script",
        "person_ids": "people",
        "names_as_written": "names",
        "summary": "summary",
        "provenance_level": "provenance",
        "directness": "directness",
        "originality": "originality",
        "independence_group": "group",
        "legibility": "legibility",
        "access_notes": "access",
        "sha256": "digest",
        "related_claim_ids": "assertions",
        "reliability_notes": "reliability",
        "status": "state",
    }),
    "person-register.csv": ("person", {
        "person_id": "id",
        "preferred_label": "label",
        "living_status": "living",
        "names_as_written": "names",
        "normalized_name_variants": "variants",
        "birth_estimate": "birth",
        "death_estimate": "death",
        "places": "places",
        "historical_jurisdictions": "jurisdictions",
        "relatives_as_reported": "reported_family",
        "occupation_or_status": "occupation",
        "confession_or_community_as_recorded": "community",
        "source_artifact_ids": "documents",
        "candidate_status": "identity_state",
        "merge_or_split_rationale": "identity_reason",
        "notes": "notes",
    }),
    "claims-register.csv": ("assertion", {
        "claim_id": "id",
        "claim_text": "text",
        "subject_person_ids": "people",
        "claim_type": "kind",
        "artifact_ids": "supports",
        "supporting_independence_groups": "groups",
        "contradicting_artifact_ids": "challenges",
        "status": "state",
        "confidence": "confidence",
        "rationale": "reason",
        "next_action": "next",
    }),
    "relationship-register.csv": ("relationship", {
        "relationship_id": "id",
        "person_a_id": "from",
        "relationship_type": "kind",
        "person_b_id": "to",
        "biological_legal_household": "role",
        "claim_ids": "assertions",
        "supporting_artifact_ids": "supports",
        "contradicting_artifact_ids": "challenges",
        "independence_groups": "groups",
        "status": "state",
        "confidence": "confidence",
        "rationale": "reason",
        "alternatives": "alternatives",
    }),
    "search-log.csv": ("activity", {
        "search_id": "id",
        "timestamp": "time",
        "target_person_ids": "people",
        "research_goal": "goal",
        "query": "query",
        "language_locale": "locale",
        "source_or_domain": "source",
        "filters": "filters",
        "result_status": "outcome",
        "artifact_ids": "documents",
        "blocker": "blocker",
        "captcha_attempts": "attempts",
        "next_step": "next",
        "scope": "scope",
    }),
    "event-register.csv": ("event", {
        "event_id": "id",
        "person_id": "person",
        "event_type": "kind",
        "date": "date",
        "place_name": "place",
        "artifact_ids": "documents",
        "status": "state",
    }),
    "place-register.csv": ("place", {
        "place_id": "id",
        "place_name": "label",
        "latitude": "latitude",
        "longitude": "longitude",
        "note": "note",
    }),
}


def header(name):
    return list(LAYOUT[name][1])


def identifiers():
    return {name: header(name)[0] for name in LAYOUT}


def templates():
    return {name: ",".join(header(name)) + "\n" for name in sorted(LAYOUT)}


def evidence_links(book):
    """Only explicit citations trigger a review. A mention is not a dependency."""
    from .evidence import split_ids
    targets = {
        "person": {"documents": "document"},
        "event": {"documents": "document"},
        "assertion": {"supports": "document", "challenges": "document"},
        "relationship": {"assertions": "assertion", "supports": "document", "challenges": "document"},
    }
    known = {(r["kind"], r["id"]) for r in book["records"]}
    unresolved = []
    for record in book["records"]:
        seen = set()
        target = [record["kind"], record["id"]]
        for field, kind in targets.get(record["kind"], {}).items():
            for key in split_ids(record["fields"].get(field, "")):
                if (kind, key) in seen:
                    continue
                seen.add((kind, key))
                edge = [[kind, key], target]
                if (kind, key) in known:
                    book["dependencies"].append(edge)
                else:
                    unresolved.append(edge)
    if unresolved:
        book["adapters"]["unresolved_citations"] = unresolved


def decode(tables):
    """Save column order and unmapped values, including blank cells. Never infer links."""
    book = notebook.blank()
    columns = book["adapters"]["csv"] = {}
    if not tables or set(tables) - set(LAYOUT):
        raise ValueError("Expected known case tables")
    for name in sorted(tables):
        kind, mapping = LAYOUT[name]
        rows = csv.reader(io.StringIO(tables[name], newline=""), strict=True)
        keys = next(rows, [])
        if header(name)[0] not in keys or len(set(keys)) != len(keys) or not all(keys):
            raise ValueError(f"{name}: missing identifier, empty or repeated column")
        columns[name] = keys
        for row in rows:
            if len(row) != len(keys):
                raise ValueError(f"{name}: check row ending on line {rows.line_num}")
            fields = {mapping.get(k, "extra:" + k): v for k, v in zip(keys, row)}
            book["records"].append(dict(kind=kind, id=fields.pop("id"), fields=fields))
    evidence_links(book)
    return notebook.validate(book)


def encode(book):
    """Refuse a lossy projection, even if just one new field would be dropped."""
    notebook.validate(book)
    columns = book["adapters"].get("csv")
    if not isinstance(columns, dict) or set(columns) - set(LAYOUT):
        raise ValueError("Expected the original table layout")
    tables = {}
    for name, keys in columns.items():
        kind, mapping = LAYOUT[name]
        if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
            raise ValueError("Invalid column names")
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(keys)
        for item in book["records"]:
            if item["kind"] == kind:
                fields = dict(item["fields"], id=item["id"])
                writer.writerow(fields.get(mapping.get(k, "extra:" + k), "") for k in keys)
        tables[name] = stream.getvalue()
    restored = decode(tables)
    # Each table preserves its row order. After a repeat import the notebook
    # can interleave kinds, while decoding visits one whole table at a time.
    # Compare edges with multiplicity so duplicate links cannot disappear.
    if (restored["adapters"] != book["adapters"]
            or sorted(restored["records"], key=lambda r: r["kind"]) != sorted(book["records"], key=lambda r: r["kind"])
            or sorted(restored["dependencies"]) != sorted(book["dependencies"])):
        raise ValueError("The original tables cannot represent every record, field or dependency")
    return tables


def read_tables(folder):
    """The existing operational view requires people and checks each row identifier."""
    from .evidence import read_rows
    return {name: read_rows(folder / name, key, LAYOUT[name][0] == "person")
            for name, key in identifiers().items()}


def coverage_rows(book):
    """Build only the read model for coverage. Never use this view for export."""
    from .evidence import SAFE_ID

    layouts = {kind: (name, mapping) for name, (kind, mapping) in LAYOUT.items()}
    tables = {name: [] for name in LAYOUT}
    for record in book["records"]:
        kind, key, fields = record["kind"], record["id"], record["fields"]
        if kind not in layouts:
            continue
        if not SAFE_ID.fullmatch(key):
            raise ValueError(f"Invalid {kind} identifier")
        name, mapping = layouts[kind]
        row = {column: key if field == "id" else fields.get(field, "")
               for column, field in mapping.items()}
        for field, value in fields.items():
            if field.startswith("extra:"):
                column = field[6:]
                if column in mapping:
                    raise ValueError(f"Ambiguous {kind} field")
                row[column] = value
        tables[name].append(row)
    if not tables["person-register.csv"]:
        raise ValueError("The notebook has no people")
    return tables
