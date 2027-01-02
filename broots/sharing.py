"""Extra review prompts for individual family exports."""
import csv
import datetime
import html
import re
import unicodedata
from html.parser import HTMLParser

from .privacy import FULL_DATE, SharingPhrase, normal, scan_text


# Family exports may contain localized dates and HTML datetime attributes.
EXPORT_DATE = re.compile(
    r"\b\d{1,2}\s+de\s+[^\W\d_]{3,}\.?\s+del?\s+\d{4}\b"
    r"|\b\d{4}-\d{2}-\d{2}(?=T\d{2}:\d{2})", re.I)
BIRTH = re.compile(r"\b(?:born|birth|dob)\s*[:=-]?\s*(?:in\s+)?(\d{4})\b", re.I)
ADDRESS = re.compile(
    r"\b(?:home|mailing|postal|street|residential) address\s*:\s*\S"
    r"|\b\d{1,6}[a-z]?(?:\s+[\w.'-]{1,40}){1,5}\s+"
    r"(?:street|road|lane|avenue|drive|boulevard|place|terrace|st|rd|ave|blvd)\b"
    r"|\b(?:calle|avenida|via|rue)(?:\s+[\w.'-]{1,40}){1,5}\s+\d{1,6}\b", re.I)


class FamilyNames:
    """An in-memory name index for one explicit local family record."""
    name_tags = {"NAME", "NICK", "GIVN", "SURN", "FONE", "ROMN", "_MARNM", "_RUFNAME"}
    # TRAN is also used for places. Only follow it inside a name.
    name_details = name_tags | {"TRAN", "SPFX"}
    words = re.compile(r"[^\W\d_]+")

    def __init__(self, folder):
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Expected a local family folder")
        self.names = set()
        for root in (folder, folder / "tree", folder / "case"):
            if root.is_symlink() or (root / ".before" / "whole").exists():
                raise ValueError("Linked folder or unfinished family write")
            self.read_notebook(root / "notebook.json")
            if root == folder:
                self.read_record(root / "family.md")
            if root != folder / "case":
                self.read_table(root / "people.csv", ("name",))
                self.read_table(root / "facts.csv", ("value",), facts=True)
            self.read_table(root / "person-register.csv",
                            ("preferred_label", "names_as_written", "normalized_name_variants"))
        if not self.names:
            raise ValueError("No usable family names")

    @staticmethod
    def name_key(word):
        # Scans and exports often omit accents. Keep the original records intact.
        if word.isascii():
            return word
        return "".join(
            base for letter in word
            for base in (unicodedata.normalize("NFD", letter)
                         if unicodedata.name(letter, "").startswith("LATIN ") else letter)
            if not unicodedata.combining(base)
        )

    # Optional Arabic and Hebrew marks must be removed before splitting words.
    # Keep letters such as alef with hamza distinct.
    optional_marks = re.compile(r"[\u0640\u064b-\u0652\u0670\u05b0-\u05bd\u05bf\u05c1\u05c2\u05c7]")

    def keys(self, text):
        folded = text.casefold()
        if not folded.isascii():
            folded = self.optional_marks.sub("", folded)
        return (self.name_key(word[0]) for word in self.words.finditer(folded))

    def add(self, value):
        self.names.update(self.keys(normal(value)))

    @staticmethod
    def present(path):
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError("Expected a regular file")
        return path.is_file()

    def read_record(self, path):
        from .family import Record
        from .textio import bounded
        if not self.present(path):
            return
        # Avoid triggering recovery in the ordinary family reader.
        record = Record(path, snapshot=bounded(path, 64 << 20).decode("utf-8-sig"))
        if record.errors:
            raise ValueError("Check the family record first")
        for person in record.people.values():
            self.add(person["name"])
            for key, value, _ in person["fields"]:
                if key == "written as":
                    self.add(value)

    def read_notebook(self, path):
        if not self.present(path):
            return
        # A partial check must not look clean on builds without the notebook reader.
        try:
            from .notebook import loads
        except ImportError as error:
            raise ValueError("Notebook reader unavailable") from error
        from .textio import bounded
        try:
            book = loads(bounded(path, 256 << 20).decode("utf-8"))
        except RecursionError as error:
            raise ValueError("Invalid notebook") from error
        for record in book["records"]:
            if record["kind"] in ("person", "identity"):
                for field in ("label", "name", "names", "variants"):
                    self.add(record["fields"].get(field, ""))

    def read_name_details(self, text):
        from .tree import unpack
        try:
            nodes = unpack(text)
            while nodes:
                node = nodes.pop()
                if node.tag.upper() in self.name_details:
                    self.add(node.value)
                    nodes.extend(node.kids)
        except (AttributeError, IndexError, KeyError, RecursionError, TypeError) as error:
            raise ValueError("Invalid name details") from error

    def read_table(self, path, columns, facts=False):
        if not self.present(path):
            return
        try:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                rows = csv.reader(stream, strict=True)
                header = next(rows, [])
                indexes = [header.index(key) for key in columns if key in header]
                kind = header.index("kind") if facts else None
                details = header.index("details") if facts and "details" in header else None
                if not indexes or len(header) != len(set(header)):
                    raise ValueError("Invalid name table")
                for row in rows:
                    if not row:
                        continue
                    if len(row) != len(header):
                        raise ValueError("Incomplete name table")
                    if facts and row[kind].upper() not in self.name_tags:
                        continue
                    if details is not None and row[details]:
                        self.read_name_details(row[details])
                    for index in indexes:
                        self.add(row[index])
        except csv.Error as error:
            raise ValueError("Cannot read name table") from error

    def search(self, text):
        return any(key in self.names for key in self.keys(text))


HYPHENS = ("-", "\u2010", "\u00ad")


class Blocks(HTMLParser):
    """Join text split by inline markup. Keep the first line of each block."""
    boundaries = set("body p div section article br li tr td th h1 h2 h3 h4 script style".split())

    def __init__(self):
        super().__init__()
        self.blocks = []
        self.births = []
        self.book = self.warning = self.private = False
        self.parts = []
        self.after_break = False

    def handle_data(self, data):
        if self.after_break:
            # Source indentation after a rendered break is not a second break.
            data = data.lstrip()
            if not data:
                return
            self.after_break = False
        if not self.parts:
            self.line = self.getpos()[0]
        self.parts.append(data)

    def flush(self):
        self.after_break = False
        if self.parts:
            text = "".join(self.parts)
            # Keep line breaks for printed names as well as the reflowed paragraph.
            if any(mark in text for mark in HYPHENS) and len(text.splitlines()) > 1:
                self.blocks.append((self.line, text))
            self.blocks.append((self.line, " ".join(text.split())))
            self.parts.clear()

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            fields = dict(attrs)
            self.book |= fields.get("name") == "generator" and fields.get("content") == "broots book"
            self.private |= fields.get("name") == "broots-include-living" and fields.get("content") == "yes"
        elif tag == "li":
            fields = dict(attrs)
            if fields.get("data-broots-event") == "birth":
                self.births.append((self.getpos()[0], fields.get("data-claim") or ""))
        elif tag == "p":
            # Earlier books have a translated warning but no private metadata.
            self.warning |= "warn" in (dict(attrs).get("class") or "").split()
        if tag == "br" and self.parts and self.parts[-1].rstrip().endswith(HYPHENS):
            self.parts.append("\n")
            self.after_break = True
        elif tag in self.boundaries:
            self.flush()
        # Accessible names can wrap across source lines or contain encoded breaks.
        # Keep each value separate from neighboring attributes and visible text.
        for _, value in attrs:
            if value and len(value.splitlines()) > 1:
                self.blocks.append((self.getpos()[0], " ".join(value.split())))

    def handle_endtag(self, tag):
        # HTMLParser also delivers a closing event for <br/>.
        if tag != "br" and tag in self.boundaries:
            self.flush()


def signals(text, terms, year):
    yield from scan_text(text, terms)
    phrases = [term for term in terms if isinstance(term, SharingPhrase)]
    previous = ""
    prefix = ""
    for number, raw in enumerate(text.splitlines(), 1):
        line = normal(raw)
        if phrases:
            current = line.strip()
            if previous and current:
                pair = previous + " " + current
                if any(term.crosses(pair, len(previous)) for term in phrases):
                    yield number - 1, "private term"
            previous = current
        # OCR preserves printed line breaks. Check the two adjacent fragments
        # as one word, without joining separate paragraphs or changing the file.
        if prefix:
            tail = line.lstrip()
            if tail and tail[0].isalpha():
                word = prefix + tail.split(None, 1)[0]
                if any(term.search(word) for term in terms):
                    yield number - 1, "private term"
            prefix = ""
        if terms and raw.rstrip().endswith(HYPHENS):
            stem = normal(raw.rstrip()[:-1])
            if stem and stem[-1].isalpha():
                prefix = stem.rsplit(None, 1)[-1]
        if any(year - 110 <= int(re.search(r"\d{4}", m[0])[0]) <= year
               for pattern in (FULL_DATE, EXPORT_DATE) for m in pattern.finditer(line)):
            yield number, "possible recent full date"
        if any(year - 110 <= int(m[1]) <= year for m in BIRTH.finditer(line)):
            yield number, "possible recent birth"
        if ADDRESS.search(line):
            yield number, "possible street address"


def gedcom_signals(body, terms, year):
    """Scan reconstructed field values without joining unrelated records."""
    from . import gedcom
    try:
        nodes, _ = gedcom.read(body)
    except ValueError:
        yield "incomplete GEDCOM scan, review by hand"
        return
    labels = set()
    while nodes:
        node = nodes.pop()
        nodes.extend(node.kids)
        if node.value:
            labels.update(label for _, label in signals(node.value, terms, year))
    for label in sorted(labels):
        yield f"GEDCOM field: {label}"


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
    # Book output paths are user-selected. A saved export can also be renamed.
    suffix = path.suffix.lower()
    is_tree = suffix in (".ged", ".gedcom") or re.match(r"^\ufeff?0[ \t]+HEAD(?:\s|$)", text)
    if is_tree and re.search(r"(?:^|[\r\n])[ \t]*\d{1,3}[ \t]+CON[CT]\b", text):
        # Raw lines remain useful for location, but CONC can split even a surname.
        yield from gedcom_signals(body, terms, year)
    if suffix in (".htm", ".html") or re.match(r"^\ufeff?\s*<(?:!doctype\s+html|html)(?:\s|>)", text, re.I):
        found.update(signals(html.unescape(text), terms, year))
        parser = Blocks()
        try:
            parser.feed(text)
            parser.close()
        except (AssertionError, ValueError):
            yield "incomplete HTML scan, review by hand"
        if parser.private or (parser.book and parser.warning):
            yield "private book, rebuild without --include-living before sharing"
        for line, claim in parser.births:
            if any(year - 110 <= int(number) <= year for number in re.findall(r"(?<!\d)\d{4}(?!\d)", claim)):
                found.add((line, "possible recent birth"))
        parser.flush()
        for start, block in parser.blocks:
            found.update((start, label) for _, label in signals(block, terms, year))
    for number, label in sorted(found):
        yield f"line {number}: {label}"
