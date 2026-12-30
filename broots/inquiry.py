"""Asking an archive, from the idea to the answer. The program writes nothing to anybody and pays nothing: it keeps the draft, the consents and the log.

    broots request ideas [PERSON]                which record could be asked for, from whom, and whether it was asked before
    broots request propose --about P-2 ...       write down an offer; request decline Q-1 when the person says no
    broots request draft Q-1 --text F --translation F
    broots request approve Q-1 sending --letter requests/Q-1-1.txt --words "yes, send it"
    broots request note Q-1 submitted ...        what has really happened
    broots request list | show Q-1

The log is requests.jsonl in the family folder: lines are added, never changed. The state of a request is worked out from its lines, so it is the
same after the window was closed. A letter counts as sent only with a note that says how it went. The letter is in the language of the country where the archive is, with a translation for the person.
"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

from . import dates, offices, routing, textio
from .names import name_words
from .nextstep import Next
from .research import open_case

LOG, LETTERS = "requests.jsonl", "requests"
NEXT = {  # what may follow what
    "": {"proposed"}, "proposed": {"declined", "drafted", "closed"}, "declined": {"proposed"}, "drafted": {"checked", "drafted", "approved", "declined", "closed"}, "approved": {"checked", "drafted", "approved", "submitted", "unclear", "declined", "closed"},
    "unclear": {"submitted", "not sent", "acknowledged", "quoted", "answered", "redirected"}, "not sent": {"checked", "drafted", "approved", "submitted", "unclear", "declined", "closed"},
    "submitted": {"acknowledged", "quoted", "answered", "redirected", "unclear", "closed"}, "acknowledged": {"quoted", "answered", "redirected", "closed"}, "quoted": {"quoted", "approved", "paid", "answered", "redirected", "declined", "closed"},
    "paid": {"acknowledged", "quoted", "answered", "redirected", "closed"}, "answered": {"answered", "quoted", "closed"}, "redirected": {"closed"}, "closed": set(), "checked": set()}  # "checked" changes no state
WAITING = ("submitted", "acknowledged", "paid")
CHECKED_FOR = 30  # days that an address counts as confirmed after somebody opened the official page
RESULTS = ("found", "nothing", "partly", "not held")
SCRIPTS = {"ru": "CYRILLIC", "uk": "CYRILLIC", "be": "CYRILLIC", "bg": "CYRILLIC", "mk": "CYRILLIC", "kk": "CYRILLIC", "fa": "ARABIC", "ar": "ARABIC", "ur": "ARABIC", "he": "HEBREW", "yi": "HEBREW", "el": "GREEK", "ka": "GEORGIAN", "hy": "ARMENIAN", "ja": "CJK", "zh": "CJK", "ko": "HANGUL"}
UNKNOWN = "not known; the letter asks for it"
OPENING = {  # English skeletons. The agent writes them in the language of the archive
    "copy of a known page": "I would like to order a copy of one entry: {wanted}. A scan of the whole page would be best, including notes in the margin.",
    "record search": "I am looking for this record: {wanted}. {known}\n\nDo you hold the books of {place} for {period}? If so, can you search them, and what would it cost? If they are kept elsewhere, could you tell me where?\n\n"
                     "If nothing is found, please tell me which registers and years were searched, and whether any are missing.",
    "official certificate": "I need an official certificate: {wanted}. {known}\n\nPlease tell me who may apply, which documents you need, whether they must be translated, the price and the usual time.",
    "paid research": "I would like to ask for research in your holdings: {wanted}. {known}\n\nWhich books for {place}, {period} do you hold, what would the search cost, and how long does it take? If nothing is found, please tell me which registers and years were searched."}


# --- the log

def entries(folder):
    path, found = Path(folder) / LOG, []
    if not path.is_file():
        return found
    lines = path.read_text(encoding="utf-8").split("\n")
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
            if not isinstance(entry, dict) or entry["event"] not in NEXT or not isinstance(entry["request"], str):
                raise ValueError
        except (ValueError, KeyError):
            raise ValueError(f"{LOG}, line {number} cannot be read" + (": the computer stopped while it was written. Remove this last line" if number == len(lines) else ""))
        found.append(entry)
    return found


def requests(folder):
    return states(entries(folder))


def states(lines):
    """{number: state}, worked out from the lines."""
    found = {}
    for entry in lines:
        now = found.setdefault(entry["request"], {"request": entry["request"], "status": "", "consents": {}, "events": []})
        if entry["event"] == "drafted":
            now["consents"] = {}  # another text, address or paper needs another yes
        elif entry["event"] == "approved":
            now["consents"][entry["what"]] = entry
        if entry["event"] == "quoted":
            now["consents"].pop("payment", None)
        if entry["event"] == "answered":  # what an earlier letter said about its search says nothing about this one
            now.pop("searched", None)
        now.update({key: value for key, value in entry.items() if key not in ("request", "event", "time", "by", "what", "words", "said")})
        # consent to pay or to send papers changes nothing about where the letter is
        now["status"] = now["status"] if entry["event"] == "approved" and (entry["what"] != "sending" or now["status"] == "quoted") or entry["event"] == "checked" else entry["event"]
        now["was_sent"] = now.get("was_sent", False) and entry["event"] not in ("not sent", "drafted") or entry["event"] in ("submitted", "unclear")
        now["updated"] = entry["time"]
        now["events"].append(entry)
    return found


def add(folder, number, event, base=None, files=None, **more):
    """One line at the end of the log. base: how many lines the request had when the caller read it. files: written only if the line may be written."""
    folder, more = Path(folder), {key: value.strip() if isinstance(value, str) else value for key, value in more.items()}
    (folder / ".broots").mkdir(exist_ok=True)
    with textio.alone(folder / ".broots"):
        found = requests(folder)
        number = number or f"Q-{max([int(one[2:]) for one in found if re.fullmatch(r'Q-[0-9]+', one)], default=0) + 1}"
        now = found.get(number, {"status": "", "events": []})
        if event != "proposed" and not now["events"]:
            raise ValueError(f"{number}: there is no such request")
        if base is not None and base != len(now["events"]):
            raise ValueError(f"{number}: somebody else has added to it. Read it again: request show {number}")
        if event not in NEXT[now["status"]]:
            raise ValueError(f"{number} is \"{now['status']}\"; \"{event}\" cannot follow. Possible: {', '.join(sorted(NEXT[now['status']])) or 'nothing, it is closed'}")
        if event == "proposed":
            alike, again = twins(found, more), more.get("changed")
            lost = next((one for one in alike if one["status"] == "unclear"), None)
            if lost:
                raise ValueError(f"nobody knows whether {lost['request']}, the same question, has arrived. Find that out first: request show {lost['request']}")
            if alike and not again and alike[-1]["status"] == "declined":
                raise ValueError(f"the person has declined this before ({alike[-1]['request']}: {alike[-1].get('why') or 'no reason given'}). Offer it again only when something has changed, and say what: --changed")
            if alike and not again:
                raise ValueError(f"this was asked before: {alike[-1]['request']} is \"{alike[-1]['status']}\". Look there first; if it is really another question, say how: --changed")
        if event in ("approved", "submitted", "unclear") and (event != "approved" or more.get("what") == "sending"):
            lost = next((one["request"] for one in twins(found, now) if one["request"] != number and one["status"] == "unclear"), None)
            if lost:
                raise ValueError(f"nobody knows whether {lost}, the same question, has arrived. Find that out first: request show {lost}")
            same = next((one["request"] for one in found.values() if one["request"] != number and one.get("was_sent") and one.get("digest") == now.get("digest")), None)
            if same:
                raise ValueError(f"exactly this letter went to this address before, as {same}, or may have. See: request show {same}")
        for name, text in (files or {}).items():
            (folder / name).parent.mkdir(exist_ok=True)
            textio.replace(folder / name, text)
        entry = {"request": number, "event": event, "time": datetime.now().isoformat(timespec="seconds"), **{key: value for key, value in more.items() if event == "drafted" or value not in (None, "", [], ())}}  # a draft says also what is no longer there
        path = folder / LOG
        old = path.read_bytes() if path.is_file() else b""
        textio.replace_bytes(path, old + (b"\n" if old and not old.endswith(b"\n") else b"") + (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8"))
    return requests(folder)[number]


def twins(found, more):
    """The same people, event and institution, and years that overlap: the same question. The latest one is the last."""
    return [one for one in found.values() if one.get("institution") == more["institution"] and one.get("record") == more.get("record") and set(one.get("people", [])) == set(more.get("people", []))
            and (more.get("people") or one.get("wanted", "").casefold() == more["wanted"].casefold()) and overlap(one.get("period", ""), more.get("period", ""))]


def overlap(a, b):
    a, b = dates.of(a), dates.of(b)
    return not a or not b or not (a.last and b.first and a.last < b.first or b.last and a.first and b.last < a.first)


# --- which letter could help

def ideas(folder, person=""):
    """The steps of "next" for which some institution can be asked. Data; nobody is told anything yet."""
    case, found, known = open_case(folder), requests(folder), offices.load()
    if not case.people:
        raise ValueError("the record has no people yet")
    names, out = {one["id"]: one for one in known["institutions"]}, []
    for step in Next(case, person or next(iter(case.people))).steps:
        for number in step.ask.get("institutions", []) if step.ask else []:
            wanted = {"people": list(step.people[:1]), "record": step.ask["event"], "period": step.ask["date"], "institution": number, "wanted": step.what}
            before = (twins(found, wanted) or [None])[-1]
            office = offices.institution(number, known) if number in names else None
            ways = [one for one in office["channels"] if one["status"] != "closed"] if office else []
            costs = sorted({one["requires"]["fee"]["value"] for one in office["procedures"]} - {"unknown"}) if office else []
            out.append({**wanted, "place": step.ask["place"], "why": step.why, "first_look_online": step.ask["sources"], "institution_name": office["name"] if office else number, "channels": [{key: one[key] for key in ("id", "type", "address", "status", "checked", "review_by")} for one in ways],
                        "costs": costs or [UNKNOWN], "careful": list(step.careful), "asked_before": {"request": before["request"], "status": before["status"]} if before else None})
    return out


# --- the letter

def skeleton(now):
    """What the letter has to say, in English."""
    about = f"{now['place']}, {now['period']}" if now.get("place") and now.get("period") else ""
    body = OPENING[now["type"]].format(wanted=now["wanted"], known=now.get("known", ""), place=now.get("place") or "[place]", period=now.get("period") or "[years]")
    return (f"Subject: {now['wanted']}{', ' + about if about and about not in now['wanted'] else ''}\n\nDear Sir or Madam,\n\n{body}\n\n"
            "Please tell me the price, how I can pay from abroad and whether you need any documents from me. Please do not begin paid work before I confirm.\n\nYours faithfully,\n[name, postal address or email]\n").replace(". \n", ".\n")


def way(now, channel=""):
    """Through which channel, with what is not certain about it. An archive that takes requests only through a portal gets no letter by mail."""
    if now.get("office"):  # an institution the directory does not know: the agent has opened its page
        return dict(now["office"], id="", sure=True, warnings=[])
    office = offices.institution(now["institution"])
    ways = {one["id"]: one for one in office["channels"] if one["status"] != "closed" and one["type"] != "appointment"}
    procedures = [one for one in office["procedures"] if one["type"] == now["type"] and one["status"] != "closed"]
    named = [ref for one in procedures for ref in one["channel"] if ref in ways]
    if any(one["channel"] for one in procedures) and not named:
        raise ValueError(f"{now['institution']}: every channel it names for a \"{now['type']}\" is closed or needs an appointment. Another address of the same house is no substitute: open {office['url']} and look")
    if channel and channel not in ways:
        raise ValueError(f"{channel}: {now['institution']} has no such open channel. It has: {', '.join(ways) or 'none in the directory'}")
    if channel and named and channel not in named:
        raise ValueError(f"for \"{now['type']}\" this institution names only {', '.join(named)}")
    choice = [ways[channel]] if channel else [ways[ref] for ref in named] or list(ways.values())
    if not choice:
        raise ValueError(f"{now['institution']}: the directory knows no way to write to it. Open {office['url']} and give the address with --page")
    one = max(choice, key=lambda one: (offices.sure(one), one["type"] == "email", one["type"] == "post"))
    warnings = [] if offices.sure(one) else [f"the address is {'out of date' if offices.stale(one) else 'not certain'}: open {one['basis']} again, compare, then: request note {now['request']} checked --page ADDRESS"]
    if not procedures:
        warnings.append(f"the directory does not say how this institution takes a \"{now['type']}\"")
    for procedure in procedures[:1]:
        for field, told in procedure["requires"].items():
            if told["value"] != "unknown" and field != "response_time":
                warnings.append(f"{field.replace('_', ' ')}: {told['value']}")
        if procedure["form"]:
            form = offices.newest(office["forms"], procedure["form"])
            warnings.append(f"it has its own form, use it: {form['file'] or form['page']} (seen {form['observed']}; compare: office form {form['id']} --file DOWNLOADED)")
    return {**{key: one[key] for key in ("id", "type", "address", "basis")}, "page": one["basis"], "language": (one["languages"] or [office["language"]])[0], "name": office["name"], "sure": offices.sure(one), "warnings": warnings}


def script_of(text):
    counted = {}
    for char in text:
        if char.isalpha():
            name = unicodedata.name(char, "?").split()[0]
            counted[name] = counted.get(name, 0) + 1
    return max(counted, key=counted.get) if counted else ""


def faults(text, translation, now, language, case):
    """Why this letter cannot be kept as a draft, and what the person has to look at."""
    wrong, look = [], []
    if not text.strip():
        wrong.append("the letter is empty")
    if language != "en":
        if " ".join(text.split()) == " ".join(skeleton(now).split()):
            wrong.append(f"this is the English skeleton. Write the letter in the language of the archive ({language})")
        if SCRIPTS.get(language, "LATIN") != script_of(text) and script_of(text):
            wrong.append(f"the letter has to be in the language of the archive ({language}); this text is written in other letters")
        if not translation.strip():
            wrong.append("a translation into the language of the person is missing: nobody approves a letter they cannot read")
    if re.search(r"\[[^\]\n]{2,}\]", text):
        look.append("words in [brackets] are still to be filled in, by the person")
    words = f" {' '.join(name_words(text))} "
    for one in case.people.values() if case else ():
        if one.living != "deceased" and len(name_words(one.name)) > 1 and f" {' '.join(name_words(one.name))} " in words:
            look.append(f"{one.id} may be living and is named in the letter: keep only what the archive needs")
    return wrong, look


def digest(text, address, papers):
    return hashlib.sha256(json.dumps([text, address, sorted(papers)], ensure_ascii=False).encode("utf-8")).hexdigest()


def letter_of(folder, now):
    """The draft as it lies in the folder, or None if somebody has changed it since."""
    path = Path(folder) / now["letter"]
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    return text if digest(text, now["address"], now.get("papers", [])) == now["digest"] else None


def draft(folder, number, text, translation="", channel="", papers=(), by=""):
    folder, found = Path(folder), requests(folder)
    now = found.get(number)
    if not now:
        raise ValueError(f"{number}: there is no such request")
    one = way(now, channel)
    try:
        case = open_case(folder)
    except (OSError, ValueError):
        case = None
    wrong, look = faults(text, translation, now, one["language"], case)
    if wrong:
        raise ValueError("no draft was kept: " + "; ".join(wrong))
    count = sum(entry["event"] == "drafted" for entry in now["events"]) + 1
    if "drafted" not in NEXT[now["status"]]:
        raise ValueError(f"{number} is \"{now['status']}\"; a new letter is a new request")
    name = f"{LETTERS}/{number}-{count}.txt"
    letters = {name: text, **({f"{LETTERS}/{number}-{count}-translation.txt": translation} if translation else {})}
    now = add(folder, number, "drafted", len(now["events"]), letters, letter=name, translation=f"{LETTERS}/{number}-{count}-translation.txt" if translation else "", language=one["language"], channel=one["id"], channel_type=one["type"], address=one["address"], page=one["page"],
              confirmed="", papers=list(papers), digest=digest(text, one["address"], papers), by=by)
    return now, [*one["warnings"], *look]


def certain(now, today=None):
    """"" when the letter may go to this address today, otherwise what to do. The directory may have changed since the draft was made."""
    today = today or date.today()
    if not now.get("office"):
        try:
            one = way(now, now["channel"])
        except ValueError as error:
            return str(error)
        if one["address"] != now["address"]:
            return f"the directory now gives another address, {one['address']}: a new draft is needed"
        if one["sure"]:
            return ""
    seen = now.get("confirmed") or (now.get("office") or {}).get("checked", "")
    if seen and (today - date.fromisoformat(seen)).days <= CHECKED_FOR:
        return ""
    return f"the address is not certain or out of date. Open {now['page']} today and compare, then: request note {now['request']} checked --page ADDRESS"


def agreed(now, what):
    """Did the person say yes to this, exactly as it stands now?"""
    given = now["consents"].get(what) or {}
    return bool(given.get("words")) and (given.get("amount") == now.get("amount") if what == "payment" else given.get("digest") == now.get("digest")) and bool(now.get("amount" if what == "payment" else "digest"))


def approve(folder, number, what, words, amount="", by="", letter=""):
    """The person has said yes to one thing: sending, documents or payment. Their words are kept. letter: the draft they have seen, for somebody else may have written a newer one meanwhile."""
    now = requests(folder).get(number)
    if not now:
        raise ValueError(f"{number}: there is no such request")
    if not words.strip():
        raise ValueError("write down the words with which the person agreed. Without them there is no consent")
    if "digest" not in now:
        raise ValueError(f"{number}: there is no draft yet that could be approved")
    if what == "payment":
        if not amount or amount != now.get("amount"):
            raise ValueError(f"the consent has to name the amount the archive asked for: {now.get('amount') or 'nothing was quoted yet'}")
        return add(folder, number, "approved", len(now["events"]), what=what, words=words, amount=amount, by=by)
    if letter not in (now["letter"], Path(now["letter"]).name) and (not letter or Path(letter).resolve() != (Path(folder) / now["letter"]).resolve()):
        raise ValueError(f"the yes is for {letter or 'which letter? Give --letter'}; the draft is now {now['letter']}. Show the person this one, with its papers and address, and ask again")
    text = letter_of(folder, now)
    if text is None:
        raise ValueError(f"the letter was changed after it was shown. Keep it as a new draft first: request draft {number}")
    if what == "documents" and not now.get("papers"):
        raise ValueError("no paper is attached to this draft")
    if what == "sending":
        if re.search(r"\[[^\]\n]{2,}\]", text):
            raise ValueError("words in [brackets] are still to be filled in")
        if certain(now):
            raise ValueError(certain(now))
    return add(folder, number, "approved", len(now["events"]), what=what, words=words, digest=now["digest"], by=by)


def note(folder, number, event, by="", **more):
    """What has really happened, told by the person or seen in the mail."""
    now = requests(folder).get(number)
    if not now:
        raise ValueError(f"{number}: there is no such request")
    base = len(now["events"])
    need = {"submitted": "how", "unclear": "why", "answered": "result", "quoted": "amount", "redirected": "to", "paid": "how"}.get(event)
    if need and not str(more.get(need) or "").strip():
        raise ValueError(f"\"{event}\" needs --{need}")
    if event == "checked":
        if not re.match(r"https?://\S+$", str(more.get("page")).strip()):
            raise ValueError("give --page, the official page you have opened today")
        return add(folder, number, "checked", base, page=more["page"], confirmed=date.today().isoformat(), by=by)
    if event == "submitted" or event == "unclear" and now["status"] in ("approved", "not sent"):
        if not agreed(now, "sending"):
            raise ValueError("the person has not agreed that this letter is sent. If it went out without a draft here, keep its text as a draft first")
        if now.get("papers") and not agreed(now, "documents"):
            raise ValueError(f"the person has not agreed that these papers are sent: {', '.join(now['papers'])}")
        if letter_of(folder, now) is None:
            raise ValueError(f"the letter was changed after the consent. Put the approved text back into {now['letter']}, or if it has not gone out yet, make a new draft and ask again")
        if now["status"] != "unclear" and certain(now):
            raise ValueError(certain(now))
    if event == "submitted":
        more.setdefault("follow_up", "")
        more["follow_up"] = more["follow_up"] or (date.today() + timedelta(days=60)).isoformat()  # ours, not a promise of the archive
    if event == "paid":
        if not agreed(now, "payment"):
            raise ValueError("the person has not agreed to this payment")
        if more.get("amount", now["amount"]) != now["amount"]:
            raise ValueError(f"the person has agreed to {now['amount']}, not to {more['amount']}. If the archive asks for another sum: note quoted, then a new yes")
    if event == "answered" and more["result"] not in RESULTS:
        raise ValueError(f"the result is one of: {', '.join(RESULTS)}")
    return add(folder, number, event, base, by=by, **more)


def lesson(now):
    """What an answer allows to say, and the line for the search log."""
    result, searched = now.get("result"), now.get("searched", "")
    if result == "not held":
        return "They do not hold these books. This is no empty search; it only sends you to another place."
    if result in ("nothing", "partly") and not searched:
        return "The answer does not say which books and years were searched. So it proves nothing yet: ask them that first."
    line = f"- {date.today().isoformat()} | {now['institution_name']}, by letter {now['request']} | {searched or now.get('period', '')} | {'found S-?' if result == 'found' else 'partly read' if result == 'partly' else 'nothing'} |"
    more = "" if result == "found" else f" It is only about {searched}: never say that the event did not take place."
    return f"Write into Searches of family.md:\n{line}\nKeep the answer as it came, as a source.{more}"


def advice(now, today=None):
    """One sentence: what comes next."""
    today, status = (today or date.today()).isoformat(), now["status"]
    if status == "drafted":
        return "Prepared, NOT sent. Show the person the address, the text, the papers and the cost; ask for one consent at a time."
    if status in ("approved", "not sent"):
        if certain(now):
            return f"Agreed, but do not send it yet: {certain(now)}."
        return "Agreed, NOT sent as far as the log knows. After it has gone: note submitted --how."
    if status == "unclear":
        return "Nobody knows whether it has arrived. Do not send it again: look into the sent mail or ask the archive, then note submitted or \"not sent\"."
    if status in WAITING:
        due = now.get("follow_up", "")
        return f"Waiting for the archive; look again on {due}." if due > today else f"The day to look again, {due or 'never set'}, has come: ask the person whether an answer came."
    return {"proposed": "Offered; no answer of the person yet.", "declined": f"The person said no ({now.get('why') or 'no reason given'}). Do not offer it again unless something changes.", "quoted": f"The archive asks for {now.get('amount')}. Paying is a question of its own.",
            "answered": "Answered. Write it into the record, then close it.", "redirected": f"They point to {now.get('to')}: that is a new request.", "closed": "Closed."}[status]


def shown(now):
    out = [f"{now['request']}: {now['wanted']}", f"  to: {now['institution_name']}" + (f", {now['channel_type']} {now['address']}" if now.get("address") else ""), f"  state: {now['status']}. {advice(now)}"]
    out += [f"  letter: {now['letter']} ({now['language']})" + (f", translation: {now['translation']}" if now.get("translation") else "")] if now.get("letter") else []
    return out + ([f"  papers: {', '.join(now['papers'])}"] if now.get("papers") else [])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots request", description="Ask an archive: the idea, the draft, the consents, the log. Nothing is ever sent or paid by this program.")
    parser.add_argument("--case", default=".")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--by", default="", help="which agent or person writes this")
    todo = parser.add_subparsers(dest="do", required=True)
    one = todo.add_parser("ideas", help="which record could be asked for, from whom")
    one.add_argument("person", nargs="?", default="")
    one = todo.add_parser("propose", help="write down an offer to the person")
    one.add_argument("--about", action="append", default=[], metavar="P-2", help="whom the record is about")
    one.add_argument("--wanted", required=True, help="the record in one line: \"marriage of Luigi Bellandi and Assunta Neri\"")
    one.add_argument("--record", required=True, help="birth, marriage, death, military, arrival ...")
    one.add_argument("--question", required=True, help="what the record would settle")
    one.add_argument("--place", default="")
    one.add_argument("--period", default="", help="the years: \"between 1880 and 1888\"")
    one.add_argument("--known", default="", help="what the archive needs to find it; nothing about the living")
    one.add_argument("--type", default="record search", choices=offices.TYPES)
    one.add_argument("--institution", default="", help="an id of the directory (broots office)")
    one.add_argument("--office", default="", help="or: the name of an institution the directory does not know")
    one.add_argument("--page", default="", help="its official page, which you have opened")
    one.add_argument("--address", default="", help="the address as that page gives it")
    one.add_argument("--channel-type", default="email", choices=[name for name in offices.CHANNELS if name != "appointment"])
    one.add_argument("--language", default="", help="the language of the country where it is: it, es, ru ...")
    one.add_argument("--changed", default="", help="why this may be asked again")
    one = todo.add_parser("decline", help="the person said no")
    one.add_argument("id")
    one.add_argument("--why", default="")
    one = todo.add_parser("draft", help="without --text: what the letter has to say, in English; with it: keep the letter")
    one.add_argument("id")
    one.add_argument("--text", help="file with the letter in the language of the archive")
    one.add_argument("--translation", help="file with the same letter in the language of the person")
    one.add_argument("--channel", default="")
    one.add_argument("--paper", action="append", default=[], help="a paper that would be attached")
    one = todo.add_parser("approve", help="the person agreed to one thing")
    one.add_argument("id")
    one.add_argument("what", choices=("sending", "documents", "payment"))
    one.add_argument("--words", required=True, help="the words of the person")
    one.add_argument("--letter", default="", help="for sending and documents: the draft the person has seen, as show names it")
    one.add_argument("--amount", default="")
    one = todo.add_parser("note", help="what has really happened")
    one.add_argument("id")
    one.add_argument("event", choices=("checked", "submitted", "unclear", "not sent", "acknowledged", "quoted", "paid", "answered", "redirected", "closed"))
    for name, text in (("how", "by whom and how it went out"), ("page", "the official page opened today"), ("why", ""), ("reference", "number given by the archive"), ("amount", "as the archive wrote it, with the currency"), ("to", "where they send you"),
                       ("result", ", ".join(RESULTS)), ("searched", "books, years and spellings the archive has searched, and what is missing"), ("follow-up", "day to look again")):
        one.add_argument(f"--{name}", default="", help=text)
    todo.add_parser("list", help="all requests and what comes next")
    one = todo.add_parser("show", help="one request with its history and letter")
    one.add_argument("id")
    args = parser.parse_args(argv)
    try:
        data, text = run(args)
    except (OSError, ValueError) as error:
        print(f"broots request: {error}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else text)
    return 0


def run(args):
    """(data, text)"""
    folder = args.case
    if args.do == "ideas":
        data, out = ideas(folder, args.person), []
        for one in data:
            before = one["asked_before"]
            ways = "; ".join(f"{way['type']} {way['address']} ({way['status']}, seen {way['checked']})" for way in one["channels"]) or "no channel known: open its official page"
            out += [f"- {one['wanted']}", f"    from: {one['institution_name']} ({one['institution']}); {ways}", f"    costs: {'; '.join(one['costs'])}"] + ([f"    first look online, free: {', '.join(one['first_look_online'])}"] if one["first_look_online"] else []) + (
                [f"    asked before: {before['request']}, {before['status']}. Look there first"] if before else [])
        return data, "\n".join(out) or "No open step leads to an institution of the directory. Another one may still have the record: see \"where\" and any-country.md."
    if args.do == "propose":
        office, language = {}, args.language
        if args.institution:
            name = offices.institution(args.institution)["name"]
        else:
            if not (args.office and args.page and args.address and args.language):
                raise ValueError("give --institution, or for one the directory does not know: --office, --page, --address and --language. An address without the official page that names it is a guess")
            if not re.match(r"https?://", args.page):
                raise ValueError("--page has to be the web address of the official page")
            name, office = args.office, {"name": args.office, "page": args.page, "address": args.address, "type": args.channel_type, "language": language, "checked": date.today().isoformat()}
        now = add(folder, "", "proposed", people=args.about, wanted=args.wanted, record=routing.event_of(args.record), question=args.question, place=args.place, period=args.period, known=args.known, type=args.type, institution=args.institution or f"{args.office}: {args.address}",
                  institution_name=name, office=office, changed=args.changed, by=args.by)
    elif args.do == "decline":
        now = add(folder, args.id, "declined", why=args.why, by=args.by)
    elif args.do == "draft" and not args.text:
        now = requests(folder).get(args.id)
        if not now:
            raise ValueError(f"{args.id}: there is no such request")
        one = way(now, args.channel)
        told = [f"Write this in the language of the archive ({one['language']}) and beside it in the language of the person. It goes to {one['name']}, {one['type']}: {one['address']}", *(f"- {warning}" for warning in one["warnings"])]
        if one["type"] in ("portal", "web form"):
            told.append("- It takes requests through a page of its own: prepare the words for its fields, do not write a letter by mail. The person signs in and submits.")
        return {"channel": one, "skeleton": skeleton(now)}, "\n".join([*told, "", skeleton(now)])
    elif args.do == "draft":
        read = lambda name: Path(name).read_text(encoding="utf-8") if name else ""
        now, warnings = draft(folder, args.id, read(args.text), read(args.translation), args.channel, args.paper, args.by)
        return {**now, "warnings": warnings}, "\n".join([*shown(now), *(f"  look: {one}" for one in warnings)])
    elif args.do == "approve":
        now = approve(folder, args.id, args.what, args.words, args.amount, args.by, args.letter)
    elif args.do == "note":
        now = note(folder, args.id, args.event, args.by, **{key: getattr(args, key) for key in ("how", "page", "why", "reference", "amount", "to", "result", "searched", "follow_up") if getattr(args, key)})
        if args.event == "answered":
            return {**now, "lesson": lesson(now)}, "\n".join([*shown(now), lesson(now)])
    else:
        found = requests(folder)
        if args.do == "list":
            return list(found.values()), "\n".join(line for one in found.values() for line in shown(one)[:3]) or "No requests yet."
        if args.id not in found:
            raise ValueError(f"{args.id}: there is no such request")
        now = found[args.id]
        letter = letter_of(folder, now) if now.get("letter") else ""
        history = [f"  {entry['time']}  {entry['event']}" + "".join(f"; {key}: {entry[key]}" for key in ("what", "words", "how", "why", "amount", "reference", "result", "searched", "to", "changed") if key in entry) for entry in now["events"]]
        return {**now, "text": letter}, "\n".join([*shown(now), *history, "", "The letter was changed after it was kept as a draft." if letter is None else letter])
    return now, "\n".join(shown(now))


if __name__ == "__main__":
    sys.exit(main())
