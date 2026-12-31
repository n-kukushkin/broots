"""Read and write GEDCOM, the exchange format of family tree programs, without losing anything.

Knows the grammar of the lines, not the meaning of the tags: a tag that no
standard has survives like any other. Versions 5.5.1 and 7, UTF-8 and UTF-16.
Real programs cut a letter in two between lines and leave line breaks inside a
note. Both are healed and counted, never dropped in silence.
"""
import codecs
import re
from collections import Counter

LINE = re.compile(r"\s*(\d{1,3})\s+(?:(@[^@\s\udc80-\udcff]+@)\s+)?(\w+)(?: (.*))?", re.S)
CUT = 200  # letters in one line of 5.5.1, which allows 255 including the tag
DEEPEST = 99


class Node:
    """One statement: tag, value, what stands below it, and the number of a record."""

    __slots__ = ("tag", "value", "kids", "xref")

    def __init__(self, tag, value="", kids=None, xref=""):
        self.tag, self.value, self.kids, self.xref = tag, value, [] if kids is None else kids, xref

    def first(self, tag):
        return next((kid for kid in self.kids if kid.tag == tag), None)

    def get(self, tag):
        found = self.first(tag)
        return found.value if found else ""

    def pack(self):
        return [self.tag, self.value, [kid.pack() for kid in self.kids]]

    @classmethod
    def unpack(cls, row):
        return cls(row[0], row[1], [cls.unpack(kid) for kid in row[2]])


def text_of(data):
    """Letters of the file. Bytes that make no letter are kept apart, to be joined with those of the next line."""
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16")
    declared = re.search(rb"(?m)^[ \t]*1[ \t]+CHAR[ \t]+([^\r\n]+)", data[:4000].replace(b"\r", b"\n"))
    name = declared[1].strip().upper().decode("ascii", "replace") if declared else ""
    if name not in ("", "UTF-8", "UTF8", "UNICODE", "ASCII", "US-ASCII"):
        raise ValueError(f"the file says it is written in {name}. Export it again as UTF-8; nothing was read")
    return data.decode("utf-8-sig", "surrogateescape")


def read(data):
    """(records, Counter of what had to be healed)"""
    root, healed = Node(""), Counter()
    path, last = [(-1, root)], None
    for raw in re.split(r"\r\n|\n|\r", text_of(data)):
        if not raw.strip():
            healed["empty lines"] += bool(raw)
            continue
        found = LINE.fullmatch(raw)
        level = int(found[1]) if found else 0
        joins = found and found[3] in ("CONC", "CONT")
        if not found or level > DEEPEST or level > path[-1][0] + 1 and not joins or joins and (last is None or not level):
            if last is None:
                raise ValueError("this is not a GEDCOM file: it does not begin with \"0 HEAD\"")
            healed["lines without a level, kept as part of the text above them"] += 1
            last.value += "\n" + raw
            continue
        while path[-1][0] >= level:
            path.pop()
        if joins:
            last = path[-1][1]
            last.value += ("\n" if found[3] == "CONT" else "") + (found[4] or "")
            continue
        last = Node(found[3], found[4] or "", xref=found[2] or "")
        path[-1][1].kids.append(last)
        path.append((level, last))
    if not root.kids or root.kids[0].tag != "HEAD":
        raise ValueError("this is not a GEDCOM file: it does not begin with \"0 HEAD\"")
    queue = [root]
    while queue:
        node = queue.pop()
        queue += node.kids
        try:
            node.value.encode("utf-8")
        except UnicodeEncodeError:
            body = node.value.encode("utf-8", "surrogateescape")
            node.value = body.decode("utf-8", "replace")
            broken = "\ufffd" in node.value and "\ufffd".encode() not in body
            healed["texts with a letter that is lost in the file" if broken else "texts with a letter cut in two, joined"] += 1
    numbers = Counter(node.xref for node in root.kids if node.xref)
    twice = [number for number, times in numbers.items() if times > 1]
    if twice:
        raise ValueError(f"the file uses one number for two records: {', '.join(twice[:5])}")
    return root.kids, +healed


def version(records):
    head = records[0].first("GEDC") if records else None
    return head.get("VERS") if head else ""


def write(records):
    """The records as a clean file in UTF-8. Version 7 has no CONC: there a line may have any length."""
    if records and records[0].tag == "HEAD" and records[0].first("CHAR"):  # it names the letters of the file it came from
        head = records[0]
        records = [Node("HEAD", head.value, [Node("CHAR", "UTF-8", kid.kids) if kid.tag == "CHAR" else kid for kid in head.kids]), *records[1:]]
    out, cuts = [], not version(records).startswith("7")
    queue = [(record, 0) for record in reversed(records)]
    while queue:
        node, level = queue.pop()
        start = f"{level} {node.xref + ' ' if node.xref else ''}{node.tag}"
        for number, part in enumerate(node.value.split("\n")):
            if number:
                start = f"{level + 1} CONT"
            while cuts and len(part) > CUT:
                # Many programs drop a space at the edge of a line, so none may stand there; "@@" stays whole.
                at = next((i for i in range(CUT, 1, -1) if not (part[i - 1] + part[i]).count(" ") and part[i - 1:i + 1] != "@@"), CUT)
                out.append(f"{start} {part[:at]}")
                start, part = f"{level + 1} CONC", part[at:]
            out.append(f"{start} {part}" if part else start)
        queue += [(kid, level + 1) for kid in reversed(node.kids)]
    return ("\n".join(out) + "\n").encode("utf-8")
