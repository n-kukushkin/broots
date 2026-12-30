"""Find where a word already stands in the texts you have, changing nothing.

A new surname or place: run it with every spelling you know, and read the old
notes and tables that mention it. A value that turned out wrong: add --withdrawn
to list every place that still repeats it. A common name: --near shows only the
places where one of these words stands close by, and counts the others.
"""
import argparse
import csv
import html
import io
import json
import os
import re
import sys
import unicodedata
import zipfile
import zlib
from collections import Counter

from .inventory import DATALESS, walk
from .textio import decode

PLAIN = {".txt", ".md", ".json", ".jsonl"}
TABLES = {".csv": ",", ".tsv": "\t"}
TREES = {".ged", ".gedcom"}
MARKUP = {".html", ".htm", ".svg", ".xml"}
LIMIT = 20 * 1024 * 1024
AROUND = 3  # so many lines before and after a match are near, within one paragraph
# Russian yo and letters dropped in 1918, then a soft hyphen and stress marks.
OLD_LETTERS = str.maketrans({"\u0451": "\u0435", "\u0463": "\u0435", "\u0456": "\u0438", "\u0473": "\u0444", "\u0475": "\u0438", "\u00ad": None,
                             "\u0300": None, "\u0301": None})
INLINE = re.compile(r"</?(?:\w+:)?(?:a|b|i|u|s|em|strong|span|font|small|big|sub|sup|mark|tspan)(?:\s[^>]*)?/?>", re.I)
DOCX_PARTS = re.compile(r"word/(?:document|footnotes|endnotes|comments|header\d*|footer\d*)\.xml")
# The Russian words, as codes: withdrawn, disproved, replaced, wrong, mistaken.
MARKED = re.compile(r"withdrawn|disproved|superseded|contradicted|rejected|(?<![^\W\d_])(?:\u0441\u043d\u044f\u0442|\u043e\u043f\u0440\u043e\u0432\u0435\u0440\u0433\u043d\u0443\u0442|"
                    r"\u0437\u0430\u043c\u0435\u043d\u0435\u043d|\u043d\u0435\u0432\u0435\u0440\u043d|\u043e\u0448\u0438\u0431\u043e\u0447\u043d)", re.I)


def plain(text):
    """One spelling for comparison: case, yo, pre-reform letters, stress marks."""
    text = unicodedata.normalize("NFC", text).casefold().translate(OLD_LETTERS)
    # a hard sign at the end of a word, as before 1918
    return re.sub(r"\u044a(?![^\W\d_])", "", text)


def pattern(word, whole):
    """A word matches where it starts; its ending is free unless the whole value is asked for."""
    word = plain(word).strip()
    if len(word) < 2:
        raise ValueError("a word of at least two characters is needed")
    before = r"(?<!\d)" if word[0].isdigit() else r"(?<![^\W\d_])"
    after = r"(?!\d)" if word[-1].isdigit() else r"(?![^\W\d_])" if whole else ""
    return re.compile(before + r"\s+".join(map(re.escape, word.split())) + after)


def untag(text):
    """Drop markup but keep the line numbers."""
    text = INLINE.sub(lambda m: "\n" * m[0].count("\n"), text)  # a word may be partly bold
    return html.unescape(re.sub(r"<[^>]*>", lambda m: "\n" * m[0].count("\n") or " ", text))


def docx(path):
    with zipfile.ZipFile(path) as packed:
        packed.getinfo("word/document.xml")
        parts = sorted((one for one in packed.infolist() if DOCX_PARTS.fullmatch(one.filename)),
                       key=lambda one: (one.filename != "word/document.xml", one.filename))
        if sum(one.file_size for one in parts) > LIMIT:
            raise ValueError("too large")
        xml = "\n".join(packed.read(one).decode("utf-8", "replace") for one in parts)
    return html.unescape(re.sub(r"<[^>]*>", "", re.sub(r"</w:p>|<w:br/>", "\n", re.sub(r"<w:tab/>", " ", xml))))


def lines_of(text):
    """(line number, place, line, context that may carry a 'withdrawn' mark)."""
    return [(number, "", line, line) for number, line in enumerate(text.split("\n"), 1)]


def table_cells(text, delimiter):
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    header, cells, start = None, [], 1
    for row in reader:
        if header is None:
            header = row
        context = " ".join(row)
        for index, value in enumerate(row):
            column = header[index] if index < len(header) else str(index + 1)
            key = row[0] if row[0] and row[0] != value else ""
            for line in value.split("\n"):
                cells.append((start, f"{key} {column}".strip(), line, context))
        start = reader.line_num + 1
    return cells


def tree_lines(text):
    record, out = "", []
    for number, line in enumerate(text.split("\n"), 1):
        more = re.match(r"\s*\d+ CONC ?(.*)", line)
        if more and out:  # a long value continues, often in the middle of a word
            start, place, value, _ = out[-1]
            out[-1] = (start, place, value + more[1], value + more[1])
            continue
        parts = line.split(None, 2)
        if len(parts) > 2 and parts[1] == "NAME":
            line = line.replace("/", "")
        if parts and parts[0] == "0":
            record = parts[1] if len(parts) > 2 else ""
        out.append((number, record, line, line))
    return out


def read(path, extension):
    if extension == ".docx":
        return lines_of(docx(path))
    with open(path, "rb") as handle:
        text = decode(handle.read()).replace("\r\n", "\n").replace("\r", "\n")
    if extension in TABLES:
        return table_cells(text, TABLES[extension])
    if extension in TREES:
        return tree_lines(text)
    if extension in (".json", ".jsonl"):
        text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), text)
    return lines_of(untag(text) if extension in MARKUP else text)


def surroundings(rows, index, extension):
    """What stands near a line: in a table the whole row, in a tree the whole record, elsewhere its paragraph, a few lines each way."""
    _, place, line, context = rows[index]
    if extension in TABLES:
        return plain(context)
    low = high = index
    if extension in TREES:
        while low and rows[low - 1][1] == place:
            low -= 1
        while high + 1 < len(rows) and rows[high + 1][1] == place:
            high += 1
    elif line.strip():
        while low and index - low < AROUND and rows[low - 1][2].strip():
            low -= 1
        while high + 1 < len(rows) and high - index < AROUND and rows[high + 1][2].strip():
            high += 1
    text = plain("\n".join(row[2] for row in rows[low:high + 1]))
    return text + "\n" + re.sub(r"(?<=[^\W\d_])-\s*\n\s*(?=[^\W\d_])", "", text)  # also a word carried over to the next line


def matches(rows, patterns, table=False):
    """(index of the row, number, place, text, context) of rows where a pattern starts, including a word or phrase carried over to the next line."""
    for index, (number, place, line, context) in enumerate(rows):
        here = plain(line).strip()
        after = rows[index + 1] if index + 1 < len(rows) else None
        joined = here
        if after and after[1] == place and not (table and after[0] != number):  # the same column of the next row of a table is another record
            following = plain(after[2]).strip()
            if re.search(r"[^\W\d_]-$", here) and re.match(r"[^\W\d_]", following):
                joined = here[:-1] + following
            else:
                joined = here + " " + following
        for one in patterns:
            found = one.search(joined)
            if found and found.start() < len(here):
                text = " ".join(line.split())
                if found.end() > len(here):
                    text += " / " + " ".join(after[2].split())
                # A long line is cut around the match; folded spelling shifts positions only slightly.
                if len(text) > 160:
                    start = max(0, found.start() - 60)
                    text = ("..." if start else "") + text[start:start + 154] + ("..." if start + 154 < len(text) else "")
                yield index, number, place, text, context
                break


def revisit(folder, words, withdrawn=False, near=()):
    root = os.path.abspath(os.path.expanduser(folder))
    if not os.path.isdir(root):
        raise ValueError(f"not a folder: {folder}")
    patterns = [pattern(word, withdrawn) for word in words]
    beside = [pattern(word, False) for word in near]
    problems, skipped, unsearched = [], Counter(), []
    hits, marked, alone, searched = [], [], [], 0
    for path, info in sorted(walk(root, problems, skipped)):
        name = os.path.relpath(path, root)
        if any(part.startswith(".") for part in name.split(os.sep)):
            skipped["hidden files"] += 1
            continue
        extension = os.path.splitext(name)[1].lower()
        if extension not in PLAIN | MARKUP | TREES | set(TABLES) | {".docx"}:
            unsearched.append((name, "not a text"))
        elif getattr(info, "st_flags", 0) & DATALESS:
            unsearched.append((name, "in the cloud only"))
        elif info.st_size > LIMIT:
            unsearched.append((name, "too large"))
        else:
            try:
                rows = read(path, extension)
            except (OSError, ValueError, KeyError, csv.Error, zipfile.BadZipFile, zlib.error, RuntimeError) as error:
                unsearched.append((name, str(error)))
                continue
            searched += 1
            for index, number, place, text, context in matches(rows, patterns, extension in TABLES):
                hit = {"file": name, "line": number, "place": place, "text": text}
                if beside:
                    around = surroundings(rows, index, extension)
                    if not any(one.search(around) for one in beside):
                        alone.append(hit)
                        continue
                (marked if withdrawn and MARKED.search(plain(context)) else hits).append(hit)
    unsearched += [(os.path.relpath(path, root), why) for path, why in problems]
    return {"folder": root, "words": list(words), "near": list(near), "withdrawn": withdrawn, "texts_searched": searched,
            "found": hits, "already_marked": marked, "none_near": alone,
            "skipped": dict(skipped), "not_searched": [{"file": name, "why": why} for name, why in sorted(unsearched)]}


def render(report, examples=10):
    def show(hit):
        place = f" [{hit['place']}]" if hit["place"] else ""
        return f"  {hit['file']}:{hit['line']}{place}  {hit['text']}"

    title = "Still repeats the withdrawn value" if report["withdrawn"] else "Found"
    lines = [f"Folder: {report['folder']}",
             f"Looked for: {', '.join(report['words'])}. {report['texts_searched']} texts searched. "
             "Nothing was changed.", "", f"{title}: {len(report['found'])}"]
    lines += [show(hit) for hit in report["found"]]
    if report["already_marked"]:
        lines += ["", f"Lines that already say it was withdrawn: {len(report['already_marked'])}"]
        lines += [show(hit) for hit in report["already_marked"]]
    if report["none_near"]:
        lines += ["", f"Left out, because none of these stands near: {', '.join(report['near'])}: {len(report['none_near'])} "
                      f"in {len({hit['file'] for hit in report['none_near']})} texts (--json lists them)"]
    missed = report["not_searched"]
    if missed:
        lines += ["", f"Not searched: {len(missed)}"]
        lines += [f"  {one['file']}: {one['why']}" for one in missed[:examples]]
        if len(missed) > examples:
            lines.append(f"  and {len(missed) - examples} more (--json lists all)")
    if report["skipped"]:
        lines += ["", "Skipped: " + ", ".join(f"{count} {what}" for what, count in sorted(report["skipped"].items()))]
    lines += ["", "A match is only a lead: check that it is the same person or place.",
              "No match says nothing about scans, photographs, PDF files or other spellings."]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots revisit", description=__doc__)
    parser.add_argument("folder", help="archive or case folder; it is only read")
    parser.add_argument("words", nargs="+", metavar="word",
                        help="a surname or place stem, one argument for each spelling; quote a phrase")
    parser.add_argument("--withdrawn", action="store_true",
                        help="the word is a value that proved wrong: match it whole and set marked lines apart")
    parser.add_argument("--near", action="append", default=[], metavar="WORD",
                        help="only where this word, beginning of a word or year stands close by: in the same paragraph, table row or record of a tree. "
                             "Repeat it for each word; one of them is enough")
    parser.add_argument("--json", action="store_true", help="full lists for a program or an agent")
    args = parser.parse_args(argv)
    try:
        report = revisit(args.folder, args.words, args.withdrawn, args.near)
    except (OSError, ValueError) as error:
        print(f"broots revisit: {error}", file=sys.stderr)
        return 2
    text = json.dumps(report, ensure_ascii=False, indent=1) if args.json else render(report)
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, "replace").decode(encoding))
    return 0


if __name__ == "__main__":
    sys.exit(main())
