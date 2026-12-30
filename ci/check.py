"""English only: python3 ci/check.py [--images] [--no-history]

Fails when a file, a file name, a commit message or a tag is not in English, when a link inside the repository leads
nowhere, or when a picture has changed since somebody looked at it. Letters of other alphabets are found for certain.
A foreign language in plain Latin letters is found by its common words, so a short phrase can slip through.
"""
import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REVIEWED = "ci/reviewed-images.txt"
PICTURES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf"}
SKIP = {".git", "__pycache__", "build", "private"}
LANGUAGES = "ar|be|cs|de|es|fa|fr|he|hy|it|ja|ka|ko|nl|pl|pt|ru|tr|uk|zh"
LOCALIZED = re.compile(rf"(?:^|/)(?:i18n|locales?|translations?|{LANGUAGES})/|[._-](?:{LANGUAGES})(?:[-_][a-z]+)?\.(?:md|txt|html|json|csv|svg)$", re.I)
# Letters written as codes are data in programs. In a text or a JSON file they would hide a foreign text.
CODES = re.compile(r"\\u0[3-9a-f][0-9a-f]{2}|&#(?:x0?[4-6][0-9a-f]{2}|1[0-9]{3});", re.I)
# Keys of code hosts, clouds and payment services. None belongs here, not even an old one.
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(?:gh[pousr]_|github_pat_|[sr]k_(?:live|test)_|whsec_|AKIA|xox[abp]-|sk-(?:ant-|proj-)?)[A-Za-z0-9_-]{16,}")
COMMON = {
    "Spanish or Portuguese": "el los las del una uno que con por para pero como hijo hija su sus esta este muy tambien os das uma com nao filho filha",
    "Italian": "il lo gli della delle nel che non per una sono figlio figlia di da come anche questo questa",
    "French": "le les des une est dans pour avec pas sur qui que il elle fils fille du et mais cette",
    "German": "der die das und ist nicht mit von ein eine den dem auf fur sohn tochter war auch wird",
    "Russian in Latin letters": "i v na ne chto kak dlya iz eto ili no ego eyo ona oni byl byla syn doch gde kogda",
}
COMMON = {name: set(words.split()) for name, words in COMMON.items()}


def search_words(name, line):
    """In a module, names of places and records in other scripts are what the search compares: up to three words, never a sentence."""
    if re.match(r"evals/cases/[\w-]+\.json$", name):
        return True  # what an invented person says, in their own language: the thing that is tried
    if re.match(r"broots/modules/[\w-]+/[\w-]+\.(?:md|json|jsonl)$", name) and not name.endswith("broots-module.json"):
        return True  # original names, queries and spellings; the text around them is checked like any other
    return re.match(r"broots/modules/(?:[\w-]+|[\w-]+/broots-module)\.json$", name) and all(len(text.split()) <= 3 for text in re.findall(r'"([^"]*)"', line) if CODES.search(text))


def foreign(text):
    """Why a line is not English, or None."""
    for letter in text:
        if ord(letter) > 127 and (letter.isalpha() or letter.isdigit()):
            return f"a letter that English does not use (U+{ord(letter):04X})"
    words = re.findall(r"[a-z]+", text.lower())
    for name, common in COMMON.items():
        found = [word for word in words if word in common]
        if len(set(found)) >= 4 and len(found) * 4 >= len(words):
            return f"looks like {name}"
    return None


def git(*args):
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8")
    return done.stdout if done.returncode == 0 else ""


def files():
    listed = git("ls-files", "-z", "--cached", "--others", "--exclude-standard") if (ROOT / ".git").exists() else ""
    names = set(filter(None, listed.split("\0"))) or {
        path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*") if path.is_file() and not SKIP & set(path.relative_to(ROOT).parts)}
    return sorted(name for name in names if (ROOT / name).is_file())


def anchors(text):
    heads = re.findall(r"^#+ +(.+?)\s*$", re.sub(r"^```.*?^```", "", text, flags=re.M | re.S), re.M)
    return {re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", head.lower())) for head in heads}


def link_problem(name, target):
    """Links between files, also when they are written with the full GitHub address."""
    own = re.match(r"https://github\.com/n-kukushkin/broots/(?:blob|tree)/[^/]+/(.+)", target)
    if own:
        base, target = ROOT, own[1]
    elif re.match(r"[a-z][a-z+.-]*:", target, re.I):
        return None
    else:
        base = (ROOT / name).parent
    path, _, part = urllib.parse.unquote(target).partition("#")
    file = (base / path) if path else ROOT / name
    if not file.exists():
        return f"broken link: {target}"
    if part and file.suffix == ".md" and part not in anchors(file.read_text(encoding="utf-8")):
        return f"no such heading: {target}"
    return None


def digests():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in files() if Path(name).suffix.lower() in PICTURES}


def problems(history=True):
    found = []
    listed = (ROOT / REVIEWED).read_text(encoding="utf-8").split("\n") if (ROOT / REVIEWED).exists() else []
    reviewed = {tuple(line.split("  ", 1)) for line in listed if "  " in line}
    for name, digest in digests().items():
        if (digest, name) not in reviewed:
            found.append(f"{name}: look at this picture, is everything in English? Then run ci/check.py --images")
    for name in files():
        if foreign(name) or LOCALIZED.search(name):
            found.append(f"{name}: file name is not in English or marks a translated copy")
        if Path(name).suffix.lower() in PICTURES:
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            found.append(f"{name}: not a UTF-8 text")
            continue
        for number, line in enumerate(text.split("\n"), 1):
            reason = foreign(line) if name not in ("ci/check.py", "tests/test_check.py") else None  # they quote what they look for
            if not reason and not name.endswith(".py") and CODES.search(line) and name != "CONTRIBUTING.md" and not search_words(name, line):
                reason = "foreign letters written as codes"
            if reason:
                found.append(f"{name}:{number}: {reason}")
            if SECRET.search(line):
                found.append(f"{name}:{number}: looks like a key or a password")
        # Links inside the invented records and stories point to people and sources, not to files.
        if name.endswith(".md") and not re.match(r"examples/.+/(?:stories/|family\.md)|broots/guides/", name):
            plain = re.sub(r"^```.*?^```|`[^`\n]*`", "", text, flags=re.M | re.S)
            for target in re.findall(r"\]\(([^)\s]+)\)", plain):
                if problem := link_problem(name, target):
                    found.append(f"{name}: {problem}")
        if re.match(r"broots/guides/countries/(?!TEMPLATE)", name):
            found += [f"{name}: {problem}" for problem in country_problems(name, text)]
    if history:
        for entry in git("log", "--all", "--format=%h%x00%B%x01").split("\x01"):
            commit, _, message = entry.strip().partition("\0")
            if reason := next(filter(None, map(foreign, message.split("\n"))), None):
                found.append(f"message of commit {commit}: {reason}")
        for line in git("for-each-ref", "--format=%(refname:short) %(contents:subject)", "refs/tags", "refs/heads").split("\n"):
            if foreign(line):
                found.append(f"tag or branch {line.split(' ')[0]!a}: {foreign(line)}")
    return found


def private(history=True):
    """What broots privacy finds, without the pictures: those are on the list of reviewed ones."""
    command = [sys.executable, "-B", "-m", "broots", "privacy", "--generic-only", *([] if history else ["--no-history"])]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    lines = done.stdout.splitlines()
    if not lines or not lines[-1].startswith("checked "):
        return ["broots privacy did not finish: " + done.stderr.strip()[-300:]]
    return [line for line in lines[:-1] if not line.endswith("binary file, review by hand") and not theirs(line) and not official(line)]


def official(line):
    """The public address of an institution, in the one place made for it."""
    found = re.match(r"(?:history, blob (\w+)|(broots/modules/[\w-]+/offices\.json)( \(staged\))?):(\d+): (?:email address|phone number)$", line)
    if not found:
        return False
    text = git("cat-file", "blob", found[1]) if found[1] else git("show", f":{found[2]}") if found[3] else (ROOT / found[2]).read_text(encoding="utf-8")
    try:
        known = {one["address"] for one in json.loads(text)["channels"] if one["basis"].startswith("https://")}
    except (ValueError, KeyError, TypeError):
        return False
    given = re.fullmatch(r'\s*"address": "([^"]+)",?', text.split("\n")[int(found[4]) - 1])
    return bool(given) and given[1] in known


def theirs(line):
    """Address and time zone in the commits of others are their own choice. We guard them only for people who hide their address."""
    found = re.match(r"history, commit (\w+)(?::\d+)?: (?:time zone|email address)", line)
    me = git("config", "user.email").strip()
    return bool(found) and not (me.endswith("@users.noreply.github.com") and git("log", "-1", "--format=%ae", found[1]).strip() == me)


def country_problems(name, text):
    """A country guide without a date and a link for each source cannot be checked by the next person."""
    found = [] if re.search(r"^Checked: 20\d\d-\d\d-\d\d by \S+.* Tried on: \S+", text, re.M) else ["no line \"Checked: YEAR-MONTH-DAY by NAME. Tried on: ...\""]
    for part in ("Before you search", "Who recorded what", "Sources", "Common mistakes", "Not checked"):
        if f"\n## {part}\n" not in text:
            found.append(f"no part \"{part}\"")
    sources = re.split(r"^### +", text.partition("\n## Sources\n")[2].partition("\n## ")[0], flags=re.M)[1:]
    if not sources:
        found.append("no sources")
    for source in sources:
        for field in (r"link: https?://\S+", r"checked: 20\d\d-\d\d-\d\d", r"holds: \S+", r"access: \S+"):
            if not re.search(rf"^- {field}", source, re.M):
                found.append(f"source \"{source.splitlines()[0]}\" has no {field.split(':')[0]}")
    return found


def main():
    if "--images" in sys.argv:
        (ROOT / REVIEWED).write_text("".join(f"{digest}  {name}\n" for name, digest in digests().items()), encoding="utf-8")
        return 0
    history = "--no-history" not in sys.argv
    found = problems(history) + private(history)
    print("\n".join(found) if found else "English only, links, private data: no problems found")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
