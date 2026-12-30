"""Read family.md, the single record of a small case, and turn it into the tables that the book is built from.

The person and the agent keep one readable file. Nobody fills in tables by hand.
The format is described in broots/guides/start.md.
"""
import argparse
import csv
import re
import shutil
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from . import chapters, commits, dates, revisit
from .evidence import NON_BIOLOGICAL, circle

REGISTERS = Path(__file__).resolve().parent / "registers"
PERSON = {"written as", "born", "died", "place", "living", "parent", "spouse", "lived", "fact", "guess", "because", "note"}
SOURCE = {"kind", "date", "place", "kept", "link", "people", "says", "picture", "same as", "opened", "note"}
CITED = {"born", "died", "lived", "parent", "spouse", "fact"}
YES, NO = {"yes", "true"}, {"no", "false"}
# These lead to evidence but do not prove anything by themselves.
KINDS = {"document", "index", "memory", "first-hand memory", "first hand memory", "photograph", "photo", "online tree", "object", "background"}
WEAK = re.compile(r"memory|tree|guess|photo|picture|object|background", re.I)
# The Russian words, as codes: memories, story, from the words of, oral, tree, pedigree, guess.
# The same said in brackets after "document" or "index": then the kind itself is wrong.
ASIDE = re.compile(r"\b(?:story|told|\u0432\u043e\u0441\u043f\u043e\u043c\u0438\u043d\u0430\u043d\u0438|\u0440\u0430\u0441\u0441\u043a\u0430\u0437|\u0441\u043e \u0441\u043b\u043e\u0432|\u043f\u0430\u043c\u044f\u0442[\u044c\u0438]\b|\u0443\u0441\u0442\u043d|\u0434\u0435\u0440\u0435\u0432[\u043e\u0430]\b|\u0434\u0440\u0435\u0432[\u043e\u0430]\b|\u0440\u043e\u0434\u043e\u0441\u043b\u043e\u0432\u043d|\u0434\u043e\u0433\u0430\u0434\u043a|\u043f\u0440\u0435\u0434\u043f\u043e\u043b\u043e\u0436\u0435\u043d\u0438)", re.I)
FIRST_HAND = re.compile(r"first[- ]hand", re.I)
# Persian and Arabic digits; Hijri in Russian and Persian, Shamsi in Persian.
OTHER_CALENDAR = re.compile(r"[\u0660-\u0669\u06f0-\u06f9]|hijri|jalali|shamsi|hebrew|\bA\.?H\.?\b|\bS\.?H\.?\b|\u0445\u0438\u0434\u0436\u0440|\u0647\u062c\u0631\u06cc|\u0634\u0645\u0633\u06cc", re.I)


PERSON_NUMBER = re.compile(r"(?<![^\W_])P\s*[-\u2010-\u2015_.#]?\s*(\d+)", re.I)


def pointed(value, names=lambda pid: ""):
    """(numbers of people in a "people:" line, parts that say more than numbers). Whoever is written down must not get lost in silence."""
    numbers, strange = [], []
    for part in filter(None, (one.strip() for one in re.split(r"[;,]", value))):
        found = ["P-" + digits for digits in PERSON_NUMBER.findall(part)]
        known = {"and", "with"} | {word for pid in found for word in re.findall(r"\w+", names(pid).casefold())}
        rest = re.findall(r"\w+", re.sub(r"\([^()]*\)", " ", PERSON_NUMBER.sub(" ", part)).casefold())
        numbers += found
        if not found or set(rest) - known:
            strange.append(part)
    return numbers, strange


class Record:
    """family.md as people, sources, corrections and searches. Mistakes are collected, not guessed at."""

    def __init__(self, path):
        self.path = Path(path)
        self.people, self.sources, self.corrections, self.searches = {}, {}, [], []
        self.places = {}  # every name of a place -> (its first name, latitude, longitude)
        self.errors, self.notes, self.lines = [], [], []
        section, entry, last = "", None, None
        for number, raw in enumerate(commits.steady(self.path.parent, lambda: self.path.read_text(encoding="utf-8-sig")).splitlines(), 1):
            line = raw.strip()
            heading = re.match(r"(#{1,6})\s+(.*)", line)
            if heading and section not in ("people", "sources") and re.match(r"[PS]-\d+\b", heading[2]):
                self.errors.append(f"line {number}: {heading[2].split()[0]} is not read. People stand under \"## People\", sources under \"## Sources\"")
                entry, last = None, None
            elif heading and len(heading[1]) < 3:
                section, entry, last = heading[2].strip().casefold(), None, None
            elif heading and section in ("people", "sources"):
                entry, last = self.entry(section, number, heading[2]), None
            elif not line:
                last = None
            elif entry is not None:
                item = re.match(r"[-*]\s+([A-Za-z -]+?)\s*:\s*(.*)", line)
                if item:
                    last = [item[1].casefold(), item[2], number]
                    entry["fields"].append(last)
                elif last and raw[:1].isspace():
                    last[1] += " " + line
                else:
                    entry.setdefault("unread", []).append(line)
                    self.notes.append(f"line {number}: not read, write it as \"- fact: ...\"")
            elif section in ("corrections", "searches") and re.match(r"[-*]\s", line):
                (self.corrections if section == "corrections" else self.searches).append((number, line[1:].strip()))
            elif section == "places" and re.match(r"[-*]\s", line):
                self.place(number, line[1:].strip())
            if section not in ("corrections", "decisions of the person", "searches"):
                self.lines.append((number, "", line, line))
        self.either = {}  # (person, line, the one) -> the others of "P-3 or P-4"
        for key, one in self.people.items():
            one["fields"] = [field for whole in one["fields"] for field in self.alternatives(key, whole)]
        self.verify()

    def alternatives(self, key, field):
        """"parent: P-3 or P-4": one of them, and nobody knows which. Each becomes a possible link of its own, and none is the main one."""
        name, value, number = field
        text, brackets, refs = value.partition("[")
        parts = re.split(r"\s*,?\s+or\s+(?=P-\d)", text.strip())
        if name not in ("parent", "spouse") or len(parts) < 2 or not all(re.match(r"P-\d+", part) for part in parts):
            return [field]
        numbers, out = [re.match(r"P-\d+", part)[0] for part in parts], []
        for pid, part in zip(numbers, parts):
            rest = part[len(pid):].strip(" ,()")
            rest = "" if rest.casefold() == self.people.get(pid, {"name": ""})["name"].casefold() else re.sub(r"\s*\bpossibly\b\s*", "", rest)
            self.either[key, number, pid] = [other for other in numbers if other != pid]
            out.append([name, " ".join(filter(None, (pid, "possibly", rest, brackets + refs))), number])
        return out

    def entry(self, section, number, text):
        kind, store = ("P", self.people) if section == "people" else ("S", self.sources)
        found = re.fullmatch(rf"({kind}-\d+)[.:]?\s+(.+)", text.strip())
        if not found:
            self.errors.append(f"line {number}: write the heading as \"### {kind}-1 Name\"")
            return {"fields": []}
        if found[1] in store:
            self.errors.append(f"line {number}: {found[1]} is used twice")
        store[found[1]] = {"name": found[2].strip(), "fields": [], "line": number}
        return store[found[1]]

    def place(self, number, text):
        """"Tilsit; Sovetsk | 55.08, 21.88 | a note": names, then latitude and longitude in degrees."""
        names, _, rest = text.partition("|")
        found = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", rest.partition("|")[0])
        names = [name.strip() for name in names.split(";") if name.strip()]
        if not names or not found or abs(float(found[1])) > 90 or abs(float(found[2])) > 180:
            self.errors.append(f"line {number}: write a place as \"- Name | latitude, longitude\", for example \"- Genoa | 44.4, 8.9\"")
            return
        for name in names:
            self.places[name] = (names[0], float(found[1]), float(found[2]))

    def where(self, text):
        """The place of the list that a statement names; the longest name wins."""
        return next((self.places[name][0] for name in sorted(self.places, key=len, reverse=True)
                     if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text, re.I)), "")

    def names(self, pid):
        one = self.people.get(pid)
        return " ".join([one["name"], *every(one, "written as")]) if one else ""

    def slips(self, source):
        """People in lines of a source that the program does not know, such as "persons: P-3". A page that needs no people and has such a line stays out."""
        lost = [f"{key}: {value}" for key, value, _ in source["fields"] if key not in SOURCE] + source.get("unread", [])
        found = {"P-" + digits for line in lost
                 for digits in (PERSON_NUMBER if re.match(r"\W*(people|persons?|about|who|names?)\b", line, re.I) else re.compile(r"(?<![^\W_])P[-\u2010-\u2015_](\d+)", re.I)).findall(line)}
        return found or ({"not read"} if lost and first(source, "kind").casefold().startswith("background") else set())

    def verify(self):
        for store, known in ((self.people, PERSON), (self.sources, SOURCE)):
            for key, one in store.items():
                for field in one["fields"]:
                    if field[0] not in known:
                        self.notes.append(f"line {field[2]}: \"{field[0]}\" is not a known word, so the program ignores it")
                    if store is self.people and field[0] in CITED | {"guess"}:
                        value, good, bad = cite(field[1])
                        for ref in good + bad:
                            if ref not in self.sources:
                                self.errors.append(f"line {field[2]}: there is no source {ref}")
                        if field[0] in CITED and not good:
                            self.notes.append(f"line {field[2]}: {key} \"{field[0]}\" names no source")
                        if field[0] in ("born", "died") and "=" not in value and OTHER_CALENDAR.search(value):
                            self.notes.append(f"line {field[2]}: add the common date after \"=\", or the timeline puts it in the wrong place")
                        if field[0] in ("parent", "spouse"):
                            other = re.match(r"P-\d+", value)
                            if not other or other[0] not in self.people:
                                self.errors.append(f"line {field[2]}: \"{field[0]}\" must begin with the number of a person in this file")
                            elif value[len(other[0]):].strip(" ,()").casefold() not in {
                                    "", "possibly", self.people[other[0]]["name"].casefold(), *NON_BIOLOGICAL,
                                    *(f"{a} {b}" for role in NON_BIOLOGICAL for a, b in (("possibly", role), (role, "possibly")))}:
                                self.errors.append(f"line {field[2]}: after {other[0]} write only \"possibly\" or one of: "
                                                   + ", ".join(sorted(NON_BIOLOGICAL)) + " (in English); put the rest into a fact")
                            elif other[0] == key:
                                self.errors.append(f"line {field[2]}: {key} cannot be their own {field[0]}")
            if store is self.people:
                for key, one in store.items():
                    for name, value, number in one["fields"]:
                        if name == "living" and value.strip().casefold() not in YES | NO | {"", "unknown"}:
                            self.errors.append(f"line {number}: write \"living: yes\", \"living: no\" or \"living: unknown\" (in English)")
                    if len({value.strip().casefold() for value in every(one, "living")}) > 1:
                        self.errors.append(f"line {one['line']}: {key} has two different lines \"living:\", keep one")
                    twice = [ref for ref, times in Counter(re.match(r"P-\d+", value)[0] for value in every(one, "parent") if re.match(r"P-\d+", value)).items() if times > 1]
                    if twice:
                        self.errors.append(f"line {one['line']}: {key} has two lines \"parent: {twice[0]}\", keep one")
                    if first(one, "died") and not first(one, "living") and not known_death(first(one, "died")):
                        self.notes.append(f"line {one['line']}: {key} stays out of the book until you write \"living: no\"")
        for key, one in self.sources.items():
            for name, value, number in one["fields"]:
                if name == "kind" and value.strip() and re.sub(r"\s*\([^()]*\)$", "", value.strip()).casefold() not in KINDS:
                    self.errors.append(f"line {number}: the kind must be one of (in English): document, index, memory, "
                                       "first-hand memory, photograph, object, background, online tree")
                if name == "kind" and re.match(r"(?:document|index)\b", value.strip(), re.I) and ASIDE.search(value):
                    self.errors.append(f"line {number}: the words in brackets speak of a memory, a tree or a guess. "
                                       "Write that kind instead: memory, online tree; put a guess into the person as \"guess:\"")
                if name == "opened" and value.strip().casefold() not in YES | NO | {""}:
                    self.errors.append(f"line {number}: write \"opened: yes\" or \"opened: no\" (in English)")
                refs, strange = pointed(value, self.names) if name == "people" else (re.findall(r"S-\d+", value) if name == "same as" else [], [])
                self.errors += [f"line {number}: write the numbers of people, for example \"P-1, P-2\": {part[:60]!r}" for part in strange]
                for ref in refs:
                    if ref not in self.people and ref not in self.sources or ref == key:
                        self.errors.append(f"line {number}: there is no {ref} to point to")
            if not first(one, "kind"):
                self.notes.append(f"line {one['line']}: {key} has no kind, so it proves nothing yet")
        parents = {key: {re.match(r"P-\d+", value)[0] for value in every(one, "parent") if re.match(r"P-\d+", value) and not any(re.search(rf"\b{role}\b", value) for role in NON_BIOLOGICAL)}
                   for key, one in self.people.items()}
        looped = circle(parents)
        if looped:
            self.notes.append(f"{looped} is recorded as their own ancestor: one of the parent lines is wrong")
        for number, text in self.corrections:
            if not correction(text):
                self.errors.append(f"line {number}: write the correction as \"- wrong value -> right value | why\"")

    def left_out(self):
        """What an agent forgets when a family is told: the one who tells, a link, the reason why somebody counts as dead."""
        if not any("memory" in first(one, "kind").casefold() for one in self.sources.values()):
            return []
        near = {key: set() for key in self.people}
        for key, one in self.people.items():
            for other in re.findall(r"^P-\d+", "\n".join(every(one, "parent") + every(one, "spouse")), re.M):
                if other in near:
                    near[key].add(other)
                    near[other].add(key)
        named = lambda keys: ", ".join(f"{key} {self.people[key]['name']}" for key in keys[:5]) + (f" and {len(keys) - 5} more" if len(keys) > 5 else "")
        lines = []
        if self.people and not any(first(one, "living").casefold() in YES for one in self.people.values()):
            lines.append("nobody here is living, so the one who tells has no card. Make one (\"### P-9 ? The one who tells\", living: yes) and link the family to it")
        alone = [key for key in self.people if not near[key]] if len(self.people) > 1 else []
        if alone:
            lines.append(f"connected to nobody: {named(alone)}. If they told who this is, add the parent or spouse line; a namesake or a candidate stays alone")
        born = lambda key: next((int(year) for year in re.findall(r"(?<!\d)\d{4}(?!\d)", first(self.people[key], "born"))), 9999)
        children = {key: [other for other in near[key] if any(value.startswith(key) and not value[len(key):len(key) + 1].isdigit() for value in every(self.people[other], "parent"))] for key in near}
        no_reason = [key for key, one in self.people.items() if first(one, "living").casefold() in NO and not known_death(first(one, "died")) and not first(one, "because")
                     and born(key) > LONG_AGO and all(born(child) > LONG_AGO + 15 for child in children[key])]
        if no_reason:
            lines.append(f"\"living: no\" without a reason: {named(no_reason)}. Did they say so? Then write \"died: yes [S-1]\" or \"because: ...\". If not, write \"living: unknown\": the living are protected")
        return lines

    def origin(self, ref):
        """A copy, an index or a retelling of a source is not a second source."""
        seen = set()
        while ref in self.sources and ref not in seen:
            seen.add(ref)
            other = re.search(r"S-\d+", first(self.sources[ref], "same as"))
            if not other:
                return ref
            ref = other[0]
        return min(seen or {ref})

    def proves(self, ref):
        kind = first(self.sources[ref], "kind")
        return bool(kind) and first(self.sources[ref], "opened").casefold() not in NO and (
            bool(FIRST_HAND.search(kind)) or not WEAK.search(kind))

    def status(self, refs):
        strong = {self.origin(ref) for ref in refs if self.proves(ref)}
        return "corroborated" if len(strong) > 1 else "single-source" if strong else "family-memory" if any(
            "memory" in first(self.sources[ref], "kind").casefold() for ref in refs) else "unresolved" if refs else "unassessed"

    def texts(self):
        """The files in stories/. A link that leads out of the family folder is not followed."""
        return [path for path in sorted((self.path.parent / "stories").glob("*.md")) if self.inside(path)]

    def repeated(self):
        """Places that still state a value withdrawn in Corrections: (file, line, text, wrong value)."""
        texts = [(self.path.name, [row for row in self.lines if not re.match(r"[-*]\s+(says|written as)\s*:", row[2])])]
        told = {}  # an investigation may speak of a mistake on purpose
        for path in self.texts():
            texts.append((f"stories/{path.name}", revisit.lines_of(path.read_text(encoding="utf-8-sig"))))
            told[f"stories/{path.name}"] = {one.casefold() for one in chapters.Chapter(path.stem, path.read_text(encoding="utf-8-sig"))["mistakes"]}
        found = []
        for _, text in self.corrections:
            wrong = correction(text)
            if wrong and len(revisit.plain(wrong[0]).strip()) > 1:
                pattern = [withdrawn(wrong[0])]
                found += [(name, number, shown, wrong[0]) for name, rows in texts for number, _, shown, _ in revisit.matches(rows, pattern) if wrong[0].casefold() not in told.get(name, ())]
        return found

    def chapter_problems(self):
        """What the chapters in stories/ point to and is not in the record."""
        found = {path.stem: chapters.Chapter(path.stem, path.read_text(encoding="utf-8-sig"))
                 for path in self.texts() if path.stem != "opening" and not chapters.PERSON_FILE.fullmatch(path.stem)}
        lines = []
        for name, one in found.items():
            if not one.whole:
                lines.append(f"stories/{name}.md: not in the book. Begin it with \"# Title\", \"- kind: story\" and a line \"---\" before the text")
            lines += [f"stories/{name}.md: {problem}" for problem in one.problems(self.people, self.sources, found)]
        return lines

    def unread_dates(self):
        """[(person, line)] of the cards: lines with a year whose first word the program does not know, so that no other command sees them."""
        out = []
        for pid, one in self.people.items():
            lines = [f"{key}: {value}" for key, value, _ in one["fields"] if key not in PERSON] + one.get("unread", [])
            out += [(pid, " ".join(line.split())) for line in lines if re.search(r"(?<!\d)[12]\d{3}(?!\d)", line)]
        return out

    def tables(self, born="Born", died="Died", lived="Lived"):
        """Rows for the registers, by file name."""
        people, sources, claims, links, events, latest = [], [], [], [], [], {}
        cited = {ref: set() for ref in self.sources}

        def claim(pid, text, refs, against=(), status=None, kind="fact"):
            nonlocal latest
            latest = {"claim_id": f"C-{len(claims) + 1}", "claim_text": text, "subject_person_ids": pid, "claim_type": kind,
                      "artifact_ids": ";".join(refs), "contradicting_artifact_ids": ";".join(against),
                      "supporting_independence_groups": ";".join(sorted({self.origin(r) for r in refs})),
                      "status": status or self.status(refs)}
            claims.append(latest)

        for pid, one in self.people.items():
            dates, latest, placed = {}, {}, set()
            for name, text, number in one["fields"]:
                value, good, bad = cite(text)
                if name in CITED:
                    latest = {}  # a "because:" belongs to the line right above it
                if name in ("born", "died", "lived") and self.where(value) and (name == "lived" or name not in placed):
                    placed.add(name)
                    events.append({"event_id": f"E-{len(events) + 1}", "person_id": pid, "event_type": name, "date": date_of(value.partition("=")[2].strip() or value),
                                   "place_name": self.where(value), "artifact_ids": ";".join(good), "status": self.status(good)})
                if name in CITED | {"guess"}:
                    for ref in good + bad:
                        cited[ref].add(pid)
                if name in ("born", "died"):
                    original, _, common = (part.strip() for part in value.partition("="))
                    dates.setdefault(name, date_of(common or original))
                    shown = f"{common} ({original})" if common else original
                    if shown and shown.casefold() not in YES:
                        claim(pid, f"{born if name == 'born' else died}: {shown}", good, bad, kind="birth" if name == "born" else "death")
                elif name == "lived":
                    claim(pid, f"{lived}: {value}", good, bad)
                elif name == "because":
                    for row in [row for row in links if latest and row.get("line") == latest.get("line", 0)] or [latest]:
                        row["rationale"] = value
                elif name in ("fact", "guess"):
                    claim(pid, value, good, bad, "hypothesis" if name == "guess" else None)
                elif name in ("parent", "spouse"):
                    other = re.match(r"P-\d+", value)[0]
                    rest = value[len(other):].casefold()
                    role = next((word for word in sorted(NON_BIOLOGICAL) if re.search(rf"\b{word}\b", rest)), "")
                    for ref in good + bad:
                        cited[ref].add(other)
                    status = "hypothesis" if "possibly" in rest else self.status(good)
                    links.append({"relationship_id": f"R-{len(links) + 1}", "person_a_id": other if name == "parent" else pid,
                                  "relationship_type": "parent-of" if name == "parent" else "spouse-of",
                                  "person_b_id": pid if name == "parent" else other, "biological_legal_household": role,
                                  "supporting_artifact_ids": ";".join(good), "contradicting_artifact_ids": ";".join(bad),
                                  "independence_groups": ";".join(sorted({self.origin(r) for r in good})),
                                  "status": "unresolved" if status == "family-memory" else status, "line": number, "alternatives": ";".join(self.either.get((pid, number, other), []))})
                    latest = links[-1]
            for row in links:
                row.pop("line", None)
            living = first(one, "living").casefold()
            people.append({"person_id": pid, "preferred_label": one["name"], "names_as_written": ";".join(every(one, "written as")),
                           "living_status": "deceased" if living in NO or not living and known_death(first(one, "died")) else "living" if living in YES else "unknown",
                           "birth_estimate": dates.get("born", ""),
                           "death_estimate": "" if dates.get("died", "").casefold() in YES else dates.get("died", ""),
                           "places": "; ".join(every(one, "place"))})
        for ref, one in self.sources.items():
            about = {pid for value in every(one, "people") for pid in pointed(value, self.names)[0]} | cited[ref] | self.slips(one)
            original, _, common = (part.strip() for part in first(one, "date").partition("="))
            link = first(one, "link")
            sources.append({"artifact_id": ref, "source_title": one["name"], "source_type": first(one, "kind") or "not stated",
                            "record_date": f"{common} ({original})" if common else original, "place_as_written": first(one, "place"),
                            "repository_or_archive": first(one, "kept"), "source_url_or_path": link,
                            "public_link": link if re.match(r"https?://[^\s@]+$", link) else "",
                            "person_ids": ";".join(sorted(about)), "summary": " ".join(every(one, "says")),
                            "independence_group": self.origin(ref)})
        places = [{"place_id": f"L-{i}", "place_name": name, "latitude": lat, "longitude": lon}
                  for i, (name, lat, lon) in enumerate(sorted(set(self.places.values())), 1)]
        return {"place-register.csv": places, "event-register.csv": events, "person-register.csv": people, "artifact-register.csv": sources, "claims-register.csv": claims,
                "relationship-register.csv": links, "search-log.csv": self.search_rows()}

    def search_rows(self):
        rows = []
        for _, text in self.searches:
            parts = [part.strip() for part in text.split("|")] + [""] * 5
            rows.append({"search_id": f"L-{len(rows) + 1}", "timestamp": parts[0], "source_or_domain": parts[1],
                         "query": parts[2], "result_status": parts[3], "next_step": parts[4]})
        return rows

    def inside(self, path):
        """A record from somebody else must not bring other files of this computer into a book."""
        return self.path.parent.resolve() in path.resolve().parents

    def write_case(self, folder, **words):
        """Write the tables, stories and pictures into a new or empty folder."""
        if self.errors:
            raise ValueError(f"{self.path.name} needs corrections; nothing was written\n  " + "\n  ".join(self.errors))
        folder = Path(folder)
        if folder.exists() and any(folder.iterdir()):
            raise ValueError(f"{folder} is not empty; nothing was changed")
        folder.mkdir(parents=True, exist_ok=True)
        for name, rows in self.tables(**words).items():
            header = (REGISTERS / name).read_text(encoding="utf-8").strip().split(",")
            header += [key for key in ("public_link",) if any(key in row for row in rows)]
            with open(folder / name, "w", encoding="utf-8", newline="") as handle:
                table = csv.DictWriter(handle, header)
                table.writeheader()
                table.writerows(rows)
        stories = self.path.parent / "stories"
        for path in sorted(stories.glob("*.md")) if stories.is_dir() else []:
            if not self.inside(path):
                self.notes.append(f"stories/{path.name}: left out, it lies outside the family folder")
                continue
            (folder / "stories").mkdir(exist_ok=True)
            shutil.copyfile(path, folder / "stories" / path.name)
        for ref, one in self.sources.items():
            if not first(one, "picture"):
                continue
            picture = self.path.parent / first(one, "picture")
            if picture.exists() and not self.inside(picture):
                self.notes.append(f"{ref}: the picture is left out, it lies outside the family folder. Copy it into the folder")
            elif picture.is_file():
                (folder / "documents").mkdir(exist_ok=True)
                shutil.copyfile(picture, folder / "documents" / f"{ref}{picture.suffix.lower()}")
            else:
                self.notes.append(f"{ref}: there is no picture {first(one, 'picture')}")


def every(entry, name):
    return [value.strip() for key, value, _ in entry["fields"] if key == name and value.strip()]


def first(entry, name):
    return next(iter(every(entry, name)), "")


def into_git(out, record):
    """A warning when private data leaves its folder for one that git may publish."""
    def under(path):
        path = Path(path).expanduser().resolve()
        return next((place for place in (path, *path.parents) if (place / ".git").exists()), None)
    place = under(out)
    return [f"{out} is inside the git repository {place}: do not publish it by accident"] if place and place != under(record) else []


def cite(text):
    """("born in 1901", ["S-1"], ["S-4"]) from "born in 1901 [S-1; against S-4]"."""
    found = re.search(r"\[([^\[\]]*S-\d+[^\[\]]*)\]\s*$", text)
    if not found:
        return text.strip(), [], []
    good, _, bad = found[1].partition("against")
    return text[:found.start()].strip(), re.findall(r"S-\d+", good), re.findall(r"S-\d+", bad)


LONG_AGO = 1915  # somebody born before this year is taken for dead without a further reason

# Words that make a line about a year something else than a date of death: "unknown, still alive in 2019". The Russian ones: unknown, not, alive, letter, last, born, left.
NOT_A_DEATH = re.compile(r"\b(?:un\w+|not?|never|alive|living|lives|lived|still|last|seen|letter|census|born|birth|baptised|moved|left|emigrated|married|divorced|"
                         r"\u043d\u0435\w*|\u0436\u0438\w+|\u043f\u0438\u0441\u044c\u043c\w+|\u043f\u043e\u0441\u043b\u0435\u0434\w+|\u0440\u043e\u0434\w+|\u0443\u0435\u0445\w+)\b", re.I)
# Before the year of a death may stand only what belongs to a date. The Russian words mean the same as the English ones.
NEAR = set(("about around circa c ca before by after between and "
        "or in on the of early late probably possibly perhaps "
        "winter spring summer autumn fall beginning end mid "
        "de \u0432 \u043e\u043a\u043e\u043b\u043e \u043e\u043a \u0434\u043e \u043f\u043e\u0441\u043b\u0435 \u043c\u0435\u0436\u0434\u0443 \u0438 \u0438\u043b\u0438 \u043f\u0440\u0438\u043c\u0435\u0440\u043d\u043e \u0437\u0438\u043c\u043e\u0439 "
        "\u0437\u0438\u043c\u0430 \u0432\u0435\u0441\u043d\u043e\u0439 \u0432\u0435\u0441\u043d\u0430 \u043b\u0435\u0442\u043e\u043c \u043b\u0435\u0442\u043e \u043e\u0441\u0435\u043d\u044c\u044e \u043e\u0441\u0435\u043d\u044c \u043d\u0430\u0447\u0430\u043b\u0435 "
        "\u043d\u0430\u0447\u0430\u043b\u043e \u043a\u043e\u043d\u0446\u0435 \u043a\u043e\u043d\u0435\u0446 ").split())
MONTHS = tuple(("jan feb mar apr may jun jul aug sep oct nov dec \u044f\u043d\u0432 "
        "\u0444\u0435\u0432 \u043c\u0430\u0440 \u0430\u043f\u0440 \u043c\u0430\u0439 \u043c\u0430\u044f \u043c\u0430\u0435 \u0438\u044e\u043d \u0438\u044e\u043b \u0430\u0432\u0433 \u0441\u0435\u043d \u043e\u043a\u0442 \u043d\u043e\u044f \u0434\u0435\u043a ").split())
# After the year: a place, or the word "year". "2015 moved to Canada" is a sentence.
AFTER = {"in", "at", "near", "or", "and", "aged", "\u0432", "\u0438\u043b\u0438", "\u0433", "\u0433\u043e\u0434", "\u0433\u043e\u0434\u0430", "\u0433\u043e\u0434\u0443", "\u0433\u0433"}


def not_yet(text):
    """The earliest day that this date can mean is still to come."""
    return (dates.of(text).first or date.min) > date.today()


def known_death(text):
    """A year where a date of death is expected, or "yes". An empty line, "unknown" or a sentence says nothing certain. In doubt the person counts as living."""
    value = cite(text)[0].strip()
    if value.casefold() in YES:
        return True
    year = re.search(r"(?<!\d)\d{4}(?!\d)", value)
    if not year or not_yet(date_of(value)) or int(year[0]) > date.today().year or NOT_A_DEATH.search(value):
        return False
    words = re.findall(r"\w+", value[:year.start()].casefold())
    for at, word in enumerate(words):
        day = at > 0 and re.fullmatch(r"\d{1,2}", words[at - 1])
        foreign_month = day and words[at + 1:] in ([], ["de"], ["of"])  # "12 brezna 1950": a month of any language
        if not (word in NEAR or word.startswith(MONTHS) or re.fullmatch(r"\d{1,2}(?:st|nd|rd|th)?", word) or foreign_month):
            return False
    after = re.match(r"\s+([^\W\d_]+)", value[year.end():])
    return not after or after[1].casefold() in AFTER


def date_of(text):
    """The date without the place: everything up to the comma that follows the year."""
    year = re.search(r"\d{4}", text)
    return text[:text.find(",", year.end())].strip() if year and "," in text[year.end():] else text


def withdrawn(value):
    """A corrected value in any Russian grammatical form: Podgorye, iz Podgorya, pod Podgoryem."""
    def one(word):
        stem = word.rstrip("\u0430\u0435\u0438\u043e\u0443\u044b\u044d\u044e\u044f\u044c\u0439")
        return re.escape(stem) + "[\u0430\u0435\u0438\u043e\u0443\u044b\u044d\u044e\u044f\u044c\u0439]*(?:\u043c|\u043c\u0438|\u0445|\u0433\u043e|\u043c\u0443)?" if re.fullmatch("[\u0430-\u044f-]{3,}", stem) else re.escape(word)

    words = revisit.plain(value).split()
    if not re.search("[\u0430-\u044f]", " ".join(words)):
        return revisit.pattern(value, True)
    return re.compile(r"(?<![^\W_])" + r"\s+".join(map(one, words)) + r"(?![^\W_])")


def correction(text):
    found = re.match(r"(.+?)\s*(?:->|→)\s*([^|]+)", text)
    return (found[1].strip().strip('"«»“”'), found[2].strip()) if found else None


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots check", description="Check family.md: broken references, statements without a "
                                     "source, corrected mistakes that a text still repeats, and a book that is out of date.")
    parser.add_argument("file", nargs="?", default="family.md")
    args = parser.parse_args(argv)
    try:
        record = Record(args.file)
        repeated = record.repeated()
    except (OSError, ValueError) as error:
        print(f"broots check: {error}", file=sys.stderr)
        return 2
    from . import together  # it reads records itself
    seen = together.view(record.path.parent) if record.path.name == "family.md" and not record.errors else together.View(record.path.parent)
    hard, soft = seen.hard, seen.soft
    lines = [f"must be corrected: {one}" for one in record.errors + hard]
    lines += [f"still repeats \"{wrong}\": {name}:{number}  {text}" for name, number, text, wrong in repeated]
    book = record.path.parent / "book.html"
    texts = [record.path, *(record.path.parent / "stories").glob("*.md")]
    if book.exists() and book.stat().st_mtime < max(path.stat().st_mtime for path in texts):
        lines.append("book.html is older than the record or a story: build it again")
    elif book.exists() and seen.revision and (made := re.search(r'<meta name="broots-revision" content="(\w+)">', book.read_text(encoding="utf-8", errors="replace"))) and made[1] != seen.revision:
        lines.append("book.html was built from an earlier state of the family: build it again")
    if len(seen.places) > 1:
        lines.append(f"compared: {', '.join(seen.places)}")
    lines += [f"note: {one}" for one in record.notes + record.left_out() + record.chapter_problems()]
    lines += [f"note: {one}" for one in soft[:20]] + [f"note: {len(soft) - 20} more differences between the places of this folder"] * (len(soft) > 20)
    print("\n".join([f"{args.file}: {len(record.people)} people, {len(record.sources)} sources, {len(record.searches)} searches, "
                     f"{len(record.corrections)} corrections.", *lines, *([] if lines else ["Nothing to correct."])]))
    return 1 if record.errors or hard or repeated else 0


if __name__ == "__main__":
    sys.exit(main())
