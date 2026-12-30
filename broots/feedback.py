"""Feedback about broots from a conversation: a text without the family, shown in full, and sent only as it was shown and only after a yes.

Nothing is collected or sent by itself. "status" says whether the person may be asked, "check" reads a draft and shows what would be sent,
"send" passes exactly that text to GitHub with the account the person has here, or prints a link that opens the filled form in the browser.
"""
import argparse
import csv
import datetime
import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path

from . import __version__, textio
from .evidence import clean
from .family import Record
from .privacy import scan_text

REPOSITORY = "n-kukushkin/broots"
# Not platform.system(): on Windows old versions of Python start another program to answer it.
SYSTEMS = {"darwin": "macOS", "win32": "Windows", "linux": "Linux"}
STATE = Path(".broots") / "feedback.json"
# kind of draft -> (form on GitHub, its fields: name of the field, heading, must be there)
KINDS = {"problem": ("1-problem.yml", [("happened", "What happened", True), ("repeat", "How to repeat it", True), ("expected", "Expected", True), ("versions", "Versions", True)]),
         "idea": ("2-idea.yml", [("goal", "Goal", True), ("today", "Today", True), ("proposal", "Proposal", False)])}
# One Latin spelling for Russian letters, a rough one: enough to notice a surname of the family in an English text.
LATIN = dict(zip("\u0430\u0431\u0432\u0433\u0434\u0435\u0451\u0436\u0437\u0438\u0439\u043a\u043b\u043c\u043d\u043e\u043f\u0440\u0441\u0442\u0443\u0444\u0445\u0446\u0447\u0448\u0449\u044a\u044b\u044c\u044d\u044e\u044f",
                 "a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch - y - e yu ya".split()))
SAME = (("iy", "y"), ("yy", "y"), ("ye", "e"), ("j", "y"), ("ck", "k"), ("w", "v"), ("ph", "f"), ("ff", "f"), ("x", "ks"), ("i", "y"))


def stem(word):
    """A word without its ending and without the differences between spellings: Gavrilova, Gavriloff and the Russian form meet."""
    word = "".join(LATIN.get(letter, letter) for letter in word.casefold()).replace("-", "")
    for one, other in SAME:
        word = word.replace(one, other)
    return re.sub(r"(?:ova|of|ov|eva|ev|yna|yn|a|y|e|u|om|oy)$", "", word) if len(word) > 5 else word


def words(text):
    return re.findall(r"[^\W\d_]{2,}", text)  # Li and Ng are whole names


FULL_DATE = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?[\s.,/-]+(?:of )?[^\W\d_]{3,}[\s.,/-]+\d{4}\b|\b[^\W\d_]{3,}[\s.,/-]+\d{1,2}(?:st|nd|rd|th)?[\s.,/-]+\d{4}\b"
                       r"|\b\d{4}[\s.,/-]+(?:[^\W\d_]{3,}|\d{1,2})[\s.,/-]+\d{1,2}\b|\b\d{1,2}[\s./-]+\d{1,2}[\s./-]+\d{4}\b", re.I)


def family_words(folder):
    """(names, places, dates) that the record, the tables and the tree of this family hold."""
    names, places, dates = [], [], set()
    if (folder / "family.md").is_file():
        text = (folder / "family.md").read_text(encoding="utf-8-sig", errors="replace")
        record = Record(folder / "family.md")
        for one in record.people.values():
            names += [one["name"], *(value for name, value, _ in one["fields"] if name == "written as")]
        places += list(record.places)
        dates |= set(re.findall(r"\b\d{1,2} [^\W\d_]{3,} \d{4}\b|\b\d{4}-\d\d-\d\d\b|\b\d{1,2}\.\d{1,2}\.\d{4}\b", text))
    for path in [*folder.glob("*.csv"), *folder.glob("*/*.csv")]:
        if path.name in ("person-register.csv", "people.csv", "place-register.csv"):
            for row in textio.table(path):
                names += [clean(row, column) for column in ("preferred_label", "names_as_written", "name")]
                places.append(clean(row, "place_name"))
    return names, places, dates


def drafted(path):
    """(kind, title, {heading: text}) of a draft: "# Title", "- kind: problem", then "## What happened" and so on."""
    text = Path(path).read_text(encoding="utf-8-sig")
    head, *parts = re.split(r"^## +(.+?) *$", text, flags=re.M)
    title, kind = re.search(r"^# +(.+?) *$", head, re.M), re.search(r"^- kind: *(\w+) *$", head, re.M)
    if not title or not kind or kind[1] not in KINDS:
        raise ValueError(f"{path}: a draft begins with \"# Title\" and \"- kind: problem\" or \"- kind: idea\"")
    fields = {name.casefold(): body.strip() for name, body in zip(parts[::2], parts[1::2])}
    known = {heading.casefold(): needed for _, heading, needed in KINDS[kind[1]][1]}
    wrong = [f"\"## {name}\" is missing or empty" for name, needed in known.items() if needed and not fields.get(name)]
    wrong += [f"\"## {name}\" is not a part of this form" for name in fields if name not in known]
    if wrong:
        raise ValueError(f"{path}: " + "; ".join(wrong))
    return kind[1], title[1], fields


def looked_through(text, folder):
    """(what must go, what a person should look at)"""
    names, places, dates = family_words(folder)
    own = {stem(word) for name in names for word in words(name)}
    near = {stem(word) for place in places for word in words(place)}
    capital = [word for word in words(text) if word[0].isupper()]
    must = [f"line {number}: {label}" for number, label in scan_text(text, [])]
    must += [f"a name from the family record: {word}" for word in dict.fromkeys(capital) if stem(word) in own]
    parts = lambda some: [stem(word) for word in re.findall(r"[^\W\d_]+", some)]  # also "Li"
    small = " ".join(parts(text))
    must += [f"a name from the family record: {name}" for name in dict.fromkeys(one.strip() for some in names for one in re.split(r"[;|]", some)) if len(parts(name)) > 1 and f" {' '.join(parts(name))} " in f" {small} "]
    must += [f"a date from the family record: {date}" for date in sorted(dates) if date in text]
    old = [found[0] for found in FULL_DATE.finditer(text) if int(re.search(r"\d{4}", found[0])[0]) < datetime.date.today().year - 1 and found[0] not in dates]
    must += [f"a full date: {one}. Feedback about a program needs none" for one in dict.fromkeys(old)]
    if re.search(r"[^\x00-\u024f\u2010-\u2027\u20ac]", text):
        must.append("letters that are not English; the project is in English, describe a foreign word instead")
    look = [f"a place from the family record: {word}" for word in dict.fromkeys(capital) if stem(word) in near and stem(word) not in own]
    look += [f"a small word that is also a name in the family record: {word}" for word in dict.fromkeys(words(text)) if word[0].islower() and stem(word) in {stem(name.casefold()) for name in own}]
    return must, look


def composed(kind, title, fields):
    body = "\n\n".join(f"### {heading}\n\n{fields[heading.casefold()]}" for _, heading, _ in KINDS[kind][1] if fields.get(heading.casefold()))
    return title, body + "\n\n### Before you send\n\n- [x] Nothing here comes from a real family, and no living person is named\n- [x] An AI agent wrote this, and its user read the whole text and allowed it to send it\n"


def code_of(title, body):
    return hashlib.sha256(f"{title}\n{body}".encode()).hexdigest()[:8]


def link(kind, title, fields):
    form, known = KINDS[kind]
    asked = {"template": form, "title": title, **{name: fields[heading.casefold()] for name, heading, _ in known if fields.get(heading.casefold())}}
    return f"https://github.com/{REPOSITORY}/issues/new?" + urllib.parse.urlencode(asked, quote_via=urllib.parse.quote)


def state(folder):
    try:
        found = json.loads((folder / STATE).read_text(encoding="utf-8"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def account():
    """The GitHub account that is signed in here, or None. Asks the program gh, reads no token."""
    if not shutil.which("gh"):
        return None
    done = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True, timeout=30)
    return done.stdout.strip() if done.returncode == 0 else None


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots feedback", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--family", default=".", help="folder of the family, whose names must not be in the text; default: this folder")
    todo = parser.add_subparsers(dest="do", metavar="WHAT")
    todo.add_parser("status", help="may the person be asked, and what to write under Versions")
    one = todo.add_parser("asked", help="remember that the person was asked, and the answer once there is one, so that nobody asks again")
    one.add_argument("answer", nargs="?", choices=["yes", "no", "open"], default="open")
    for name, text in (("check", "look for the family in a draft and show the whole text"), ("send", "send the text that was shown")):
        one = todo.add_parser(name, help=text)
        one.add_argument("draft")
        if name == "send":
            one.add_argument("--code", required=True, help="from \"check\"; it changes with every letter of the text")
            one.add_argument("--by", choices=["link", "github"], default="link", help="link: print the address of the filled form, the person presses the button "
                             "(default). github: send with the account that is signed in on this computer")
    args = parser.parse_args(argv)
    folder = Path(args.family)
    try:
        if args.do in (None, "status"):
            before = state(folder).get("asked")
            print(f"The person was asked on {before}. Do not ask again; if they begin to speak about it themselves, listen." if before
                  else "Nobody has asked yet. Ask once, after the first real result: see feedback.md")
            print(f"Versions: broots {__version__}, {SYSTEMS.get(sys.platform, sys.platform)}, Python {platform.python_version()}; add the name of the agent and its model")
        elif args.do == "asked":
            (folder / STATE).parent.mkdir(exist_ok=True)
            textio.replace(folder / STATE, json.dumps({"asked": datetime.date.today().isoformat(), "answer": args.answer}) + "\n")
            print("Noted. Do not ask again.")
        else:
            kind, title, fields = drafted(args.draft)
            must, look = looked_through(Path(args.draft).read_text(encoding="utf-8-sig"), folder)
            if must:
                raise ValueError("this must go before anybody sees the text:\n  " + "\n  ".join(must))
            title, body = composed(kind, title, fields)
            code = code_of(title, body)
            if args.do == "check":
                print(f"This would become public at https://github.com/{REPOSITORY}/issues, for good:\n\n{title}\n\n{body}\n---")
                print("\n".join([f"look at this: {one}" for one in look] + ["The program knows only the names in the record. Read it once more: could a relative recognise themselves?",
                      f"Nothing was sent. Show the whole text to the person. After a yes to this text: feedback send {args.draft} --code {code}"]))
                return 0
            if args.code != code:
                raise ValueError("the text is not the one that was shown. Run check again, show it again, ask again")
            if args.by == "link":
                address = link(kind, title, fields)
                if len(address) > 7500:
                    raise ValueError("the text is too long for a link. Shorten it, or open the form yourself: " + link(kind, title, {}))
                print(f"Nothing was sent. The person opens this, reads it and presses the button; GitHub asks for an account:\n{address}")
                return 0
            login = account()
            if not login:
                raise ValueError("no GitHub account is signed in here. Take the link instead: leave out --by github")
            done = subprocess.run(["gh", "issue", "create", "--repo", REPOSITORY, "--title", title, "--body-file", "-"], input=body, capture_output=True, text=True, encoding="utf-8", timeout=60)
            if done.returncode:
                raise ValueError(f"GitHub refused: {done.stderr.strip()[:300]}")
            print(f"Sent as {login}: {done.stdout.strip()}")
    except (OSError, ValueError, csv.Error, subprocess.TimeoutExpired) as error:
        print(f"broots feedback: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
