"""Extra review prompts for individual family exports."""
import datetime
import html
import re
from html.parser import HTMLParser

from .privacy import FULL_DATE, normal, scan_text


BIRTH = re.compile(r"\b(?:born|birth|dob)\s*[:=-]?\s*(?:in\s+)?(\d{4})\b", re.I)
ADDRESS = re.compile(
    r"\b(?:home|mailing|postal|street|residential) address\s*:\s*\S"
    r"|\b\d{1,6}[a-z]?(?:\s+[\w.'-]{1,40}){1,5}\s+"
    r"(?:street|road|lane|avenue|drive|boulevard|place|terrace|st|rd|ave|blvd)\b"
    r"|\b(?:calle|avenida|via|rue)(?:\s+[\w.'-]{1,40}){1,5}\s+\d{1,6}\b", re.I)


class FamilyNames:
    """A literal, in-memory name index for one explicit local family record."""
    words = re.compile(r"[^\W\d_]+")

    def __init__(self, folder):
        from .family import Record
        path = folder / "family.md"
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected a local family record")
        # The ordinary family reader can recover an interrupted write. A
        # privacy scan must never trigger recovery or edit this folder.
        from .textio import bounded
        markers = [place / ".before" / "whole" for place in (folder, folder / "tree")]
        if any(marker.exists() for marker in markers):
            raise ValueError("Unfinished family write")
        record = Record(path, snapshot=bounded(path, 64 << 20).decode("utf-8-sig"))
        if record.errors:
            raise ValueError("Check the family record first")
        self.names = set()
        for person in record.people.values():
            variants = [person["name"]]
            variants.extend(value for key, value, _ in person["fields"] if key == "written as")
            for value in variants:
                self.names.update(self.words.findall(normal(value).casefold()))
        if not self.names:
            raise ValueError("No usable family names")

    def search(self, text):
        return any(word[0] in self.names for word in self.words.finditer(text.casefold()))


class Blocks(HTMLParser):
    """Join text split by inline markup. Keep the first line of each block."""
    boundaries = set("body p div section article br li tr td th h1 h2 h3 h4 script style".split())

    def __init__(self):
        super().__init__()
        self.blocks = []
        self.parts = []

    def handle_data(self, data):
        if not self.parts:
            self.line = self.getpos()[0]
        self.parts.append(data)

    def flush(self):
        if self.parts:
            self.blocks.append((self.line, " ".join("".join(self.parts).split())))
            self.parts.clear()

    def handle_starttag(self, tag, attrs):
        if tag in self.boundaries:
            self.flush()

    def handle_endtag(self, tag):
        if tag in self.boundaries:
            self.flush()


def signals(text, terms, year):
    yield from scan_text(text, terms)
    for number, raw in enumerate(text.splitlines(), 1):
        line = normal(raw)
        if any(year - 110 <= int(re.search(r"\d{4}", m[0])[0]) <= year
               for m in FULL_DATE.finditer(line)):
            yield number, "possible recent full date"
        if any(year - 110 <= int(m[1]) <= year for m in BIRTH.finditer(line)):
            yield number, "possible recent birth"
        if ADDRESS.search(line):
            yield number, "possible street address"


def review(path, terms):
    if path.is_symlink() or not path.is_file():
        yield "expected a regular file, review by hand"
        return
    year = datetime.date.today().year
    if any(signals(path.name, terms, year)):
        yield "check the file name"
    body = path.read_bytes()
    try:
        text = body.decode("utf-8")
    except UnicodeError:
        text = ""
    if not text.strip() or "\0" in text or body.startswith(b"%PDF-"):
        yield "empty or unsupported file, review by hand"
        return
    found = set(signals(text, terms, year))
    if path.suffix.lower() in (".htm", ".html"):
        found.update(signals(html.unescape(text), terms, year))
        parser = Blocks()
        try:
            parser.feed(text)
            parser.close()
        except (AssertionError, ValueError):
            yield "incomplete HTML scan, review by hand"
        parser.flush()
        for start, block in parser.blocks:
            found.update((start, label) for _, label in signals(block, terms, year))
    for number, label in sorted(found):
        yield f"line {number}: {label}"
