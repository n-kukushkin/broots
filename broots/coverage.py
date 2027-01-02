"""What was planned, what was really checked, and which "nothing found" can be relied on. Explains every remark, changes nothing.

It reads only what the search log says: "- date | where | what was searched | result | next step" in family.md, or search-log.csv. Pages,
years and spellings are written inside that text; the words are described in broots/guides/start.md. What is not written counts as not done,
and only "scope: pages 1-39, 46-120 of 120, not read 40-45, page by page" (or "scope: whole book, page by page") can make a search complete. "All pages"
in free words never does: there are too many ways to say "not quite", and a program that guesses them wrong closes a search that is open. "Nothing found" never means "did not exist".
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

from .family import Record
from .names import PATRONYMIC, fold, name_words
from .research import open_case

UNITS = {"page": "pages?|pp?\\.", "frame": "frames?|images?|scans?", "folio": "folios?|leaves|leaf|sheets?", "entry": "entries|entry|records?|nos?\\."}
ONE = r"\d+(?:\s*[-\u2013\u2014]\s*\d+)?"
LISTED = re.compile(rf"(?<![^\W_])(?:{'|'.join(f'(?P<{unit}>{words})' for unit, words in UNITS.items())})\s*(?P<list>{ONE}(?:\s*(?:,|and|&)\s*{ONE})*)(?:\s+of\s+(?P<total>\d+))?", re.I)
ANY_UNIT = "pages?|frames?|images?|scans?|folios?|leaves|sheets?|entries|records?"
WHOLE = re.compile(rf"(?<!not )(?<!nearly )(?<!almost )\b(?:(?:all|every)\s+(?:(?P<total>\d+)\s+)?(?:the\s+)?(?:{ANY_UNIT})|(?:whole|entire|complete)\s+(?:book|volume|register|file|list)|cover to cover|read in full)\b", re.I)
EVERY_NAME = re.compile(r"(?<!not )\b(?:all|every) (?:entry|entries|names?|records?)\b", re.I)
SKIPPED, ILLEGIBLE = "skipped|skipping|except|without|not read|not filmed|missing|omitted|left out", "illegible|unreadable|faded|damaged|torn|blurred"
BEFORE = re.compile(rf"\b(?:(?P<skipped>{SKIPPED})|(?P<illegible>{ILLEGIBLE}))\b[\s:]*(?:(?:are|is|the)\s+)?$", re.I)
AFTER = re.compile(rf"^[\s(]*(?:(?:are|is|were|was)\s+)?(?:(?P<skipped>{SKIPPED})|(?P<illegible>{ILLEGIBLE}))\b(?!\s*:)", re.I)
PARTIAL = re.compile(rf"\b(?:partly|partial(?:ly)?|skimmed|not (?:all|every)|(?:some|several) (?:{ANY_UNIT}) (?:skipped|not read|missing)|(?:first|last) \d+ (?:{ANY_UNIT})|no (?:{ANY_UNIT}) (?:were |was )?(?:read|opened|viewed|checked|searched))\b", re.I)
BAD_READING = re.compile(rf"\b(?:{ILLEGIBLE})\b", re.I)
INDEX = re.compile(r"\b(?:index(?:es|ed)?|database|ocr|machine[- ](?:search|read)\w*|full[- ]text)\b", re.I)
AND_BOOK = re.compile(r"\b(?:and|then|checked against) the (?:book|original|register|pages)\b", re.I)
UNOPENED = re.compile(r"\b(?:not (?:yet )?(?:opened|read|viewed|seen)(?! in)|unopened|catalogu?e (?:entry |listing )?only|listed only|link only|snippet|search summary)\b", re.I)
REFUSED = r"blocked|refus\w+|captcha|access denied|no access|could not (?:open|load)|paywall|log-?in required|site (?:is |was )?down"
LOST = re.compile(r"\b(?:(?:marked |is |was )?(?:missing|lost|destroyed|burn[et]d?) in|volume[^.;]{0,30}\b(?:missing|lost|destroyed|burn[et]d?)|does not survive|not preserved)\b", re.I)
EMPTY = r"nothing|no[ _-](?:match|results?)\w*|not[ _-]found|none|negative|empty"
NOTHING = rf"{EMPTY}|found nothing|no\b"  # a bare "no" counts only at the start: "no Ann Oak"
KINDS = {"birth": r"births?|born|baptis\w*|christen\w*", "marriage": r"marriages?|married|weddings?|banns", "death": r"deaths?|died|burials?|buried"}
YEARS = re.compile(r"(?<![\w./-])(1[5-9]\d\d|20\d\d)(?:\s*[-\u2013\u2014]\s*(\d{4}|\d\d))?(?![\w/]|-\d|\.\d)")
STATED = re.compile(r"\bspellings?\s*:\s*([^;|.]+)", re.I)
DAY = re.compile(r"\d{4}-\d\d-\d\d")
# scope: pages 1-39, 46-120 of 120, not read 40-45, illegible 7, page by page
LIST = rf"{ONE}(?:\s*(?:,|and|&)\s*{ONE})*"
SCOPE = re.compile(rf"\bscope\s*:\s*(?:{'|'.join(f'(?P<{unit}>{words})' for unit, words in UNITS.items())})\s*(?P<read>{LIST}|none)\s+of\s+(?P<total>\d+)(?:\s*,\s*not read\s+(?P<skipped>{LIST}))?"
                   rf"(?:\s*,\s*illegible\s+(?P<illegible>{LIST}))?\s*,\s*(?P<method>page by page|index|machine search)(?![^\W_])", re.I)
WHOLE_SCOPE = re.compile(r"\bscope\s*:\s*whole book\s*,\s*page by page(?![^\W_])", re.I)  # where nobody numbered the pages
SCOPED = re.compile(r"\bscope\s*:[^;|]*", re.I)
HOW = "\"scope: pages 1-39, 46-120 of 120, not read 40-45, page by page\""
# Beside "scope:" free words cannot make a search larger, only smaller. A list of the words that do so never ends, so this is the list of those that do not: any other word leaves the search open.
PLAIN = set("a an the of in for to and with by at from on every name names all entry entries spelling spellings year years both either no nothing found none empty negative match matches result results other this such person people surname surnames family "
            "father mother parents parent son daughter child children wife husband brother sister widow widower".split())
MOST = 100_000  # a longer range of pages is a number of something else
LONG_AGO = 110  # years after which a person with no word about death is no longer taken as living


def form(word):
    """One spelling. The female ending of a family name is not another spelling."""
    word = fold(word)
    return word[:-1] if re.search(r"(?:ov|ev|in|yn|\u043e\u0432|\u0435\u0432|\u0438\u043d|\u044b\u043d)[a\u0430]$", word) else word


@lru_cache(maxsize=None)
def alike(a, b):
    """Close enough to be two spellings of one name."""
    if 8 * min(len(a), len(b)) < 3 * (len(a) + len(b)):
        return False
    match = SequenceMatcher(None, a, b)
    return match.quick_ratio() >= 0.75 and match.ratio() >= 0.75


def close_to(word, names):
    """The family names of the record that this word may be a spelling of."""
    return [name for name in names if alike(word, name)]


def overlap(some, others):
    return any(alike(a, b) for a in some for b in others)


@lru_cache(maxsize=None)
def family_name(name):
    words = name_words(name.partition(",")[0])
    if "," in name:
        return words[-1] if words else ""
    if len(words) < 2:
        return ""
    return words[0] if PATRONYMIC.fullmatch(words[-1]) else words[-1]


def backwards(text):
    """The first range that ends before it begins, "45-40". Nobody can say what it means, so it is never counted as nothing."""
    ends = ((item[0], *map(int, re.findall(r"\d+", item[0]))) for item in re.finditer(ONE, text or ""))
    return next((one[0] for one in ends if one[-1] < one[1]), "")


def numbers_in(text):
    found = set()
    for item in re.finditer(ONE, text or ""):
        first, *last = map(int, re.findall(r"\d+", item[0]))
        found |= set(range(first, min((last or [first])[0], first + MOST) + 1))
    return found


def stated_scope(text):
    """(what "scope:" says, why it is refused, the text without it). One strict form, so that no word has to be guessed."""
    said = SCOPE.search(text) or WHOLE_SCOPE.search(text)
    found = said or SCOPED.search(text)
    if not found:
        return None, "", text
    rest = text[:found.start()] + " ; " + text[found.end():]
    if not said or SCOPED.search(rest):
        return None, "its form is another one" if not said else "it is there twice", rest
    if said.re is WHOLE_SCOPE:
        return {"unit": None, "read": set(), "bad": {}, "total": 0, "book": True}, "", rest
    wrong = backwards(said[0])
    if wrong:
        return None, f"{wrong} runs backwards", rest
    unit, total = next(unit for unit in UNITS if said[unit]), int(said["total"])
    read, skipped, illegible = (numbers_in(said[part]) for part in ("read", "skipped", "illegible"))
    everything = read | skipped | illegible
    if not 0 < total < MOST or everything and not 1 <= min(everything) <= max(everything) <= total:
        return None, f"it names numbers outside 1-{total}", rest
    if read & skipped:
        return None, f"{spans(read & skipped)} are called read and not read", rest
    return {"unit": unit, "read": read, "bad": {why: numbers for why, numbers in (("skipped", skipped), ("illegible", illegible)) if numbers}, "total": total,
            "book": said["method"].casefold() == "page by page"}, "", rest


def pages(text):
    """({unit: read}, {unit: {why: pages}}, {unit: total}, the text without the lists)."""
    read, bad, total, rest, done = defaultdict(set), defaultdict(lambda: defaultdict(set)), {}, "", 0
    found = list(LISTED.finditer(text))
    for n, one in enumerate(found):
        unit, numbers, cut = next(unit for unit in UNITS if one[unit]), set(), None
        for item in re.finditer(ONE, one["list"]):
            first, *last = map(int, re.findall(r"\d+", item[0]))
            if numbers and 1500 <= first < 2100 and max(numbers) < 1500:  # "pages 3, 5, 1888": a year follows the list
                cut = one.start("list") + item.start()
                break
            if 0 <= (last or [first])[0] - first < MOST:
                numbers |= set(range(first, (last or [first])[0] + 1))
        before, after = BEFORE.search(text[done:one.start()]), AFTER.search(text[one.end():found[n + 1].start() if n + 1 < len(found) else len(text)])
        mark = before or after
        if mark:
            bad[unit]["skipped" if mark["skipped"] else "illegible"] |= numbers
        else:
            read[unit] |= numbers
        if one["total"]:
            total[unit] = max(total.get(unit, 0), int(one["total"]))
        rest += text[done:one.start()] + " \v "
        done = cut or one.end() + (after.end() if after and not before else 0)
    return read, bad, total, rest + text[done:]


@dataclass
class Visit:
    """One line of the search log, as far as this program can read it."""
    id: str
    date: str
    source: str
    what: str
    result: str
    next: str
    outcome: str  # found, nothing, partial, blocked, planned or unclear
    people: tuple = ()  # whom the search is for
    about: tuple = ()  # whose birth, marriage or death it looked for, where the line says so
    names: dict = field(default_factory=dict)  # spelling -> as written
    kinds: tuple = ()
    years: tuple = ()
    read: dict = field(default_factory=dict)
    bad: dict = field(default_factory=dict)
    total: dict = field(default_factory=dict)
    whole: bool = False
    every_name: bool = False
    partial: bool = False
    illegible: bool = False
    refused: bool = False
    lost: bool = False
    index: bool = False
    unopened: bool = False
    unclear: tuple = ()  # words that may limit what was read, or what is wrong with "scope:"


def outcome(result, blocker):
    said = result.casefold().strip(" .")
    if blocker or re.match(REFUSED, said):
        return "blocked"
    if not said or re.match(r"(?:planned|pending|to ?do|not (?:yet )?(?:searched|started))\b", said):
        return "planned"
    if re.match(r"partial|partly", said):
        return "partial"
    if re.match(NOTHING, said):
        return "nothing"
    if re.match(r"(?:found|match)", said):
        return "found"
    return "nothing" if re.search(rf"\b(?:{EMPTY})\b", said) else "unclear"


def name_index(case):
    """({family name: people}, {first name: people}). Made once: a tree has thousands of people."""
    family, given = defaultdict(dict), defaultdict(dict)
    for pid, person in case.people.items():
        for name in (person.name, *person.also):
            if family_name(name):
                family[form(family_name(name))][pid] = True
        if name_words(person.name):
            given[form(name_words(person.name)[0])][pid] = True
    return family, given


def visit(row, case, index):
    get = lambda name: " ".join((row.get(name) or "").split())
    source, result, blocker, goal = get("source_or_domain"), get("result_status"), get("blocker"), get("research_goal")
    what = "; ".join(filter(None, (get("query"), get("filters"))))
    said = "; ".join(filter(None, (what, result, blocker)))
    scope, wrong, said = stated_scope("; ".join(filter(None, (said, get("scope") and f"scope: {get('scope')}"))))
    read, bad, total, rest = pages(said)
    every, (surnames, given_names) = "; ".join((source, goal, said)), index
    one = Visit(get("search_id"), (DAY.match(get("timestamp")) or [""])[0], source, what, result, get("next_step"), outcome(result, blocker))
    one.read, one.total, one.bad = {unit: numbers for unit, numbers in read.items() if numbers}, total, {unit: dict(why) for unit, why in bad.items()}
    whole = WHOLE.search(said)
    numbered = whole and any(found.start() < whole.end() <= found.end() for found in LISTED.finditer(said))  # "all pages 10-90" are these pages, not the book
    one.whole = bool(whole) and not numbered
    if whole and whole["total"]:
        one.total["page"] = int(whole["total"])
    one.every_name, one.partial = bool(EVERY_NAME.search(said)), bool(PARTIAL.search(said)) or one.outcome == "partial"
    one.illegible, one.lost = bool(BAD_READING.search(rest)), bool(LOST.search(said))
    one.refused = bool(re.search(rf"\b(?:{REFUSED})\b", said, re.I))
    one.index = bool(INDEX.search(f"{source}; {said}")) and not AND_BOOK.search(said)
    one.unopened = bool(UNOPENED.search(said))
    one.kinds = tuple(kind for kind, words in KINDS.items() if re.search(rf"\b(?:{words})\b", f"{source}; {goal}; {what}", re.I))
    lists = STATED.search(rest)
    rest_of_what = STATED.sub(" ", pages(what)[3])
    spans = YEARS.findall(rest_of_what) or YEARS.findall(source)
    one.years = tuple((int(a), int(b if len(b) == 4 else a[:2] + b) if b else int(a)) for a, b in spans)
    for item in re.split(r",|/|&|\band\b|\bor\b", lists[1]) if lists else []:
        item = item.strip(" \"'")
        if not item.strip() or re.match(r"[a-z0-9]", item):
            break
        item = " ".join(word for word in item.partition("\v")[0].split() if not word.islower())  # "Vale only on page 1": the small words are weighed below
        if item:
            one.names[form(item.split()[-1])] = item
    if not one.names:  # no list: the family names of the record, and words close to them, that stand in the line
        for word in re.findall(r"[^\W\d_]+", "; ".join((goal, rest))):
            if not word.islower() and close_to(form(word), surnames):
                one.names[form(word)] = word
    if scope:  # this alone says what was read
        one.whole, one.index, unit = not scope["unit"], one.index or not scope["book"], scope["unit"]
        one.read, one.bad, one.total = ({unit: found} if unit and found else {} for found in (scope["read"], scope["bad"], scope["total"]))
        smaller = dict.fromkeys(beside(rest, one, case) + ["another list of pages"] * bool(read or bad))
        one.unclear = (f"beside \"scope:\" stands {', '.join(smaller)}; a place belongs to the name of the book, a remark to the last column",) if smaller else ()
    elif wrong:
        one.whole, one.unclear = False, (f"\"scope:\" cannot be read, {wrong}",)
    elif one.whole or one.read:
        one.unclear = ("what was read is told in free words",)
    named = [pid for pid in re.split(r"[;,\s]+", row.get("target_person_ids") or "") + re.findall(r"\bP-\d+\b", every) if pid in case.people]
    if not named:
        text = fold(every)
        by_name = list(dict.fromkeys(pid for tried in one.names for name in close_to(tried, surnames) for pid in surnames[name]))
        full = [pid for pid in by_name if any(re.search(rf"\b{re.escape(' '.join(name_words(name)))}\b", text) for name in (case.people[pid].name, *case.people[pid].also))]
        named = full or list(by_name)
    one.people = tuple(dict.fromkeys(named))
    # "birth of Ann" says whose record was wanted, who may be another person than the one the search is for
    given = {form(word) for word in re.findall(rf"\b(?:{'|'.join(KINDS.values())}) of ([^\W\d_]+)", every, re.I)}
    kin = {form(family_name(case.people[pid].name)) for pid in one.people} - {""}
    one.about = tuple(pid for name in sorted(given) for pid in given_names.get(name, ()) if not kin or form(family_name(case.people[pid].name)) in kin)
    return one


def beside(text, one, case):
    """The words beside "scope:" that are neither names, years and events nor PLAIN words."""
    names = {word for pid in case.people for name in (case.people[pid].name, *case.people[pid].also) for word in name_words(name)} | {fold(word) for name in one.names.values() for word in re.findall(r"[^\W\d_]+", name)}
    places = {fold(word) for word in re.findall(r"[^\W\d_]+", one.source) if word.istitle()}
    text = YEARS.sub(" ", re.sub(rf"\b(?:[PSALCR]-\d+|{DAY.pattern}|{'|'.join(KINDS.values())}|not[ _-]found|no[ _-](?:match|results?)\w*|(?:volume|vol|film|roll)\.? \d+)\b|\bor (?=[^\W\d_])(?-i:(?![a-z]))", " ", text, flags=re.I))
    return [word for word in re.findall(r"\w+", text) if fold(word) not in PLAIN and not (not word.islower() and (fold(word) in names or fold(word) in places or any(alike(form(word), known) for known in map(form, names))))]


def spans(numbers):
    """"3, 5-9" for a set of numbers."""
    out = []
    for n in sorted(numbers):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def joined(visits):
    """All visits to one source taken together."""
    opened = [one for one in visits if one.outcome not in ("planned", "blocked") and not one.unopened]
    units = {}
    for unit in sorted({unit for one in opened for unit in (*one.read, *one.bad, *one.total)}):
        read, sure, doubted, bad, total = set(), set(), set(), defaultdict(set), max((one.total.get(unit, 0) for one in opened), default=0)
        for one in opened:
            spoiled = set().union(*one.bad.get(unit, {}).values())
            read |= one.read.get(unit, set()) - spoiled
            doubted |= one.read.get(unit, set()) - spoiled if one.unclear or one.partial else set()
            sure |= one.read.get(unit, set()) - spoiled if not (one.unclear or one.partial) else set()
            for why, numbers in one.bad.get(unit, {}).items():
                bad[why] |= numbers
        for one in opened:  # a later "all pages" read what an earlier visit left
            if one.whole and not one.bad.get(unit) and not one.unclear and not one.partial:
                sure |= set().union(*bad.values()) if bad else set()
                read |= set().union(*bad.values()) if bad else set()
        left = {why: numbers - read for why, numbers in bad.items() if numbers - read}
        expected = set(range(1, total + 1)) if total else set(range(min(read), max(read) + 1)) if read else set()
        units[unit] = {"read": spans(read), "total": total or None, "gaps": spans(expected - read - set().union(set(), *left.values())),
                       "complete": bool(total) and expected <= sure, **({"unsure": spans(doubted - sure)} if doubted - sure else {}), **{why: spans(numbers) for why, numbers in left.items()}}
    whole = any(one.whole and not one.unclear and not one.partial for one in opened) and not any(one.get("skipped") or one.get("illegible") for one in units.values())
    complete = whole or any(one["complete"] and not (one.get("skipped") or one.get("illegible")) for one in units.values())
    part = not complete and bool(units or any(one.partial or one.illegible for one in opened))
    return {"source": visits[0].source, "searches": [one.id for one in visits], "opened": bool(opened), "complete": complete, "in_part": part, "unclear": [f"{one.id}: {', '.join(one.unclear)}" for one in opened if one.unclear] if not complete else [],
            "index_only": bool(opened) and all(one.index for one in opened), "years": sorted({span for one in opened for span in one.years}), "units": units}


def whole(visits):
    """These visits together read every page."""
    return bool(visits) and joined(visits)["complete"]


def in_years(visits):
    return {year for one in visits for first, last in one.years for year in range(first, last + 1)}


def known_spellings(case, people):
    found = {}
    for pid in people:
        for name in (case.people[pid].name, *case.people[pid].also):
            if family_name(name):
                word = family_name(name)
                found.setdefault(form(word), next((w for w in re.findall(r"[^\W\d_]+", name) if fold(w) == word), word))
    return found


def clusters(forms):
    out = []
    for one in sorted(forms):
        near = next((group for group in out if any(alike(one, other) for other in group)), None)
        near.add(one) if near else out.append({one})
    return out


def dated(case, person, kind):
    """(first year, last year, event) for each date of this event; an end nobody knows is the other end."""
    for event in case.by[person][kind] + (case.by[person]["christening"] if kind == "birth" else []):
        if event.date and event.standing != "refuted":
            first, last = event.date.first or event.date.last, event.date.last or event.date.first
            yield first.year, last.year, event


class Coverage:
    def __init__(self, case, rows):
        self.case = case
        index = name_index(case)
        self.visits = [visit(row, case, index) for row in rows]
        by_source = defaultdict(list)
        for one in self.visits:
            by_source[" ".join(re.findall(r"\w+", fold(one.source))) or one.id].append(one)
        self.sources = [joined(visits) for visits in by_source.values()]
        self.found_on = {}  # a source of the record -> the day a search line first found it
        for row, one in zip(rows, self.visits):
            if one.outcome in ("found", "partial") and one.date:
                for ref in re.findall(r"\b[SA]-\d+\b", f"{one.result}; {row.get('artifact_ids') or ''}"):
                    self.found_on[ref] = min(one.date, self.found_on.get(ref, one.date))
        self.negative, self.recheck, self.left, self.unchecked = [], [], [], []
        for state, visits in zip(self.sources, by_source.values()):
            self.judge(state, visits)
        self.plan()
        self.limits()

    def judge(self, state, visits):
        """One verdict for the empty searches of one source that looked for the same names."""
        groups = []
        for one in (one for one in visits if one.outcome == "nothing"):
            group = next((g for g in groups if not one.names or not all(other.names for other in g) or any(overlap(other.names, one.names) for other in g)), None)
            group.append(one) if group else groups.append([one])
        for group in groups:
            people = tuple(dict.fromkeys(pid for one in group for pid in one.people))
            names = {key: word for one in group for key, word in one.names.items()}
            # pages that somebody read while looking for another name were not read for this one
            same = [one for one in visits if not names or not one.names or one.every_name or overlap(one.names, names)]
            if any(not one.index and not one.unopened and one.outcome not in ("planned", "blocked") for one in same):
                same = [one for one in same if not one.index]  # once somebody opened the book, only the book counts
            state = joined(same)
            tried = {key: word for one in same if one.outcome not in ("planned", "blocked") and not one.unopened for key, word in one.names.items() if overlap([key], names)}
            years, paged = in_years(group), in_years([one for one in same if one.whole or one.read])
            parts = self.by_year(same, years)
            every_page = all(whole([one for one in here if one.every_name]) for here in parts.values())  # in each year, not only in one of them
            reasons = []
            if all(one.unopened for one in group):
                reasons.append("the source was only found, not opened")
            if any(one.lost for one in group) and not state["complete"]:
                reasons.append("the record, or a part of it, is missing or lost: what is not there was not read")
            if all(one.index for one in group) and (state["index_only"] or not state["opened"]):
                reasons.append("it was an index or a machine search, not the book")
            if not state["complete"]:
                left = [f"{unit}: {why} {one[why]}" for unit, one in state["units"].items() for why in ("gaps", "skipped", "illegible") if one.get(why)]
                if left or not state["unclear"]:
                    reasons.append("not every page was read: " + "; ".join(left) if left else "it is not said that every page was read")
                if state["unclear"]:
                    reasons.append(f"it is not certain what was read [{'; '.join(state['unclear'])}]. If every page was read, say it in the form {HOW}")
            elif years and paged and not years <= paged:
                reasons.append(f"no pages are stated for the years {spans(years - paged)}")
            if any(one.illegible for one in group) and not any(one.get("illegible") for one in state["units"].values()):
                reasons.append("something was illegible")
            if any(one.refused for one in group):
                reasons.append("the site or the archive refused")
            if not every_page:
                if not tried:
                    reasons.append("no spelling of the name is stated")
                for cluster in clusters(tried):
                    if len(cluster) == 1:
                        reasons.append(f"only one spelling was tried: {tried[min(cluster)]}")
                if tried and set(names) - set(tried):
                    reasons.append(f"not looked for in the book itself: {', '.join(sorted(names[key] for key in set(names) - set(tried)))}")
            if state["complete"]:
                reasons += self.halves(parts, tried)
            missed = self.outside(tuple(dict.fromkeys(pid for one in group for pid in one.about or one.people)), {kind for one in group for kind in one.kinds}, years)
            reasons += [f"the years do not cover the {kind} of {self.case.name(pid)}: {event.shown()}" for pid, kind, event in missed]
            if not years and not state["units"] and not any(one.whole or one.every_name for one in group):
                reasons.append("no scope is stated: neither years nor pages")
            ids = [one.id for one in group]
            self.negative.append({"searches": ids, "source": state["source"], "people": list(people), "looked_for": sorted(names.values()),
                                  "years": spans(years), "reliable": not reasons, "reasons": reasons})
            self.again(group, people, tried, missed, {kind for one in group for kind in one.kinds}, years)

    def by_year(self, visits, years):
        """{years: the visits that hold them}. Years that the same visits hold are one question."""
        held = defaultdict(set)
        for year in sorted(years):
            held[tuple(at for at, one in enumerate(visits) if not one.years or any(first <= year <= last for first, last in one.years))].add(year)
        return {frozenset(some): [visits[n] for n in at] for at, some in held.items()} or {frozenset(): visits}

    def halves(self, parts, tried):
        """What the visits read only together: one spelling here and another there, one year here and another there."""
        short, late = set(), set()
        for years, here in parts.items():
            if not whole(here):
                late |= years
            else:
                short |= {word for key, word in tried.items() if not whole([one for one in here if key in one.names or one.every_name])}
        return [f"not every page was read for the years {spans(late)}"] * bool(late) + [f"not every page was read for the spelling {', '.join(sorted(short))}"] * bool(short)

    def outside(self, people, kinds, years):
        """Events whose possible years the searched years do not hold. With several people of one name, one covered event is enough."""
        missed, covered = [], False
        for kind in sorted(kinds) if years else []:
            for pid in people:
                for first, last, event in dated(self.case, pid, kind):
                    if set(range(first, last + 1)) <= years:
                        covered = True
                    else:
                        missed.append((pid, kind, event))
        return [] if covered and len(people) > 1 else missed

    def again(self, group, people, tried, missed, kinds, years):
        """What has become known that the empty search did not use."""
        ids, day = [one.id for one in group], max(one.date for one in group)

        def since(refs):
            """The day the sources of a statement were found, if all of them were found after this search."""
            days = [self.found_on.get(ref, "") for ref in refs]
            return min(days) if day and days and all(found > day for found in days) else ""

        def add(kind, what, found=""):
            self.recheck.append({"searches": ids, "kind": kind, "what": what, "found": found, "source": group[0].source})

        every_name = any(one.every_name for one in group)
        for key, word in known_spellings(self.case, people).items():
            if tried and key not in tried and not every_name:
                add("spelling", f"the spelling {word} is known and was not tried")
        later = [(pid, kind, event) for kind in sorted(kinds) if years for pid in people for first, last, event in dated(self.case, pid, kind)
                 if since(event.sources) and not set(range(first, last + 1)) <= years]
        for pid, kind, event in {(pid, kind, event.id): (pid, kind, event) for pid, kind, event in missed + later}.values():
            add("date", f"the {kind} of {self.case.name(pid)} is given as {event.date.text}, which the years searched do not hold", since(event.sources))
        where = fold(" ".join(f"{one.source} {one.what}" for one in group))
        for pid in people:
            for events in self.case.by[pid].values():
                for event in events:
                    if event.place and since(event.sources) and event.standing != "refuted" and fold(event.place.split(",")[0]) not in where:
                        add("place", f"a place of {self.case.name(pid)} came to light: {event.place}", since(event.sources))
        about = defaultdict(list)
        for ref, one in self.case.sources.items():
            for pid in one.people:
                about[pid].append(ref)
        for pid in self.case.people:
            found = since(about.get(pid, []))
            if found and overlap(known_spellings(self.case, [pid]), tried):
                add("person", f"{self.case.name(pid)} came to light after this search", found)

    def plan(self):
        """What is still open, in the order of the log and of the people. Not ranked."""
        def add(kind, what, searches=(), people=()):
            self.left.append({"kind": kind, "what": what, "searches": list(searches), "people": list(people)})

        for one in self.visits:
            line = ", ".join(filter(None, (one.source, one.what)))
            if one.outcome == "planned":
                add("no result", line, [one.id], one.people)
            elif one.outcome == "blocked":
                add("blocked", f"{line}: {one.result or 'blocked'}", [one.id], one.people)
            elif one.unopened and one.outcome != "nothing":
                add("not opened", line, [one.id], one.people)
            if one.next:
                add("next step", one.next, [one.id], one.people)
        searched = {(pid, kind) for one in self.visits if one.outcome not in ("planned", "blocked") and not one.unopened for pid in (*one.people, *one.about) for kind in one.kinds}
        married = {pid: link for (kind, a, b), link in self.case.links.items() if kind == "spouse-of" for pid in (a, b)}
        parents = {a for (kind, a, b) in self.case.links if kind == "parent-of"}
        long_ago = date.today().year - LONG_AGO
        for pid, person in self.case.people.items():
            born = [last for _, last, _ in dated(self.case, pid, "birth")]
            old = any(last < long_ago for last in born)
            if person.living == "living" or person.living != "deceased" and born and not old:  # perhaps still alive
                continue
            expected = ["birth"] + ["marriage"] * (pid in married or pid in parents) + ["death"] * (person.living == "deceased" or old)
            for kind in expected:
                found = any(event.sources for event in self.case.by[pid][kind] + (self.case.by[pid]["christening"] if kind == "birth" else []))
                if not found and (pid, kind) not in searched:
                    add("record", f"{self.case.name(pid)}: the {kind} record was neither found nor searched", people=[pid])

    def limits(self):
        for why, visits in (("results this program cannot read as found or nothing", [one for one in self.visits if one.outcome == "unclear"]),
                            ("empty searches tied to no person, so their years were compared with nothing", [one for one in self.visits if one.outcome == "nothing" and not one.people]),
                            ("empty searches that do not say births, marriages or deaths, so their years were compared with nothing", [one for one in self.visits if one.outcome == "nothing" and not one.kinds])):
            if visits:
                self.unchecked.append(f"{len(visits)} {why}: {', '.join(one.id for one in visits[:5])}")
        self.unchecked += ["whether a line of the log is true, and searches that nobody wrote down",
                           "spellings of given names; spellings nobody has written into the record",
                           "pages of one source are joined by its name: give two volumes two names, and a new name to look for means reading again"]

    def only(self, person):
        mine = {one.id for one in self.visits if person in one.people}
        self.sources = [one for one in self.sources if mine & set(one["searches"])]
        self.negative = [one for one in self.negative if mine & set(one["searches"])]
        self.recheck = [one for one in self.recheck if mine & set(one["searches"])]
        self.left = [one for one in self.left if person in one["people"] or mine & set(one["searches"])]
        return self


def rows_of(case):
    """A tree keeps no searches: they stay in the family.md beside it."""
    place = Path(case.place)
    if not case.searches and place.is_dir() and (place / "people.csv").is_file():
        for path in (place / "family.md", place.parent / "family.md"):
            if path.is_file():
                return Record(path).search_rows()
    return case.searches


def described(state):
    units = [f"{unit} {one['read'] or 'none'}" + (f" of {one['total']}" if one["total"] else "") + "".join(f", {why} {one[why]}" for why in ("gaps", "skipped", "illegible") if one.get(why))
             for unit, one in state["units"].items()]
    scope = [spans({year for a, b in state["years"] for year in range(a, b + 1)}), *units,
             "all pages" if state["complete"] and not units else "not every page" if state["in_part"] and not units else "", "index only" if state["index_only"] else ""]
    return f"{state['source']}: {'; '.join(filter(None, scope)) or 'no scope stated'} [{', '.join(state['searches'])}]"


def report(found, most=40):
    def section(title, lines, empty="none"):
        more = [f"  {len(lines) - most} more: use --all, or --person P-1 for one person."] if len(lines) > most else []
        return ["", f"{title}: {len(lines) or empty}", *lines[:most], *more]

    unreliable = [one for one in found.negative if not one["reliable"]]
    line = lambda one: f"  {one['source']}: nothing for {', '.join(one['looked_for']) or 'no name stated'}{', ' + one['years'] if one['years'] else ''} [{', '.join(one['searches'])}]"
    out = [f"Searches: {len(found.visits)}. Sources: {len(found.sources)}. Empty results: {len(found.negative)}, of them not to rely on: {len(unreliable)}."]
    out += section("Sources opened", [f"  {described(one)}" for one in found.sources if one["opened"]])
    out += section("Read only in part", [f"  {described(one)}" for one in found.sources if one["in_part"]])
    out += section("Empty results not to rely on", [line(one) + "".join(f"\n    - {why}" for why in one["reasons"]) for one in unreliable])
    out += section("Empty within the stated scope, which is not proof that there was nothing", [line(one) for one in found.negative if one["reliable"]])
    out += section("Look again", [f"  {one['source']} [{', '.join(one['searches'])}]: {one['what']}" + (f" (found {one['found']})" if one["found"] else "") for one in found.recheck])
    out += section("Left to do, not ranked", [f"  {one['kind']}: {one['what']}" + (f" [{', '.join(one['searches'])}]" if one["searches"] else "") for one in found.left])
    return "\n".join(out + ["", "Not checked:"] + [f"  {why}" for why in found.unchecked])


def as_data(found):
    return {"searches": [asdict(one) | {"read": {unit: spans(n) for unit, n in one.read.items()},
                                         "bad": {unit: {why: spans(n) for why, n in whys.items()} for unit, whys in one.bad.items()}} for one in found.visits],
            "sources": found.sources, "negative": found.negative, "look_again": found.recheck, "left": found.left, "not_checked": found.unchecked}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots coverage", description=__doc__.splitlines()[0])
    parser.add_argument("place", nargs="?", help="family.md, a folder of registers or a folder with a tree (default: this folder)")
    parser.add_argument("--notebook", help="trial snapshot of search coverage, excluding questions and reviews")
    parser.add_argument("--person", help="only what concerns this person_id")
    parser.add_argument("--all", action="store_true", help="show every line, not the first 40 of each part")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.notebook is not None and args.place is not None:
        parser.error("choose a place or --notebook")
    try:
        if args.notebook is None:
            case = open_case("." if args.place is None else args.place)
        else:
            from .csv_adapter import coverage_rows
            from .migrate import read_notebook
            from .research import from_tables

            case = from_tables(coverage_rows(read_notebook(args.notebook)), args.notebook)
            print("Trial search coverage only. Questions, contradictions, date notes, expected documents, "
                  "reviews and dependency edges are not assessed.", file=sys.stderr)
        if args.person and args.person not in case.people:
            raise ValueError(f"no person {args.person}")
        found = Coverage(case, rows_of(case))
        if args.person:
            found.only(args.person)
    except (OSError, ValueError) as error:
        print(f"broots coverage: {error}", file=sys.stderr)
        return 2
    print(json.dumps(as_data(found), ensure_ascii=False, indent=1) if args.json else report(found, sys.maxsize if args.all else 40))
    return 0


if __name__ == "__main__":
    sys.exit(main())
