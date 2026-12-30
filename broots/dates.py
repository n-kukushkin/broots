"""One reading of a date for every program: the first and the last day it can mean, and how sure that is.

A date in a family record is seldom a day. "1860" is a year, "before 1888" has one end, "about 1860" has none, and "3 March 1881" in a Russian
book lies twelve days away from the same words in a German one. Whatever cannot be read whole is called unread. It is never guessed at.
"""
import re
from calendar import monthrange
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from functools import lru_cache

ABOUT = 5  # years on each side of "about". A working assumption, so nothing is called impossible because of it
DAY = timedelta(1)
STYLES = 13  # days between the old and the new calendar, at most, in the years families can reach

# Beginnings of the names of months: English, Spanish, Italian, French, German, Portuguese, and Russian as codes. "jui" is told apart below.
STEMS = [stems.split() for stems in (
    "jan ene gen gin j\u00e4n \u044f\u043d\u0432", "feb fev f\u00e9v \u0444\u0435\u0432", "mar m\u00e4r \u043c\u0430\u0440", "apr abr avr \u0430\u043f\u0440", "may mai mag \u043c\u0430\u0439 \u043c\u0430\u044f",
    "jun giu juin \u0438\u044e\u043d", "jul lug juil \u0438\u044e\u043b", "aug ago aou ao\u00fb \u0430\u0432\u0433", "sep set \u0441\u0435\u043d", "oct okt ott out \u043e\u043a\u0442", "nov \u043d\u043e\u044f", "dec dic dez d\u00e9c \u0434\u0435\u043a")]
SHAMSI = "farvardin ordibehesht khordad tir mordad shahrivar mehr aban azar dey bahman esfand".split()
HIJRI = [r"muharram", r"safar", r"rabi.?(?:al.?awwal|i)", r"rabi.?(?:al.?thani|al.?akhir|ii)", r"jumada.?(?:al.?awwal|al.?ula|i)", r"jumada.?(?:al.?thani|al.?akhira|ii)",
         r"rajab", r"sha.?ban", r"ramadan", r"shawwal", r"dhu.?al.?qa.?da.?h?", r"dhu.?al.?hijja.?h?"]
CALENDARS = [("shamsi", r"solar hijri|\bshamsi\b|\bjalali\b|\bs\.?h\.?(?!\w)"), ("hijri", r"\blunar hijri\b|\bhijri\b|\ba\.?h\.?(?!\w)"),
             ("julian", r"@#djulian@|\bjulian\b|\bold style\b|\bo\.?s\.?(?!\w)"), ("gregorian", r"@#dgregorian@|\bgregorian\b|\bnew style\b|\bn\.?s\.?(?!\w)"),
             ("other", r"@#d[^@]*@|\bhebrew\b|\bfrench_r\b|\brumi\b|\bb\.?c\.?(?!\w)|\bbce\b")]
NEAR = r"(?:about|abt|around|approximately|approx|circa|ca|c|cal|calculated|est|estimated|probably|perhaps|\u043e\u043a\u043e\u043b\u043e|\u043e\u043a)\b\.?\s*|~\s*"
BEFORE = r"(?:before|bef|\u0434\u043e)\b\.?\s*"
AFTER = r"(?:after|aft|\u043f\u043e\u0441\u043b\u0435)\b\.?\s*"


@dataclass(frozen=True)
class Span:
    """The first and the last day a date can mean. An end that nobody knows is None."""
    first: date = None
    last: date = None
    about: bool = False       # rests on the assumed margin of "about"
    calendar: str = ""        # empty: the record does not say
    text: str = ""
    unread: bool = False      # there is a date, and this program does not understand it
    margin: bool = field(default=False, compare=False)  # ABOUT years were added on each side

    def __bool__(self):
        return bool(self.first or self.last)

    @property
    def day(self):
        return self.first is not None and self.first == self.last

    def written(self):
        """The date as it was written, without the years that "about" adds on each side. Only good for a question, never for a conflict."""
        return replace(self, first=self.first + ABOUT * 365 * DAY, last=self.last - ABOUT * 365 * DAY, margin=False) if self.margin else self

    def loose(self):
        """The same date if its calendar was the other one. Only a date that names no calendar needs it."""
        if self.calendar or not self or (self.last or self.first).year < 1582 or (self.first or self.last).year > 1930:
            return self
        return replace(self, first=self.first and self.first - STYLES * DAY, last=self.last and self.last + STYLES * DAY)


NONE = Span()


def julian(year, month, day):
    a = (14 - month) // 12
    y, m = year + 4800 - a, month + 12 * a - 3
    return date.fromordinal(day + (153 * m + 2) // 5 + 365 * y + y // 4 - 32083 - 1721425)


def hijri(year, month, day):
    """By the arithmetical calendar. The month began when somebody saw the moon, so the real day may lie up to two days away."""
    return date.fromordinal(day + (59 * (month - 1) + 1) // 2 + (year - 1) * 354 + (3 + 11 * year) // 30 + 1948439 - 1721425)


def shamsi(year, month, day):
    """The year begins on 20, 21 or 22 March."""
    return date(year + 621, 3, 21) + (31 * min(month - 1, 6) + 30 * max(month - 7, 0) + day - 1) * DAY


MAKE = {"julian": (julian, 0), "hijri": (hijri, 2), "shamsi": (shamsi, 1)}


def whole(calendar, year, month=0, day=0):
    """Year, month or day of a calendar as (first, last)."""
    if calendar not in MAKE:
        return (date(year, month or 1, day or 1), date(year, month or 12, day or monthrange(year, month or 12)[1]))
    make, doubt = MAKE[calendar]
    if month > 12 or day > 31 or calendar == "hijri" and day > 30:
        raise ValueError("no such day")
    first = make(year, month or 1, day or 1)
    last = first if day else (make(year, month + 1, 1) if 0 < month < 12 else make(year + 1, 1, 1)) - DAY
    return first - doubt * DAY, last + doubt * DAY


def month_of(word, calendar):
    if calendar == "shamsi" and word in SHAMSI:
        return SHAMSI.index(word) + 1
    if calendar == "hijri":
        return next((n for n, name in enumerate(HIJRI, 1) if re.fullmatch(name, word)), 0)
    return next((n for n, stems in enumerate(STEMS, 1) if any(word.startswith(stem) for stem in stems)), 0)


def simple(text, calendar):
    """One date without "before", "about" and the like, as (first, last), or None."""
    text = text.strip(" .,")
    if found := re.fullmatch(r"(\d{3,4})-(\d\d)(?:-(\d\d))?", text):
        return whole(calendar, *(int(part or 0) for part in found.groups()))
    if found := re.fullmatch(r"(\d{1,2})([./-])(\d{1,2})\2(\d{3,4})", text):
        a, b, year = int(found[1]), int(found[3]), int(found[4])
        both = [whole(calendar, year, month, day) for day, month in {(a, b), (b, a)} if month <= 12]
        if found[2] == "." and b <= 12:  # nobody writes the month first with full stops
            both = [whole(calendar, year, b, a)]
        return (min(one[0] for one in both), max(one[1] for one in both)) if both else None
    if found := re.fullmatch(r"(\d{3,4})", text):
        return whole(calendar, int(text))
    if found := re.fullmatch(r"(\d{3})0s", text):
        return whole(calendar, int(found[1]) * 10)[0], whole(calendar, int(found[1]) * 10 + 9)[1]
    if found := re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th) century", text):
        return whole(calendar, int(found[1]) * 100 - 99)[0], whole(calendar, int(found[1]) * 100)[1]
    found = (re.fullmatch(r"(?:(?P<day>\d{1,2})(?:st|nd|rd|th)?\.?\s+(?:de\s+|of\s+)?)?(?P<month>[^\W\d][^\d]*?)\.?,?\s+(?:de\s+)?(?P<year>\d{3,4})(?:/(?P<dual>\d{2}))?", text)
             or re.fullmatch(r"(?P<month>[^\W\d]+)\.?\s+(?P<day>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<year>\d{4})(?P<dual>)", text))
    month = found and month_of(found["month"], calendar)
    if not month:
        return None
    first, last = whole(calendar, int(found["year"]), month, int(found["day"] or 0))
    if found["dual"]:  # "2 February 1732/33": the year began in March
        last = whole(calendar, int(found["year"]) + 1, month, int(found["day"] or 0))[1]
    return first, last


@lru_cache(maxsize=50_000)  # a family has far fewer different dates than events
def of(text):
    """The Span of a date as people and as GEDCOM write it."""
    text = " ".join(str(text or "").split())
    if not text or not re.search(r"\d", text):
        return Span(text=text, unread=bool(text) and text.casefold() not in ("yes", "y", "unknown", "?"))
    try:
        return replace(read(text), text=text)
    except (ValueError, OverflowError):
        return Span(text=text, unread=True)


def read(text):
    lost = Span(unread=True)
    rest = (text.partition("=")[2] or text).casefold()
    calendar = next((name for name, words in CALENDARS if re.search(words, rest)), "")
    if calendar == "other":
        return lost
    for _, words in CALENDARS:
        rest = re.sub(words, " ", rest)
    aside = " ".join(re.findall(r"\(([^()]*)\)", rest))
    rest = " ".join(re.sub(r"\([^()]*\)", " ", rest).split())
    rest = re.sub(r"^int\b\.?\s*", "", rest)
    about = bool(re.search(r"\?|\bage|calc|estim|approx|prob|guess", aside)) or rest.endswith("?")
    rest = rest.rstrip("? ")
    if found := re.fullmatch(r"(?:between|bet\.?|from)\s+(.+?)\s+(?:and|to|-)\s+(.+)|(.+?)\s+(?:or|to|[-\u2013\u2014])\s+(.+)|(\d{3,4})\s?[-\u2013\u2014/]\s?(\d{4})", rest):
        a, b = [part for part in found.groups() if part]
        first, last = simple(a, calendar), simple(b, calendar)
        if not first and last and re.fullmatch(r"\d{1,2}|(?:\d{1,2}\s+)?[^\W\d]+", a):  # "between 3 and 5 May 1890", "May to June 1890"
            first = simple(f"{a} {' '.join(b.split()[1:] if a.isdigit() else b.split()[-1:])}", calendar)
        return Span(min(first[0], last[0]), max(first[1], last[1]), about, calendar) if first and last else lost
    if found := re.fullmatch(rf"(?:{BEFORE})(.+)", rest):
        one = simple(found[1], calendar)
        return Span(None, one[0] - DAY, about, calendar) if one else lost
    if found := re.fullmatch(rf"(?:{AFTER})(.+)", rest):
        one = simple(found[1], calendar)
        return Span(one[1] + DAY, None, about, calendar) if one else lost
    if found := re.fullmatch(r"(?:by|until|to)\s+(.+)", rest):
        one = simple(found[1], calendar)
        return Span(None, one[1], about, calendar) if one else lost
    if found := re.fullmatch(r"(?:from|since)\s+(.+)", rest):
        one = simple(found[1], calendar)
        return Span(one[0], None, about, calendar) if one else lost
    near = re.match(NEAR, rest)
    one = simple(rest[near.end():] if near else rest, calendar)
    if not one:
        return lost
    if near or about:
        return Span(max(one[0], date(ABOUT + 1, 1, 1)) - ABOUT * 365 * DAY, one[1] + ABOUT * 365 * DAY, True, calendar, margin=True)
    return Span(*one, False, calendar)


def years(a, b):
    """Full years from day a to day b, below zero if b comes first."""
    return b.year - a.year - ((b.month, b.day) < (a.month, a.day))


def least(a, b):
    """The fewest full years there can be from a to b, or None if an end is not known."""
    return years(a.last, b.first) if a.last and b.first else None


def most(a, b):
    return years(a.first, b.last) if a.first and b.last else None


def surely_before(a, b):
    return bool(a.last and b.first and a.last < b.first)


def apart(a, b):
    """Two statements of one date that cannot both be true."""
    return surely_before(a, b) or surely_before(b, a)
