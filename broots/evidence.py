"""What a statement or a link is worth. Every program asks here, so that the book, the review queue and the checks never answer differently.

A row of a register has a status, which is somebody's judgement, and it may name sources that say otherwise.
Together they give one of four standings:
  proven    a supported status, and nothing speaks against it
  disputed  a supported status, but a source or another row says otherwise. Not proven until somebody has settled it
  open      nobody has claimed that it is proven
  refuted   it was looked at and rejected
"""
import re
from collections import defaultdict
from dataclasses import dataclass

from . import textio

# From weak to strong. One direct record is a sound basis but no corroboration, so programs can ask for more.
SUPPORTED = ("single-source", "corroborated", "strongly-corroborated")
CORROBORATED = SUPPORTED[1:]
OPEN = {"hypothesis", "unresolved", "unassessed"}
KNOWN = {*SUPPORTED, *OPEN, "contradicted"}
# Registers often say "biological-or-legal-as-recorded". Only an explicitly
# non-biological role takes a link out of the pedigree, and that is reported.
NON_BIOLOGICAL = {"legal", "adoptive", "foster", "guardianship", "guardian", "step", "household", "social", "godparent"}
# Other ways to write the same relationship. They are not guessed at, only reported.
LOOKALIKES = {"child-of", "son-of", "daughter-of", "father-of", "mother-of", "parent", "child", "father", "mother"}
SAFE_ID = re.compile(r"[\w.-]+")


def clean(row, column):
    return (row.get(column) or "").strip()


def split_ids(text):
    return [part.strip() for part in re.split(r"[;,]", text) if part.strip()]


def status_of(row):
    return clean(row, "status").casefold() or "unassessed"


def standing(row):
    """proven, disputed, open or refuted, for a row of any register."""
    status = status_of(row)
    if status == "contradicted":
        return "refuted"
    if status not in SUPPORTED:
        return "open"
    return "disputed" if split_ids(clean(row, "contradicting_artifact_ids")) else "proven"


def read_rows(path, key, required=False):
    """Rows of a register whose numbers are safe and stand for one row each."""
    if not path.exists():
        if required:
            raise ValueError(f"{path.name} not found")
        return []
    rows, seen = textio.table(path), set()
    for row in rows:
        number = clean(row, key)
        if not SAFE_ID.fullmatch(number):
            raise ValueError(f"{path.name}: {key} {number!r} may hold only letters, digits, dot, dash and underscore")
        if number in seen:
            raise ValueError(f"{path.name}: {number} is repeated")
        seen.add(number)
    return rows


@dataclass
class Tie:
    """One statement about two people, whatever it was written in. Several of them make a link."""
    id: str
    kind: str  # "parent-of" (a is the parent) or "spouse-of"; anything else is reported and left out
    a: str
    b: str
    role: str = ""  # as written, small letters. Empty: the statement does not say, which is not the same as "by birth"
    status: str = "unassessed"
    sources: tuple = ()
    against: tuple = ()
    why: str = ""
    alternatives: tuple = ()


def ties(rows):
    """The rows of relationship-register.csv."""
    return [Tie(clean(row, "relationship_id"), clean(row, "relationship_type").casefold(), clean(row, "person_a_id"), clean(row, "person_b_id"), clean(row, "biological_legal_household").casefold(),
                status_of(row), tuple(split_ids(clean(row, "supporting_artifact_ids"))), tuple(split_ids(clean(row, "contradicting_artifact_ids"))), clean(row, "rationale"),
                tuple(split_ids(clean(row, "alternatives")))) for row in rows]


def relations(told):
    """({(kind, a, b): link}, notes) out of many ties. kind is "parent-of" (a is the parent) or "spouse-of".

    Several ties may speak about the same two people. The weakest status counts. A rejected row beside others makes the link disputed; alone it takes
    the link out. A rejected adoption says nothing against a birth, and the other way round; a rejected row without a role speaks against both.
    """
    notes, groups, rejected = [], defaultdict(dict), defaultdict(list)
    for tie in told:
        number, a, b, status = tie.id, tie.a, tie.b, tie.status
        kind = "spouse-of" if tie.kind == "spouse" else tie.kind
        if kind not in ("parent-of", "spouse-of"):
            notes.append(f"{number}: skipped, " + (f"write {kind} as parent-of" if kind in LOOKALIKES else f"unknown type {kind!r}"))
            continue
        if not a or not b:
            notes.append(f"{number}: skipped, a person id is missing")
            continue
        if a == b:
            raise ValueError(f"{number}: a person cannot be " + ("their own parent" if kind == "parent-of" else "related to themselves"))
        key = (kind, *(sorted((a, b)) if kind == "spouse-of" else (a, b)))
        role = tie.role if tie.role in NON_BIOLOGICAL else ""
        if status == "contradicted":
            rejected[key].append((role if tie.role else None, number, tie.against, tie.why))
            continue
        if status not in KNOWN:
            notes.append(f"{number}: unknown status {status!r}, treated as not proven")
        link = groups[key].setdefault(role, {"ids": [], "status": status, "role": role, "against": [], "why": [], "sources": [], "alternatives": []})
        link["ids"].append(number)
        link["sources"] += [one for one in tie.sources if one not in link["sources"]]
        link["against"] += [one for one in tie.against if one not in link["against"]]
        link["why"] += [tie.why] if tie.why else []
        link["alternatives"] += [one for one in tie.alternatives if one not in link["alternatives"]]
        if strength(status) < strength(link["status"]):
            link["status"] = status
    links = {}
    for key, roles in groups.items():
        for link in roles.values():
            for role, number, against, why in rejected.get(key, ()):
                if role in (None, link["role"]):
                    link["against"] += [one for one in (*against, number) if one not in link["against"]]
                    link["why"] += [why] if why else []
            link["standing"] = "open" if link["status"] not in SUPPORTED else "disputed" if link["against"] else "proven"
        links[key] = roles.get("") or roles[min(roles)]  # who is a parent by birth and by law is shown as a parent by birth
    for key, found in rejected.items():
        notes += [f"{number}: " + ("contradicted, so the link is disputed" if number in links.get(key, {"against": ()})["against"] else "left out as contradicted")
                  for _, number, _, _ in found]
    return links, notes


def strength(status):
    return SUPPORTED.index(status) if status in SUPPORTED else -1


def circle(parents):
    """Somebody who is their own ancestor in {child: {parents}}, or None. Reads every link once."""
    state = {}
    for start in list(parents):
        if start in state:
            continue
        state[start], path = 1, [(start, iter(parents[start]))]
        while path:
            person, above = path[-1]
            up = next(above, None)
            if up is None:
                state[person] = 2
                path.pop()
            elif state.get(up) == 1:
                return up
            elif up not in state:
                state[up] = 1
                path.append((up, iter(parents.get(up, ()))))
    return None
