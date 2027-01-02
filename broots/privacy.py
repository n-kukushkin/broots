"""Look for words from your private list, and common personal details, before a repository is published.

The list (surnames, villages, call numbers) lives in a file OUTSIDE the
repository, one word stem per line; "re:" starts a regular expression.
BROOTS_PRIVATE_TERMS points to it. The check covers the staged content, the
files on disk, file names and the history: earlier contents, authors, messages
and time zones. Matches are not printed. A clean result means only that nothing
from the list was found.
"""
import argparse
import os
import re
import subprocess
import sys
import unicodedata
import urllib.parse
from pathlib import Path

GENERIC = {
    "email address": re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,}"),
    "home directory path": re.compile(r"(?:/Users/|/home/|[A-Z]:\\Users\\)(?!runner\b|<)[\w.-]+"),
    "phone number": re.compile(r"(?<![\w.])(?:\+(?!\d{4}-\d\d(?:-\d\d)?(?![\d-]))\d[\d\s()-]{8,}\d|8[\s(-]+\d{3}[\s)-]+\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d))"),
}
ALLOWED_EMAIL = re.compile(r"(?:noreply@anthropic\.com|git@github\.com|[^@]+@users\.noreply\.github\.com"
                           r"|[^@]+@(?:[\w-]+\.)*example\.(?:com|org|net))\Z", re.I)
TIME_ZONE = re.compile(r"^(?:(?:author|committer|tagger) .*|Date: .*) (?!\+0000)[+-]\d{4}\r?$", re.M)


FULL_DATE = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?[\s.,/-]+(?:of )?[^\W\d_]{3,}[\s.,/-]+\d{4}\b|\b[^\W\d_]{3,}[\s.,/-]+\d{1,2}(?:st|nd|rd|th)?[\s.,/-]+\d{4}\b"
                       r"|\b\d{4}[\s.,/-]+(?:[^\W\d_]{3,}|\d{1,2})[\s.,/-]+\d{1,2}\b|\b\d{1,2}[\s./-]+\d{1,2}[\s./-]+\d{4}\b", re.I)


class PrivacyError(Exception):
    pass


def normal(text):
    """Undo what hides a word: escapes, decomposed letters, stress marks, invisible characters, yo for ye."""
    if "\\u" in text:
        text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), text)
    if "%" in text:
        text = urllib.parse.unquote(text, errors="replace")
    text = re.sub("[\u0300-\u036f\u00ad\u200b-\u200d\u2060\ufeff]", "", unicodedata.normalize("NFC", text))
    # Russian yo and ye
    return text.replace("\u0451", "\u0435").replace("\u0401", "\u0415")


class SharingPhrase:
    """Only literal phrases can cross a line in a sharing check."""

    def __init__(self, pattern):
        self.search = re.compile(pattern, re.I).search
        # Overlapping starts matter if a word is repeated at the fold.
        self.starts = re.compile(f"(?=({pattern}))", re.I)

    def crosses(self, pair, boundary):
        return any(m.start(1) < boundary < m.end(1) for m in self.starts.finditer(pair))


def load_terms(path, *, sharing=False):
    lines = [line.strip() for line in Path(path).read_text(encoding="utf-8-sig").splitlines()]
    terms = [line for line in lines if line and not line.startswith("#")]
    if not terms:
        raise PrivacyError("the private term list is empty")
    # A letter before the stem means another word. A digit or underscore does not: 1868_Surname.jpg
    def pattern(term):
        if term.startswith("re:"):
            return normal(term[3:])
        literal = normal(term)
        escaped = r"\s+".join(map(re.escape, re.split(r"\s+", literal))) if sharing else re.escape(literal)
        return r"(?<![^\W\d_])" + escaped

    def compile_term(term):
        expression = pattern(term)
        if sharing and not term.startswith("re:") and re.search(r"\s", normal(term)):
            return SharingPhrase(expression)
        return re.compile(expression, re.I)

    return [compile_term(term) for term in terms]


def masked(name, terms):
    """File names appear in the report, so private words in them are hidden."""
    name = normal(name)
    for term in terms:
        name = re.sub(f"(?:{term.pattern})" + r"[^\W_]*", "***", name, flags=re.I)
    return name


def scan_text(text, terms):
    for number, line in enumerate(text.splitlines(), 1):
        line = normal(line)
        for label, pattern in GENERIC.items():
            if any(label != "email address" or not ALLOWED_EMAIL.match(m.group()) for m in pattern.finditer(line)):
                yield number, label
        # In JSON the letter of an escaped line break stands right before the next word.
        parts = re.sub(r"\\[nrt]", " ", line)
        if any(term.search(line) or term.search(parts) for term in terms):
            yield number, "private term"


def scan_name(name, terms):
    name = normal(name)
    return ["private term in the file or folder name"] if any(term.search(name) for term in terms) else []


def scan_bytes(where, body, terms, zones=False):
    try:
        text = body.decode("utf-8")
        if "\0" in text:
            raise ValueError
    except ValueError:
        # A binary cannot be checked, so it needs a decision by a person.
        yield f"{where}: binary file, review by hand"
        return
    for number, label in scan_text(text, terms):
        yield f"{where}:{number}: {label}"
    if zones and TIME_ZONE.search(text):
        yield f"{where}: time zone other than +0000"


def git(root, *args, data=None):
    result = subprocess.run(["git", "-C", str(root), *args], input=data, capture_output=True)
    if result.returncode:
        raise PrivacyError(f"git {args[0]}: {os.fsdecode(result.stderr).strip()[:200]}")
    return result.stdout


def read_objects(root, ids):
    """Yield (id, kind, content) for git objects."""
    out, position = git(root, "cat-file", "--batch", data="".join(i + "\n" for i in ids).encode()), 0
    for _ in ids:
        end = out.index(b"\n", position)
        name, kind, size = out[position:end].decode().split()
        position = end + 1
        yield name, kind, out[position:position + int(size)]
        position += int(size) + 1


def on_disk(path):
    return os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()


def scan_repository(root, terms, history=True):
    """Return (number of things checked, findings)."""
    root, findings, checked = Path(root), [], 0
    staged = {}
    for item in git(root, "ls-files", "-s", "-z").split(b"\0"):
        if item:
            meta, name = item.split(b"\t", 1)
            mode, blob, _ = meta.decode().split()
            if mode == "160000":
                findings.append(f"{masked(os.fsdecode(name), terms)}: submodule, not checked")
            else:
                staged[os.fsdecode(name)] = blob
    blobs = {name: body for name, _, body in read_objects(root, sorted(set(staged.values())))}
    untracked = [os.fsdecode(n) for n in git(root, "ls-files", "-z", "--others", "--exclude-standard").split(b"\0") if n]
    for name in sorted(set(staged) | set(untracked)):
        shown, checked = masked(name, terms), checked + 1
        findings += [f"{shown}: {label}" for label in scan_name(name, terms)]
        body = blobs[staged[name]] if name in staged else None
        if body is not None:
            findings += scan_bytes(shown + (" (staged)"), body, terms)
        path = root / name
        if (path.is_file() or path.is_symlink()) and on_disk(path) != body:
            findings += scan_bytes(shown, on_disk(path), terms)
    if history:
        seen = set(staged.values())
        ids = [line.split(b" ", 1)[0].decode() for line in git(root, "rev-list", "--all", "--objects").splitlines()]
        for name, kind, body in read_objects(root, [i for i in dict.fromkeys(ids) if i not in seen]):
            if kind != "tree":
                checked += 1
                findings += scan_bytes(f"history, {kind} {name[:12]}", body, terms, zones=kind != "blob")
        names = {os.fsdecode(n).strip("\n") for n in git(root, "log", "--all", "-m", "--root", "--name-only", "-z", "--format=").split(b"\0")}
        refs = os.fsdecode(git(root, "for-each-ref", "--format=%(refname)")).splitlines()
        for name in sorted((names - set(staged)) | set(refs)):
            findings += [f"history, {masked(name, terms)}: {label}" for label in scan_name(name, terms)]
    return checked, findings


def below(path):
    """The file itself, or every file of a folder, also those git ignores. Folders behind links are not entered."""
    if not path.is_dir():
        return [path]
    found = []
    for folder, inner, names in os.walk(path):
        inner[:] = [name for name in inner if name != ".git"]
        found += [Path(folder) / name for name in names + [one for one in inner if (Path(folder) / one).is_symlink()]]
    return sorted(found)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots privacy", description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", help="files or folders to check, with or without git; default: the whole git repository")
    parser.add_argument("--root", default=".", help="any folder of the repository")
    parser.add_argument("--terms", default=os.environ.get("BROOTS_PRIVATE_TERMS"))
    parser.add_argument("--generic-only", action="store_true", help="for public CI, where no private list exists")
    parser.add_argument("--no-history", action="store_true", help="skip earlier commits, authors and messages")
    parser.add_argument("--sharing", action="store_true", help="review individual family texts or HTML exports before sharing")
    parser.add_argument("--family", type=Path, help="with --sharing, also check names from local records, tables and imported trees")
    args = parser.parse_args(argv)
    if args.family and (not args.sharing or args.generic_only):
        print("error: --family requires --sharing without --generic-only", file=sys.stderr)
        return 2
    if args.sharing and not args.paths:
        print("error: --sharing needs individual files", file=sys.stderr)
        return 2
    if not args.terms and not args.generic_only and not args.family:
        print("error: set BROOTS_PRIVATE_TERMS or pass --terms (or --generic-only)", file=sys.stderr)
        return 2
    try:
        terms = load_terms(args.terms, sharing=args.sharing) if args.terms else []
        if args.sharing:
            from .sharing import FamilyNames, review
            if args.family:
                terms.append(FamilyNames(args.family.expanduser()))
            checked, findings = len(args.paths), []
            for index, name in enumerate(args.paths, 1):
                path = Path(name)
                if args.terms and path.samefile(args.terms):
                    raise PrivacyError("private list included")
                findings.extend(f"item {index}: {label}" for label in review(path, terms))
        elif args.paths:
            files = [path for name in args.paths for path in below(Path(name))]
            if args.terms and Path(args.terms).resolve() in [path.resolve() for path in files]:
                raise PrivacyError("the private term list is among the files; move it out")
            checked, findings = len(files), []
            for path in files:
                shown = masked(str(path), terms)
                findings += [f"{shown}: {label}" for label in scan_name(path.name, terms)]
                findings += scan_bytes(shown, on_disk(path), terms, zones=True)
        else:
            root = Path(os.fsdecode(git(args.root, "rev-parse", "--show-toplevel")).rstrip("\n")).resolve()
            if args.terms and root in Path(args.terms).resolve().parents:
                raise PrivacyError("the private term list is inside the repository; move it out")
            checked, findings = scan_repository(root, terms, not args.no_history)
        if not checked:
            raise PrivacyError("no file was checked. Git may ignore them all, as in a family folder: name the files or the folder")
    except (OSError, ValueError, re.error, PrivacyError) as error:
        if args.sharing:
            print("error: check the private list and input files, review incomplete", file=sys.stderr)
            return 2
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("\n".join(findings + [f"checked {checked} items, {len(findings)} findings"]))
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
