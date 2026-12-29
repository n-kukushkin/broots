"""A case out of the registers: who may be shown, what must stay out, which pictures and chapters belong to it."""
import base64
import html
import json
import re
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

from . import textio
from .chapters import Chapter, is_person_file, number
from .impact import LOOKALIKES, NON_BIOLOGICAL, OPEN, SUPPORTED, clean
from .names import FIELD, RENAMED, fold, mentions, mentions_anywhere, name_pairs, name_words, run_together, spelled_out
from .prose import markdown

SAFE_ID = re.compile(r"[\w.-]+")
MEMORY = ("memory", "oral", "interview", "recollection", "memoir")
UNPROVEN = SUPPORTED | OPEN  # every status this program knows, apart from "contradicted"


class Printed(HTMLParser):
    """Everything the finished page contains apart from the program's own style and script: (place, text)."""

    INLINE = {"a", "em", "strong", "span"}

    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.parts, self.place, self.skip, self.data = [["title", ""]], "title", False, False
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.data = tag == "script" and attrs.get("type") == "application/json"
        self.skip = tag == "style" or tag == "script" and not self.data
        if attrs.get("id") and tag in ("section", "h3"):
            self.place = attrs["id"]
        elif tag == "option" and SAFE_ID.fullmatch(attrs.get("value") or "") and not attrs["value"].isdigit():
            self.place = "p-" + attrs["value"]
        if tag not in self.INLINE:
            self.parts.append([self.place, ""])
        own = [value for key, value in attrs.items() if key in ("id", "href", "value", "alt", "aria-label") and value]
        self.parts[-1:-1] = [[self.place, urllib.parse.unquote(value).replace("_", " ")] for value in own]

    def handle_endtag(self, tag):
        self.skip = False
        if tag not in self.INLINE:
            self.parts.append([self.place, ""])

    def handle_data(self, text):
        if self.data:
            data = json.loads(text)
            self.parts += [["reader data", value] for value in [*data["names"], *data["names"].values()]]
        elif not self.skip:
            self.parts[-1][1] += text


def bare(data):
    """A photograph without what the camera wrote into it: place, owner, date, comments. Only the way it is turned stays."""
    if data.startswith(b"\xff\xd8"):
        out, at = [data[:2]], 2
        while data[at:at + 1] == b"\xff" and at + 4 <= len(data) and data[at + 1] != 0xDA:
            kind, size = data[at + 1], 2 + int.from_bytes(data[at + 2:at + 4], "big")
            part = data[at:at + size]
            if kind == 0xE1 and part[4:10] == b"Exif\0\0":
                order = "big" if part[10:12] == b"MM" else "little"
                start = 10 + int.from_bytes(part[14:18], order)
                for i in range(int.from_bytes(part[start:start + 2], order)):
                    tag = part[start + 2 + 12 * i:start + 14 + 12 * i]
                    turn = int.from_bytes(tag[8:10], order)
                    if int.from_bytes(tag[:2], order) == 0x112 and 1 < turn < 9:
                        out.append(b"\xff\xe1\0\x22Exif\0\0MM\0*\0\0\0\x08\0\x01\x01\x12\0\x03\0\0\0\x01\0" + bytes([turn]) + bytes(6))
            elif kind not in {0xE1, 0xFE, *range(0xE3, 0xEE), 0xEF}:  # colours stay
                out.append(part)
            at += size
        # Phones append further pictures and videos, with their own notes, after the end of the first one.
        end = data.rfind(b"\xff\xd9") if data.count(b"\xff\xd8\xff") == 1 else data.find(b"\xff\xd9", at)
        return b"".join(out) + data[at:end + 2 if end > 0 else None]
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        out, at = [data[:8]], 8
        while at + 12 <= len(data):
            size = 12 + int.from_bytes(data[at:at + 4], "big")
            if data[at + 4:at + 8] not in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"):
                out.append(data[at:at + size])
            at += size
        return b"".join(out)
    return data


def split_ids(text):
    return [part.strip() for part in re.split(r"[;,]", text) if part.strip()]


def read_rows(path, key, required=False):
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


PICTURES = {".svg": ("svg+xml", b"<svg"), ".png": ("png", b"\x89PNG"), ".jpg": ("jpeg", b"\xff\xd8\xff"), ".jpeg": ("jpeg", b"\xff\xd8\xff")}
OPENING = "opening"  # stories/opening.md stands at the beginning of the book
NAMES = ("preferred_label", "names_as_written", "normalized_name_variants")


def is_background(artifact):
    return clean(artifact, "source_type").casefold().startswith("background")


def is_memory(artifact):
    kind = clean(artifact, "source_type").casefold()
    return any(re.search(rf"\b{word}", kind) for word in MEMORY)


class Case:
    """What may be shown. Anything that names a person who is not shown is left out as a whole."""

    def __init__(self, folder, include_living=False, namesakes=()):
        folder = Path(folder)
        self.notes, self.left_out, self.living = [], 0, include_living
        rows = read_rows(folder / "person-register.csv", "person_id", required=True)
        shown = [r for r in rows if include_living or clean(r, "living_status").casefold() == "deceased"]
        self.people = {clean(r, "person_id"): r for r in shown}
        hidden = [r for r in rows if clean(r, "person_id") not in self.people]
        self.hidden_ids = {clean(r, "person_id") for r in hidden}
        self.hidden_numbers = self.joined = None
        self.hidden_pairs = set().union(*map(self.names, hidden))
        for pid in namesakes:
            if pid not in self.people:
                raise ValueError(f"--namesake {pid}: no such person is shown")
            own = FIELD.join(clean(self.people[pid], column) for column in NAMES)
            allowed = {pair for pair in self.hidden_pairs if mentions(own, {pair})}
            self.hidden_pairs -= allowed
            self.notes.append(f"{pid}: their name is allowed, although {len(allowed)} name forms of hidden people match it")
        if hidden:
            self.notes.append(f"{len(hidden)} people left out: living_status is not deceased")
        if not self.people:
            raise ValueError("nobody to show: only people with living_status deceased are included")
        self.artifacts = self.filtered(folder / "artifact-register.csv", "artifact_id", "person_ids",
                                       ("source_title", "summary", "names_as_written", "place_as_written", "repository_or_archive",
                                        "archival_reference", "record_date", "source_type", "public_link"))
        self.claims = self.filtered(folder / "claims-register.csv", "claim_id", "subject_person_ids", ("claim_text",))
        self.unsure, seen = set(), set()  # births and deaths whose date no document supports
        for row in self.claims.values():
            key = (clean(row, "subject_person_ids"), clean(row, "claim_type").casefold())
            if key[1] in ("birth", "death") and key not in seen:
                seen.add(key)
                if (clean(row, "status").casefold() or "unassessed") not in SUPPORTED:
                    self.unsure.add(key)
        self.links = self.load_links(folder / "relationship-register.csv")
        self.places, self.events = self.load_places(folder)
        self.stories, self.chapters = self.load_stories(folder / "stories")
        self.chosen = False  # True when somebody named the chapters and their order
        self.pictures = self.load_pictures(folder / "documents")

    def name(self, pid):
        return clean(self.people[pid], "preferred_label") or pid

    @staticmethod
    def names(row):
        """Name pairs of one person from every name column."""
        found = set()
        for name in [name for column in NAMES for name in re.split(r"[;|\n]", clean(row, column))]:
            pairs, maiden = name_pairs(name), re.match(r"\s*(\w+)", fold(name))
            if maiden and RENAMED.fullmatch(maiden[1]) and all(not pair[1] for pair in pairs):
                # "nee Stone" is no name by itself: her parents are called Stone too.
                pairs = {(own, pair[0]) for pair in pairs for own in name_words(clean(row, "preferred_label")) if own != pair[0]}
            found |= pairs
        return found

    def mentions_hidden(self, text):
        folded = fold(text)
        numbers = (i for i in self.hidden_ids if not i.isdigit())
        return (any(re.search(rf"(?<![\w-]){re.escape(fold(i))}(?![\w-])", folded) for i in numbers) or self.points_hidden(text)
                or mentions(text, self.hidden_pairs) is not None or run_together(text, self.hidden_joined()))

    def hidden_joined(self):
        if self.joined is None:
            self.joined = {one + other for a, b in self.hidden_pairs if a and b for one, other in ((a, b), (b, a))}
        return self.joined

    def points_hidden(self, text):
        """The number of a hidden person in any dress: (<P-3>), #p-P-3, person:p_3."""
        if self.hidden_numbers is None:
            numbers = [{int(found[1]) for found in (re.fullmatch(r"P-(\d+)", one) for one in ids) if found} for ids in (self.hidden_ids, self.people)]
            self.hidden_numbers = numbers[0] - numbers[1]
        return any(int(number) in self.hidden_numbers for number in re.findall(r"(?<![^\W_])(?:[Pp][-\u2010-\u2015_]|P\s?[.#]?\s?|(?i:person)\W{0,2}(?:p\W{0,2})?)(\d+)", urllib.parse.unquote(html.unescape(text))))

    def check(self, page):
        """Refuse a finished page that still names a hidden person anywhere."""
        found = {}
        for place, text in Printed(page).parts:
            if text.strip() and self.mentions_hidden(text):
                found.setdefault(place, " ".join(text.split())[:80])
        if found:
            some = "".join(f"\n  #{place}: {text}" for place, text in list(found.items())[:10])
            raise ValueError(f"nothing was written: {len(found)} places name someone who is not shown{some}\n"
                             "Correct the registers. If p-ID is a deceased person with the same name, add --namesake ID")

    def filtered(self, path, key, people, texts):
        kept = {}
        for row in read_rows(path, key):
            ids = split_ids(clean(row, people))
            free = people == "person_ids" and is_background(row)  # a page about a time or a trade concerns nobody in person
            if not ids and not free or not set(ids) <= set(self.people):
                reason = f"{people} is empty" if not ids else "it concerns someone who is not shown"
            elif self.mentions_hidden(urllib.parse.unquote(FIELD.join(clean(row, column) for column in (key, "status", *texts)))):
                reason = "it names someone who is not shown"
            else:
                kept[clean(row, key)] = row
                continue
            self.left_out += 1
            self.notes.append(f"{clean(row, key)}: left out, {reason}")
        return kept

    def load_places(self, folder):
        """({place: (latitude, longitude)}, [what happened to whom, when and where])"""
        places = {}
        for row in read_rows(folder / "place-register.csv", "place_id"):
            try:
                lat, lon = float(clean(row, "latitude")), float(clean(row, "longitude"))
            except ValueError:
                lat = lon = 999
            if abs(lat) <= 90 and abs(lon) <= 180:
                places[clean(row, "place_name")] = (lat, lon)
            else:
                self.notes.append(f"{clean(row, 'place_id')}: not on the map, latitude and longitude must be numbers in degrees")
        events = []
        for number, row in self.filtered(folder / "event-register.csv", "event_id", "person_id", ("date", "place_name")).items():
            kind = clean(row, "event_type").casefold()
            if clean(row, "place_name") not in places or kind not in ("born", "lived", "died") or clean(row, "person_id") not in self.people:
                self.notes.append(f"{number}: not on the map, it needs one person, one of born, lived, died, and a place of place-register.csv")
                continue
            events.append({"person_id": clean(row, "person_id"), "event_type": kind, "date": clean(row, "date"), "place": clean(row, "place_name"),
                           "open": (clean(row, "status").casefold() or "unassessed") not in SUPPORTED})
        return places, events

    def load_links(self, path):
        links, refuted = {}, set()
        for row in read_rows(path, "relationship_id"):
            number, kind = clean(row, "relationship_id"), clean(row, "relationship_type").casefold()
            a, b = clean(row, "person_a_id"), clean(row, "person_b_id")
            kind = "spouse-of" if kind == "spouse" else kind
            if kind not in ("parent-of", "spouse-of"):
                self.notes.append(f"{number}: skipped, " + (f"write {kind} as parent-of" if kind in LOOKALIKES else f"unknown type {kind!r}"))
                continue
            if a not in self.people or b not in self.people:
                self.notes.append(f"{number}: left out, it concerns someone who is not shown")
                continue
            if a == b:
                raise ValueError(f"{number}: a person cannot be related to themselves")
            key = (kind, *(sorted((a, b)) if kind == "spouse-of" else (a, b)))
            status = clean(row, "status").casefold() or "unassessed"
            if status == "contradicted":
                refuted.add(key)
                self.notes.append(f"{number}: left out as contradicted")
                continue
            if status not in UNPROVEN:
                self.notes.append(f"{number}: unknown status {status!r}, shown as not proven")
            role = clean(row, "biological_legal_household").casefold()
            link = links.setdefault(key, {"open": False, "role": role if role in NON_BIOLOGICAL else ""})
            link["open"] = link["open"] or status not in SUPPORTED
            why = clean(row, "rationale")
            if status not in SUPPORTED and why and not self.mentions_hidden(why):
                link["why"] = why
        for key in refuted & set(links):
            links[key]["open"] = True
        return links

    def load_stories(self, folder):
        """({"opening" or a person: text}, {file name: chapter})"""
        stories, chapters = {}, []
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            name = path.stem
            if path.is_symlink():
                self.notes.append(f"stories/{path.name}: left out, it is a link to another place")
                continue
            chapter = None
            if name not in self.people and name != OPENING:
                if is_person_file(name, self.people, self.hidden_ids):
                    self.notes.append(f"stories/{path.name}: left out, no such person is shown")
                    continue
                chapter = Chapter(name, path.read_text(encoding="utf-8-sig"))
                if not chapter.whole or not re.fullmatch(r"[\w-]+", name):
                    self.notes.append(f"stories/{path.name}: left out. A chapter begins with \"# Title\", \"- kind: story\" and a line \"---\" before its text; "
                                      "its file name has only letters, digits and hyphens")
                    continue
                if chapter.unread or set(chapter["people"]) - set(self.people):
                    # A slip such as "persons: P-9" or "P-1 P-9" must not publish what was meant to stay out.
                    strange = chapter.unread + [f"no such person is shown: {one[:40]}" for one in chapter["people"] if one not in self.people]
                    self.left_out += 1
                    self.notes.append(f"stories/{path.name}: left out, {'; '.join(strange)}")
                    continue
                words = re.sub(r"(?<=[a-z])(?=[A-Z])|[-_\d]+", " ", name)
                if self.points_hidden(name.upper()) or self.mentions_hidden(words) or mentions_anywhere(words, self.hidden_pairs) or run_together(name + ".md", self.hidden_joined()):
                    self.left_out += 1
                    self.notes.append(f"stories/{path.name}: left out, its file name names someone who is not shown")
                    continue
            text = re.sub(r"<!--.*?(-->|\Z)", "", path.read_text(encoding="utf-8-sig"), flags=re.S).strip()
            top, body = chapter.words() if chapter else ("", text)
            # "[Grace](P-9), born in Boston" points to one hidden person even without the surname.
            linked = {number(target.strip().lstrip("#")) for target in re.findall(r"\]\(([^)]*)\)", text)} | set(chapter["people"] if chapter else ())
            if linked & self.hidden_ids or self.points_hidden(text) or self.mentions_hidden(top) or any(self.mentions_hidden(part) for _, part in Printed(markdown(body, self.people)).parts):
                self.left_out += 1
                self.notes.append(f"stories/{path.name}: left out, it names someone who is not shown")
            elif chapter:
                chapters.append(chapter)
            elif text:
                stories[name] = text
        # A version for children does not outlive its story: it tells the same about the same people.
        while lost := [one for one in chapters if one["version of"] and one["version of"] not in {other.name for other in chapters}]:
            chapters = [one for one in chapters if one not in lost]
            self.left_out += len(lost)
            self.notes += [f"stories/{one.name}.md: left out, its story {one['version of']} is not in the book" for one in lost]
        return stories, {one.name: one for one in sorted(chapters, key=lambda one: one.order)}

    def load_pictures(self, folder):
        """Pictures of the documents that are shown, as data for the page: {artifact_id: data address}."""
        pictures = {}
        for path in sorted(folder.iterdir()) if folder.is_dir() else []:
            kind, start = PICTURES.get(path.suffix.lower(), (None, None))
            if not kind:
                continue
            if path.stem not in self.artifacts or path.stem in pictures or path.is_symlink():
                self.notes.append(f"documents/{path.name}: left out, "
                                  + ("one picture for a document is enough" if path.stem in pictures else "no such document is shown"))
                continue
            data = path.read_bytes()
            text = ""
            if kind == "svg+xml":
                try:
                    text = data.decode("utf-8")
                except UnicodeDecodeError:
                    pass
                if not text or "<!ENTITY" in text.upper() or re.search(r"encoding=.(?!utf-8)", text[:200], re.I):
                    self.notes.append(f"documents/{path.name}: left out, only plain UTF-8 drawings can be searched for names")
                    continue
            if start not in data[:1000 if text else len(start)]:
                self.notes.append(f"documents/{path.name}: left out, the file is not what its name says")
            elif text and (self.mentions_hidden(re.sub(r"<[^>]*>", " ", text)) or self.mentions_hidden(re.sub(r'[<>="]', "|", text))
                           or any(mentions_anywhere(re.sub(r"<[^>]*>", gap, text), self.hidden_pairs) for gap in ("", " "))
                           or spelled_out(text, self.hidden_pairs)):
                self.left_out += 1
                self.notes.append(f"documents/{path.name}: left out, it names someone who is not shown")
            else:
                pictures[path.stem] = f"data:image/{kind};base64,{base64.b64encode(bare(data)).decode('ascii')}"
        return pictures

    def relatives(self, pid):
        found = {"parents": [], "children": [], "partners": []}
        for (kind, a, b), link in self.links.items():
            if pid in (a, b):
                group = "partners" if kind == "spouse-of" else "parents" if pid == b else "children"
                found[group].append((b if pid == a else a, link))
        return found

    def edges(self):
        """Steps for the reader's path: up to a parent, down to a child, sideways to a spouse."""
        edges = {pid: [] for pid in self.people}
        for (kind, a, b), link in self.links.items():
            edges[b].append([a, "s" if kind == "spouse-of" else "u", int(link["open"])])
            edges[a].append([b, "s" if kind == "spouse-of" else "d", int(link["open"])])
        return edges
