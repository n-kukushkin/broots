"""Who recorded an event, in this place and at this time, and where the record is now. Or that broots does not know it.

    broots where PLACE [--date DATE] [--event birth] [--religion Catholic] [--json]

The rows are in holders.json of the modules: one row is one place, one stretch of time and one keeper, with the page that says so. An empty
year means "not known", never "always": beyond the known end a row is only possible. "to": "now" needs a page that says the office works today. Nothing is worked out from a neighbouring place, and a town that no row names is said to be unknown.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

from . import dates

MODULES = Path(__file__).resolve().parent / "modules"
SAME = {"baptism": "birth", "burial": "death", "christening": "birth"}
CHRISTIAN = {"christian", "catholic", "roman catholic", "lutheran", "protestant", "evangelical", "reformed", "orthodox", "greek catholic"}
MUSLIM = {"muslim", "shia", "sunni", "islam"}
FIELDS = {"id": str, "country": str, "place": str, "names": list, "except": list, "rank": int, "from": str, "to": str, "held_by": str, "events": list, "religion": str, "keeper": str,
          "where_now": str, "sources": list, "caution": bool, "not_known": str, "basis": list, "checked": str}


def plain(text):
    """Letters without marks, small: with or without the dots over the o it is one place."""
    text = "".join(char for char in unicodedata.normalize("NFKD", str(text)) if not unicodedata.combining(char)).casefold()
    return " ".join(re.findall(r"[^\W_]+", text.translate({0x131: "i", 0x259: "a"})))


def rows(folder=MODULES):
    return [{**row, "module": path.parent.name} for path in sorted(Path(folder).glob("*/holders.json")) for row in json.loads(path.read_text(encoding="utf-8"))]


def problems(found, sources=None):
    """What is wrong with rows, for the tests and for people who write a module."""
    wrong, seen = [], set()
    for row in found:
        number = row.get("id", "?")
        wrong += [f"{number}: {field} is missing or of another kind" for field, kind in FIELDS.items() if not isinstance(row.get(field), kind)]
        if number in seen:
            wrong.append(f"{number}: is there twice")
        seen.add(number)
        wrong += [f"{number}: \"{end}\" must be a year, a month or a day" for end in ("from", "to") if row.get(end) and (end, row[end]) != ("to", "now") and not re.fullmatch(r"\d{4}(-\d\d){0,2}", row[end])]
        if row.get("to") == "now" and not any("today" in one.get("says", "") for one in row.get("basis") or []):
            wrong.append(f"{number}: \"to\": \"now\" needs a page that says the office works today")
        if not row.get("names") or not row.get("events"):
            wrong.append(f"{number}: it needs names of the place and events")
        if not row.get("basis") or not all(re.match(r"https?://", one.get("url", "")) and one.get("says") for one in row["basis"]):
            wrong.append(f"{number}: it needs the page that says so, and what it says")
        wrong += [f"{number}: there is no source {ref}" for ref in row.get("sources", []) if sources is not None and ref not in sources]
    return wrong


def named(place, found):
    """(rows whose place is named, whether any is, the parts of the place that no row knows). "Buenos Aires province" does not name the city, though the words are in it."""
    text = f" {plain(place)} "
    places = sorted({(at.start(), at.start() + len(name) + 1) for row in found for name in map(plain, [*row["names"], *row["except"]]) if name
                     for at in re.finditer(re.escape(f" {name} "), text)})
    longest = [(a, b) for a, b in places if not any((c, d) != (a, b) and c <= a and b <= d for c, d in places)]
    here = {text[a:b].strip() for a, b in longest}
    direct = {row["id"] for row in found if here & set(map(plain, row["names"]))}
    countries = {row["country"] for row in found if row["id"] in direct}
    strange = [part.strip() for part in re.split(r"[,;()]", place) if plain(part) and not any(f" {name} " in f" {plain(part)} " for name in here)]
    return [row for row in found if not here & set(map(plain, row["except"])) and (row["id"] in direct or row["rank"] == 0 and row["country"] in countries)], bool(direct), strange


def event_of(word):
    word = plain(word)
    return SAME.get(word, word)


def faith_fits(asked, kept):
    """True, False, or None when the person did not say."""
    asked, kept = plain(asked), plain(kept)
    if kept in ("any", ""):
        return True
    if not asked:
        return None
    return asked == kept or kept == "christian" and asked in CHRISTIAN or kept == "muslim" and asked in MUSLIM


def time_fits(row, span):
    """("yes" | "partly" | "open" | "no" | "not asked", why)."""
    begin, end = dates.of(row["from"]).first, dates.date.today() if row["to"] == "now" else dates.of(row["to"]).last
    if not begin and not end:
        return "open", "the years of these records are not known"
    if not span:
        return "not asked", ""
    first, last = span.first, span.last  # an end that nobody knows, as in "before 1900", reaches over every border
    if begin and last and last < begin or end and first and first > end:
        return "no", f"begins {row['from']}" if begin and last and last < begin else f"ends {row['to']}"
    if begin and (not first or first < begin) or end and (not last or last > end):
        edge = f"begins {row['from']}" if begin and (not first or first < begin) else f"ends {row['to']}"
        return "partly", f"{edge}: the exact day decides"
    if not begin:
        return "open", "in which year these records begin is not known, so they may begin later than this event"
    if not end:
        return "open", f"these records begin {row['from']}; how long they went on is not known"
    return "yes", ""


def route(place, date="", event="", religion="", found=None):
    """What to look for and where, as data. "fits" is the answer; everything else says how far it can be trusted."""
    found = rows() if found is None else found
    span, wanted = dates.of(date), event_of(event) if event else ""
    here, known, strange = named(place, found)
    data = {"asked": {"place": place, "date": date, "event": event, "religion": religion}, "place_known": known, "fits": [], "maybe": [], "cautions": [], "outside": [], "depends_on_region": [], "not_recognised": strange, "ask": []}
    if not known:
        data["ask"].append("the region and country, as they were then and as they are now")
        data["covered"] = sorted({row["country"] for row in found})
        return data
    suits = lambda row: not wanted or wanted in {event_of(one) for one in row["events"]}
    data["cautions"] = [shown_row(row, "", "") for row in here if row["caution"]]
    chosen = [(row, *time_fits(row, span), faith_fits(religion, row["religion"])) for row in here if not row["caution"] and suits(row)]
    chosen = [one for one in chosen if one[3] is not False]
    good = [one for one in chosen if one[1] != "no"]
    top = max((row["rank"] for row, *_ in good), default=None)
    good = [one for one in good if one[0]["rank"] == top]
    for row, time, why, faith in good:
        broad = "" if top else f"only the country was recognised, not {' or '.join(strange)}: a region may have a history of its own" if strange else "this is the answer for the country in general: a region may have a history of its own"
        only = f"only if the family was {row['religion']}" if faith is None else ""
        sure = top and time == "yes" and faith and (row["keeper"] or row["where_now"])
        data["fits" if sure else "maybe"].append(shown_row(row, time, "; ".join(filter(None, (broad, why, only)))))
    if not good:
        near = [one for one in chosen if one[0]["rank"] == max(row["rank"] for row, *_ in chosen)] if chosen else []
        data["outside"] = [shown_row(row, time, why) for row, time, why, _ in near]
    if top == 0 or top is None and all(row["rank"] == 0 for row in here):
        countries = {row["country"] for row in here}
        data["depends_on_region"] = sorted({row["place"] for row in found if row["rank"] and row["country"] in countries and suits(row) and not row["caution"] and time_fits(row, span)[0] != "no"})
    if not span:
        data["ask"].append("the year" if not span.unread else f"the date in another form: {date!r} is not understood")
    if not wanted:
        data["ask"].append("the event: birth, marriage, death")
    if any(faith is None for *_, faith in good):
        data["ask"].append("the religion of the family")
    if top == 0:
        data["ask"].append("which state and province held the place in that year" if strange else "the region or town")
    if len({row["place"] for row, *_ in good}) > 1:
        data["ask"].append("which of these it was: " + "; ".join(sorted({row["place"] for row, *_ in good})))
    church = [row for row in here if row["religion"] != "any" and row["rank"] == top and suits(row) and faith_fits(religion, row["religion"]) is not False]
    data["church_too"] = bool(good and all(row["religion"] == "any" for row, *_ in good) and wanted in ("birth", "marriage", "death") and church)
    return data


def shown_row(row, time, why):
    return {"institutions": row.get("institutions", []), **{key: row[key] for key in ("id", "module", "country", "place", "from", "to", "held_by", "events", "religion", "keeper", "where_now", "sources", "not_known", "basis", "checked")}, "time": time, "why": why}


def catalogue(folder=MODULES):
    return {one["id"]: one for path in sorted(Path(folder).glob("*/sources.json")) for one in json.loads(path.read_text(encoding="utf-8"))}


def lines_of(one, known):
    years = f"{one['from'] or '?'} to {one['to'] or 'not known'}" if one["from"] or one["to"] else "years not known"
    out = [f"- {one['place']}, {years}: {', '.join(one['events'])}" + (f" ({one['religion']})" if one["religion"] != "any" else ""),
           f"    who wrote it: {one['keeper'] or 'not known'}" + (f"; the state then: {one['held_by']}" if one["held_by"] else ""),
           f"    where it is now: {one['where_now'] or 'NOT KNOWN. Do not name an archive from memory'}"]
    out += [f"    look here: {known[ref]['name']} {known[ref]['url']} ({known[ref]['level']})" for ref in one["sources"] if ref in known]
    out += [f"    careful: {one['why']}"] if one["why"] else []
    out += [f"    not checked: {one['not_known']}"] if one["not_known"] else []
    return out + [f"    because: {base['says']} <{base['url']}>" for base in one["basis"]]


def shown(data, known):
    asked = ", ".join(value for value in data["asked"].values() if value)
    if not data["place_known"]:
        return (f"{asked}: broots has no row that names this place. This says nothing about whether records exist.\n"
                f"Ask with {data['ask'][0]}. Rows exist for places in: {', '.join(data['covered'])}. For another country read any-country.md.")
    out = [f"{asked}"]
    for key, title in (("cautions", "FIRST, A WARNING"), ("fits", "LOOK HERE"), ("maybe", "POSSIBLE, NOT CERTAIN"), ("outside", "NO ROW FITS. The nearest one, only as a starting point")):
        if data[key]:
            out += ["", title, *(line for one in data[key] for line in lines_of(one, known))]
    if not any(data[key] for key in ("fits", "maybe", "outside")):
        out += ["", "NO ROW FITS this event here. This says nothing about whether records exist."]
    if data["church_too"]:
        out += ["", "The books of the parish or community went on after civil registration began: look in both."]
    if data["depends_on_region"]:
        out += ["", "Another answer holds if the place lies in: " + "; ".join(data["depends_on_region"])]
    if data["ask"]:
        out += ["", "To be sure, find out: " + "; ".join(data["ask"])]
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots where", description="Who recorded an event in this place and time, and where the record is now.")
    parser.add_argument("place", help="as narrow as known, with region and country: \"Strasbourg, Alsace\"")
    parser.add_argument("--date", default="", help="a year or any date, for example 1890, \"about 1890\", \"between 1870 and 1880\"")
    parser.add_argument("--event", default="", help="birth (or baptism), marriage, death (or burial), household, arrival, naturalisation")
    parser.add_argument("--religion", default="", help="the religion of the family, if known")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    data = route(args.place, args.date, args.event, args.religion)
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else shown(data, catalogue()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
