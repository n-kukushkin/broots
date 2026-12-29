"""Describe an existing family archive without changing anything in it.

Reads a folder and reports file kinds, identical files, GEDCOM trees, names that
carry an archive reference or a year, names that say nothing, and whatever could
not be read. Nothing is written, moved or uploaded, and links are not followed.
"""
import argparse
import codecs
import hashlib
import json
import os
import re
import stat
import sys
import unicodedata
from collections import Counter, defaultdict

KINDS = {
    "family tree": ".ged .gedcom .gdz",
    "scan or photo": ".jpg .jpeg .png .tif .tiff .gif .bmp .heic .webp .svg",
    "PDF or DjVu": ".pdf .djvu .djv",
    "text": ".txt .md .doc .docx .rtf .odt .pages .htm .html",
    "table": ".csv .tsv .xls .xlsx .ods .numbers",
    "audio or video": ".mp3 .m4a .wav .ogg .opus .mp4 .mov .avi .mkv",
    "packed": ".zip .rar .7z .tar .gz",
}
KIND_OF = {ext: kind for kind, exts in KINDS.items() for ext in exts.split()}
SCANS = ("scan or photo", "PDF or DjVu")
SKIP_DIRS = {".git", ".svn", "node_modules", "__pycache__", "$RECYCLE.BIN", "System Volume Information"}
SKIP_FILES = {".DS_Store", "Thumbs.db", "desktop.ini", "Icon\r"}
CHUNK = 1 << 20
HEAD = 1 << 16
DATALESS = 0x40000000  # macOS: the file is in the cloud, reading it would download it

LETTER = r"[^\W\d_]"
CALL_NUMBER = [re.compile(p, re.I) for p in (
    # f. 900 op. 7 d. 31, f900_op7_d31, fond 900 opis 7 delo 31, in Cyrillic (as codes) and in Latin letters
    r"(?<!%s)(?:\u0444|\u0444\u043e\u043d\u0434)\.?[ _]*[\u0440p]?-?\d+[\u0430-\u044fa-z]?[ _,.;-]*(?:\u043e\u043f|\u043e\u043f\u0438\u0441\u044c|\u043e\u043f\u0438\u0441)\.?[ _]*\d+" % LETTER,
    r"(?<!%s)(?:fond|fund)\.?[ _]*[r\u0440]?-?\d+[ _,.;-]*(?:op|opis|opys|inventory)\.?[ _]*\d+" % LETTER,
    # GATO-900-7-31 and TsDIAK 901-8-4 in Cyrillic, RGADA 902-3-7: an archive abbreviation and three numbers
    r"(?<!%s)(?:[\u0410-\u042f\u0406\u0407\u0404]{0,4}(?:\u0410[\u0410-\u042f\u0406\u0407\u0404]{1,3}|\u0406\u0410\u041a?|\u0418\u0410\u041a?)|(?:GA|DA|TsGA|RGA|RGIA|TsDIA)[A-Z]{0,4})"
    r"[ _.-]*[\u0420R]?-?\d{1,5}[ _.]*-[ _.]*\d{1,4}[\u0430-\u044f]?[ _.]*-[ _.]*\d{1,6}" % LETTER,
)]
YEAR = re.compile(r"(?<!\d)(1[6-9]\d\d)(?!\d)")
# The Russian names, as codes: scan, photo, image, document, screenshot, untitled, new document, copy.
VAGUE = re.compile(
    r"^(?:(?:img|image|dsc|dscn|dscf|pict|pic|photo|scan|scanned|document|file|screenshot|screen shot|"
    r"whatsapp image|photo_|video|untitled|new|copy|\u0441\u043a\u0430\u043d|\u0444\u043e\u0442\u043e|\u0438\u0437\u043e\u0431\u0440\u0430\u0436\u0435\u043d\u0438\u0435|\u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442|\u0441\u043d\u0438\u043c\u043e\u043a \u044d\u043a\u0440\u0430\u043d\u0430|"
    r"\u0431\u0435\u0437 \u0438\u043c\u0435\u043d\u0438|\u0431\u0435\u0437 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044f|\u043d\u043e\u0432\u044b\u0439 \u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442|\u043a\u043e\u043f\u0438\u044f)[\s_.()\-]*[\d\s_.()\-]*(?:at[\d\s_.]*)?|[\d\s_.()\-]+)$", re.I)


def references(name):
    """Which clues a file name carries: ('call number',), ('year',), both or nothing."""
    name = unicodedata.normalize("NFC", name)
    stem = os.path.splitext(name)[0]
    found = []
    if any(p.search(stem) for p in CALL_NUMBER):
        found.append("call number")
    if YEAR.search(stem):
        found.append("year")
    return tuple(found)


def vague(name):
    stem = unicodedata.normalize("NFC", os.path.splitext(name)[0]).strip()
    return bool(VAGUE.match(stem)) and not references(name)


def walk(root, problems, skipped):
    """Yield (path, stat) for regular files, one folder at a time."""
    stack = [root]
    while stack:
        folder = stack.pop()
        try:
            if folder != root and os.path.isfile(os.path.join(folder, "pyvenv.cfg")):
                skipped["program environments"] += 1  # installed software, not part of an archive
                continue
            with os.scandir(folder) as entries:
                for entry in entries:
                    try:
                        info = entry.stat(follow_symlinks=False)
                    except OSError as error:
                        problems.append((entry.path, error.strerror or str(error)))
                        continue
                    if stat.S_ISLNK(info.st_mode):
                        skipped["links"] += 1
                    elif stat.S_ISDIR(info.st_mode):
                        if entry.name in SKIP_DIRS:
                            skipped["system folders"] += 1
                        else:
                            stack.append(entry.path)
                    elif stat.S_ISREG(info.st_mode) and entry.name not in SKIP_FILES:
                        yield entry.path, info
        except OSError as error:
            problems.append((folder, error.strerror or str(error)))


def digest(path, limit=None):
    value = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(CHUNK if limit is None else limit)
            if not block:
                break
            value.update(block)
            if limit is not None:
                break
    return value.hexdigest()


def identical(by_size, problems):
    """Groups of files with the same content. A file is read only if another has its size."""
    groups = []
    for size, paths in by_size.items():
        if size == 0 or len(paths) < 2:
            continue
        heads = defaultdict(list)
        for path in paths:
            try:
                heads[digest(path, HEAD)].append(path)
            except OSError as error:
                problems.append((path, error.strerror or str(error)))
        for same_head in heads.values():
            if len(same_head) < 2:
                continue
            full = defaultdict(list)
            for path in same_head:
                try:
                    full[digest(path) if size > HEAD else ""].append(path)
                except OSError as error:
                    problems.append((path, error.strerror or str(error)))
            groups.extend((size, sorted(same)) for same in full.values() if len(same) > 1)
    return sorted(groups, key=lambda g: (-g[0] * (len(g[1]) - 1), g[1]))


def gedcom_encoding(start):
    if start.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16"
    if start.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    try:
        codecs.getincrementaldecoder("utf-8")().decode(start)
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1251"


def read_gedcom(path):
    """Count people, families, source records and people with at least one source."""
    with open(path, "rb") as handle:
        start = handle.read(HEAD)
    count = Counter()
    record, sourced, header = None, False, False
    with open(path, encoding=gedcom_encoding(start), errors="replace") as handle:
        for line in handle:
            parts = line.split(None, 2)
            if len(parts) < 2 or not parts[0].isdigit():
                continue
            if parts[0] == "0":
                count["people with a source"] += record == "INDI" and sourced
                header = header or parts[1] == "HEAD"
                record = parts[2].split()[0] if len(parts) > 2 and parts[1].startswith("@") else None
                sourced = False
                if record == "INDI":
                    count["people"] += 1
                elif record == "FAM":
                    count["families"] += 1
                elif record == "SOUR":
                    count["source records"] += 1
            elif parts[1] == "SOUR":
                sourced = True
    count["people with a source"] += record == "INDI" and sourced
    if not header:
        raise ValueError("no GEDCOM header")
    return {key: count[key] for key in ("people", "families", "source records", "people with a source")}


def inventory(folder):
    root = os.path.abspath(os.path.expanduser(folder))
    if not os.path.isdir(root):
        raise ValueError(f"not a folder: {folder}")
    problems, skipped, kinds, sizes = [], Counter(), Counter(), Counter()
    by_size, trees = defaultdict(list), []
    clues, unclear, cloud, empty = Counter(), [], [], []
    for path, info in walk(root, problems, skipped):
        name = os.path.basename(path)
        kind = KIND_OF.get(os.path.splitext(name)[1].lower(), "other")
        kinds[kind] += 1
        sizes[kind] += info.st_size
        if kind in SCANS:
            found = references(name)
            clues["scans"] += 1
            clues.update(found)
            clues["no clue"] += not found
        if vague(name):
            unclear.append(path)
        if getattr(info, "st_flags", 0) & DATALESS:
            cloud.append(path)
            continue
        if info.st_size == 0:
            empty.append(path)
            continue
        by_size[info.st_size].append(path)
        if os.path.splitext(name)[1].lower() in (".ged", ".gedcom"):
            try:
                trees.append(dict(file=path, **read_gedcom(path)))
            except (OSError, ValueError, UnicodeError) as error:
                problems.append((path, str(error)))
    groups = identical(by_size, problems)

    def short(path):
        return os.path.relpath(path, root)

    return {
        "folder": root,
        "files": sum(kinds.values()),
        "bytes": sum(sizes.values()),
        "kinds": {k: {"files": n, "bytes": sizes[k]} for k, n in kinds.most_common()},
        "identical": [{"bytes": size, "files": [short(p) for p in paths]} for size, paths in groups],
        "trees": sorted((dict(t, file=short(t["file"])) for t in trees), key=lambda t: (-t["people"], t["file"])),
        "scan_names": {key: clues[key] for key in ("scans", "call number", "year", "no clue")},
        "vague_names": sorted(map(short, unclear)),
        "empty": sorted(map(short, empty)),
        "cloud_only": sorted(map(short, cloud)),
        "unreadable": sorted({(short(p), why) for p, why in problems}),
        "skipped": dict(skipped),
    }


def human(number):
    for unit in ("B", "KB", "MB", "GB"):
        if number < 1024:
            return f"{number:.0f} {unit}"
        number /= 1024
    return f"{number:.1f} TB"


def advice(report):
    """What to do first, most useful first. Advice only: nothing is done here."""
    steps = []
    if report["unreadable"] or report["cloud_only"]:
        steps.append("Make every file readable and downloaded, then run the inventory again.")
    if report["empty"]:
        steps.append("Empty files hold nothing, and scans or letters among them may be damaged copies. Look for good ones "
                     "on the drive or device they were copied from, before you erase it.")
    trees = report["trees"]
    if not trees:
        steps.append("No family tree was found. Export a GEDCOM from your tree program, "
                     "or write down what you know about your parents and grandparents.")
    else:
        if len(trees) > 1:
            steps.append(f"There are {len(trees)} tree files. Decide which one is current before editing any of them.")
        top = trees[0]
        if top["people"] and top["people with a source"] < top["people"]:
            steps.append(f"In the largest tree {top['people'] - top['people with a source']} of {top['people']} people "
                         "have no source. Start with your direct ancestors.")
    if report["identical"]:
        steps.append("Look through identical files. Keep them until you know which copy your notes point to.")
    if report["scan_names"]["no clue"]:
        steps.append("Record where unnamed scans came from while someone still remembers. Do not rename them in bulk.")
    return steps or ["Nothing urgent stands out. Start from the question you most want answered."]


def render(report, examples=5):
    lines = [f"Archive: {report['folder']}",
             f"{report['files']} files, {human(report['bytes'])}. Nothing was changed.", "", "Kinds"]
    lines += [f"  {kind}: {v['files']} ({human(v['bytes'])})" for kind, v in report["kinds"].items()]

    lines += ["", "Family trees"]
    for tree in report["trees"][:examples]:
        lines.append(f"  {tree['file']}: {tree['people']} people, {tree['people with a source']} with a source, "
                     f"{tree['source records']} source records")
    if not report["trees"]:
        lines.append("  none found")
    elif len(report["trees"]) > examples:
        lines.append(f"  and {len(report['trees']) - examples} more")

    groups = report["identical"]
    extra = sum(g["bytes"] * (len(g["files"]) - 1) for g in groups)
    lines += ["", f"Identical files: {len(groups)} groups, {human(extra)} in extra copies"]
    lines += [f"  {len(g['files'])} x {human(g['bytes'])}: {g['files'][0]} = {g['files'][1]}" for g in groups[:examples]]

    scans = report["scan_names"]
    lines += ["", f"Scan names: {scans['scans']} scans; {scans['call number']} with an archive call number, "
                  f"{scans['year']} with a year, {scans['no clue']} with neither"]
    for title, key in (("Names that say nothing", "vague_names"), ("Empty files", "empty"),
                       ("In the cloud only, not read", "cloud_only")):
        if report[key]:
            # Every empty file is named: each one may be a lost copy that has to be found again.
            shown = report[key] if key == "empty" else report[key][:examples]
            lines += ["", f"{title}: {len(report[key])}"] + [f"  {path}" for path in shown]
    if report["unreadable"]:
        lines += ["", f"Could not read: {len(report['unreadable'])}"]
        lines += [f"  {path}: {why}" for path, why in report["unreadable"][:examples]]
    if report["skipped"]:
        lines += ["", "Not entered: " + ", ".join(f"{n} {what}" for what, n in sorted(report["skipped"].items()))]
    lines += ["", "Where to start"] + [f"  {n}. {step}" for n, step in enumerate(advice(report), 1)]
    lines += ["", "Names are only clues: a call number or a year in a name does not say what the file shows."]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots inventory", description=__doc__)
    parser.add_argument("folder", help="folder with your archive; it is only read")
    parser.add_argument("--json", action="store_true", help="full lists for a program or an agent")
    args = parser.parse_args(argv)
    try:
        report = inventory(args.folder)
    except (OSError, ValueError) as error:
        print(f"broots inventory: {error}", file=sys.stderr)
        return 2
    text = json.dumps(dict(report, advice=advice(report)), ensure_ascii=False, indent=1) if args.json else render(report)
    # A file name may hold bytes the console cannot print.
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, "replace").decode(encoding))
    return 0


if __name__ == "__main__":
    sys.exit(main())
