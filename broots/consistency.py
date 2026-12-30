"""Can the dates, places and links of a family all be true together? Explains every remark, changes nothing.

  conflict  two statements cannot both be true as they stand: a mistake in reading, in a date or a calendar, or two people taken for one
  unusual   it happens, only seldom. A reason to look again, never a reason to reject a person or a link
What could not be checked is listed as well: silence would look like "everything is in order".
"""
import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace

from . import dates
from .evidence import circle
from .research import biological, open_case


@dataclass(frozen=True)
class Limits:
    """Where "unusual" begins, for child_parent where it ends. Full years. They decide what is shown, not what is true."""
    child_parent: int = 10  # below it, with exact dates, a conflict: a mistake is far more likely than the thing itself
    young_parent: int = 14
    old_mother: int = 50
    old_father: int = 70
    long_life: int = 100
    young_marriage: int = 14
    after_father: int = 300  # days from the death of the father to the birth of a child
    between_births: int = 240  # days between two children of one mother


@dataclass(frozen=True)
class Finding:
    code: str
    level: str
    people: tuple
    what: str
    because: tuple  # the statements it rests on, with their numbers
    look: str  # what could explain it, and what to check


AFTERWARDS = {"burial", "probate", "other"}  # may follow a death; "other" is anything a program cannot name
SHIPS = ((1840, 250), (1920, 1000), (9999, 20000))  # until this year nobody travelled further in a day, in km


def said(case, event):
    mark = "" if event.standing == "proven" else f", {event.standing}"
    return f"{'; '.join(map(case.name, event.people))}: {event.words or event.kind} {event.shown()} [{', '.join((event.id, *event.sources))}{mark}]"


def km(a, b):
    lat, lon, lat2, lon2 = map(math.radians, (*a, *b))
    return 12742 * math.asin(min(1, math.sqrt(math.sin((lat2 - lat) / 2) ** 2 + math.cos(lat) * math.cos(lat2) * math.sin((lon2 - lon) / 2) ** 2)))


class Check:
    def __init__(self, case, limits=Limits()):
        self.case, self.limits, self.found, self.unchecked = case, limits, [], Counter()
        self.silent = defaultdict(list)  # what was not checked -> examples

    def tell(self, code, level, people, what, events, look, link=None):
        rests = [said(self.case, event) for event in events]
        if link is not None:
            rests.append(f"the link {', '.join(link['ids'])} between them is {link['standing']}")
            if link["standing"] != "proven" and level == "conflict":
                look = "The link is not proven, so it may simply be the wrong family. " + look
        self.found.append(Finding(code, level, tuple(people), what, tuple(rests), look))

    def skip(self, why, example):
        self.unchecked[why] += 1
        if len(self.silent[why]) < 3:
            self.silent[why].append(example)

    def order(self, a, b):
        """How surely a comes before b: "conflict", "unusual" when the calendars or an "about" could explain it, or nothing."""
        if not dates.surely_before(a, b):
            return ""
        return "conflict" if dates.surely_before(a.loose(), b.loose()) and not a.about and not b.about else "unusual"

    def first(self, person, *kinds):
        """The date to calculate with: birth or, failing that, nothing. Of several statements the best supported, then the most exact."""
        rank = {"proven": 0, "disputed": 1, "open": 2, "refuted": 9}
        events = [event for kind in kinds for event in self.case.by[person][kind] if event.date and event.standing != "refuted"]
        return min(events, key=lambda e: (rank[e.standing], e.date.about, not (e.date.first and e.date.last), (e.date.last - e.date.first).days if e.date.first and e.date.last else 0), default=None)

    def person(self, person):
        born, died = self.first(person, "birth"), self.first(person, "death")
        events = [event for of_kind in self.case.by[person].values() for event in of_kind if event.standing != "refuted"]
        for event in events:
            if event.date.unread:
                self.skip("dates this program cannot read", f"{event.id} {event.date.text!r}")
        if not born and not died:
            self.skip("people without a date of birth or death", self.case.name(person))
        for kind in ("birth", "death"):
            told = [event for event in self.case.by[person][kind] if event.date and event.standing != "refuted"]
            for n, a in enumerate(told):
                other = next((b for b in told[n + 1:] if dates.apart(a.date, b.date)), None)
                if other:
                    level = self.order(a.date, other.date) or self.order(other.date, a.date)
                    self.tell("two-dates", level, (person,), f"{self.case.name(person)} has two dates of {kind} that exclude each other", (a, other),
                              "Two calendars, a mistake in one record, or two people with one name. Do not choose by feeling: read both records and keep both dates until one is explained.")
        if born and died:
            level = self.order(died.date, born.date)
            if level:
                self.tell("dead-before-born", level, (person,), f"{self.case.name(person)} died before being born", (born, died),
                          "Read both dates again. If both are right, they belong to two people.")
            elif (dates.least(born.date, died.date) or 0) > self.limits.long_life:
                self.tell("long-life", "unusual", (person,), f"{self.case.name(person)} lived at least {dates.least(born.date, died.date)} years", (born, died),
                          "Some people did. More often a namesake, such as a grandchild, was joined to the grandparent, or an age in the death record was rounded.")
        facts = [event for event in self.case.facts if person in event.people]
        for event in events + facts:
            if event.kind in ("birth", "death") or not event.date:
                continue
            level = born and self.order(event.date, born.date)
            if level:
                self.tell("before-birth", "unusual" if event.kind == "other" else level, (person,), f"{self.case.name(person)}: {event.kind if event.kind != 'other' else 'an event'} before birth", (born, event),
                          "A namesake, a wrong year, or a record about the parents that was written under the child.")
            level = died and self.order(died.date, event.date)
            if level and event.kind not in ("burial", "probate"):
                self.tell("after-death", "unusual" if event.kind == "other" else level, (person,), f"{self.case.name(person)}: {event.kind if event.kind != 'other' else 'an event'} after death", (died, event),
                          "A namesake, a wrong year, or a paper issued later about the dead person." if event.kind == "other" else "A namesake or a wrong date. Look which of the two records names parents, spouse or age.")
            if event.kind == "burial" and died and self.order(event.date, died.date):
                self.tell("buried-alive", self.order(event.date, died.date), (person,), f"{self.case.name(person)} was buried before dying", (died, event), "Usually one of the two dates was read wrong, or they follow two calendars.")
            if event.kind == "marriage" and born:
                age = dates.most(born.date, event.date)
                if age is not None and 0 <= age < self.limits.young_marriage:
                    self.tell("young-marriage", "unusual", (person,), f"{self.case.name(person)} married at {age} or younger", (born, event), "Early marriages existed. Check that the bride or groom is not an older namesake.")
        self.moves(person, events)

    def moves(self, person, events):
        """Two places on one day, or a journey nobody could make."""
        exact = sorted((event for event in events if event.date.day and event.place), key=lambda event: event.date.first)
        for a, b in zip(exact, exact[1:]):
            days, far = (b.date.first - a.date.first).days, km(a.spot, b.spot) if a.spot and b.spot else None
            limit = next(speed for year, speed in SHIPS if a.date.first.year <= year)
            if far is not None and far > max(days, 1) * limit and far > 50:
                self.tell("too-far", "unusual", (person,), f"{self.case.name(person)}: {round(far)} km in {days} days", (a, b), "Two people with one name, a record written elsewhere than the event, or a wrong place on the map.")
            elif far is None and not days and not {word[:5] for word in words(a.place)} & {word[:5] for word in words(b.place)}:
                self.tell("two-places", "unusual", (person,), f"{self.case.name(person)}: two places on one day", (a, b), "The village and its parish, an old and a new name, or two people.")

    def link(self, parent, child, link):
        case, limits = self.case, self.limits
        a, b, end = self.first(parent, "birth"), self.first(child, "birth") or self.first(child, "christening"), self.first(parent, "death")
        names = f"{case.name(parent)}, parent of {case.name(child)}"
        if not biological(link):
            if a and b and self.order(b.date, a.date):
                self.tell("younger-guardian", "unusual", (parent, child), f"{names} ({link['role']}): the {link['role']} parent is younger", (a, b), "Possible for a guardian. Otherwise the two may be exchanged.", link)
            return
        if not b or not (a or end):
            return self.skip("links from parent to child without the dates to check them", names)
        if a:
            mother = case.people[parent].sex == "F" if parent in case.people else False
            youngest, oldest = dates.most(a.date, b.date), dates.least(a.date, b.date)
            if youngest is not None and youngest < 1:
                level = "unusual" if a.date.about or b.date.about else "conflict"
                self.tell("child-first", level, (parent, child), f"{names}: the child was born before the parent, or in the first year of the parent's life", (a, b),
                          "Parent and child exchanged, a wrong year, or a namesake of another generation.", link)
            elif youngest is not None and youngest < limits.young_parent:
                sure = youngest < limits.child_parent and not a.date.about and not b.date.about
                self.tell("young-parent", "conflict" if sure else "unusual", (parent, child), f"{names}: the parent was at most {youngest}", (a, b),
                          "An older brother or sister, a stepparent, or a wrong year of birth. Ages in lists were often rounded.", link)
            elif b.kind == "birth" and oldest is not None and oldest > (limits.old_mother if mother else limits.old_father):
                self.tell("old-parent", "unusual", (parent, child), f"{names}: the {'mother' if mother else 'parent'} was at least {oldest}", (a, b),
                          "A generation may be missing between them, or a second marriage to a younger person of the same name.", link)
        if end and b.kind == "birth" and dates.surely_before(end.date, b.date):  # somebody can be christened years after the birth
            days, sex = (b.date.first - end.date.last).days, case.people[parent].sex if parent in case.people else ""
            sure = self.order(end.date, b.date) == "conflict"
            if sex == "F" or days > limits.after_father:
                late = b.date.first.year > 1977  # since then a child can be conceived after the death of a parent
                self.tell("born-after-death", "conflict" if sure and not late and (sex == "F" or days > 365) else "unusual", (parent, child),
                          f"{names}: born at least {days} days after the parent died", (end, b), "A second wife or husband, a namesake, or one of the two dates is wrong.", link)
        elif end and b.kind == "birth" and (end.date.about or b.date.about) and dates.surely_before(end.date.written(), b.date.written()):  # only "about" keeps them together
            days, sex = (b.date.written().first - end.date.written().last).days, case.people[parent].sex if parent in case.people else ""
            if days > (0 if sex == "F" else limits.after_father):
                self.tell("born-after-death", "unusual", (parent, child), f"{names}: born after the parent died, if the dates with \"about\" are taken as written", (end, b),
                          "The parent may have died later than somebody guessed. Otherwise a second wife or husband, or a namesake.", link)

    def children(self, mother, born_to):
        """Two children of one mother too close to each other."""
        born = []
        for child in born_to:
            event = self.first(child, "birth")
            if event and event.date.day:
                born.append((event.date.first, child, event))
        born.sort(key=lambda one: one[:2])
        for (day, one, a), (later, two, b) in zip(born, born[1:]):
            if 2 < (later - day).days < self.limits.between_births:
                self.tell("births-too-close", "unusual", (mother, one, two), f"{self.case.name(one)} and {self.case.name(two)}: {(later - day).days} days apart, with one mother, {self.case.name(mother)}", (a, b),
                          "Two mothers with one name, a christening taken for a birth, or two calendars.")

    def run(self, only=None):
        case = self.case
        for person, line in case.unread:
            if not only or person == only:
                self.skip("lines with a year whose first word is not known (write them as \"- fact: 1857, ...\")", f"{person} {line[:60]!r}")
        for person in case.people:
            self.person(person)
        mothers, parents, born_to = set(), defaultdict(set), defaultdict(set)
        for (kind, a, b), link in case.links.items():
            if kind == "parent-of":
                self.link(a, b, link)
                if biological(link):
                    parents[b].add(a)
                    born_to[a].add(b)
                    mothers |= {a} if a in case.people and case.people[a].sex == "F" else set()
        for mother in sorted(mothers):
            self.children(mother, born_to[mother])
        for child, above in parents.items():
            links = case.parents[child]
            solid = [one for one in above if links[one]["status"] != "hypothesis"]
            slots = {frozenset((one, *links[one].get("alternatives", ()))) for one in above}  # "P-3 or P-4" is one parent
            if len(solid) < 3 and len(slots) > 2:
                self.tell("possible-parents", "unusual", (child, *sorted(above)), f"{case.name(child)} has {len(above)} possible parents by birth", (),
                          "At most two are right. All may stay until a record names the parents; if some exclude each other, write them in one line: \"parent: P-3 or P-4\". " + ", ".join(map(case.name, sorted(above))))
            elif len(solid) > 2:
                self.tell("many-parents", "conflict", (child, *sorted(above)), f"{case.name(child)} has {len(above)} parents by birth", (),
                          "Say which of them were stepparents or adoptive parents, or which link is only a guess: " + ", ".join(map(case.name, sorted(above))))
        looped = circle(parents)
        if looped:
            self.tell("own-ancestor", "conflict", (looped,), f"{case.name(looped)} is their own ancestor", (), "Two namesakes were joined, or parent and child were exchanged somewhere on the line.")
        marks = Counter(person for one in self.found if one.code in ("two-dates", "dead-before-born", "long-life", "before-birth", "after-death", "too-far", "two-places") for person in one.people)
        for person, times in marks.items():
            if times > 1:
                self.tell("two-people", "unusual", (person,), f"{case.name(person)}: {times} separate remarks", (),
                          "Several at once are a common sign that two people were taken for one. Sort the records by what they name besides the name: parents, spouse, age, trade, place.")
        once = {}
        for one in self.found:  # what happened to a couple is one remark, not one for each of them
            old = once.setdefault((one.code, one.because or one.what), one)
            if old is not one:
                once[one.code, one.because or one.what] = replace(old, people=tuple(dict.fromkeys(old.people + one.people)))
        self.found = list(once.values())
        if only:
            self.found = [one for one in self.found if only in one.people]
        self.found.sort(key=lambda one: (one.level != "conflict", one.code, one.people))
        return self


def words(place):
    return [word for word in "".join(c if c.isalnum() else " " for c in place.casefold()).split() if len(word) > 2]


def report(check, most=40):
    count, case = Counter(one.level for one in check.found), check.case
    out = [f"{len(case.people)} people, {len(case.links)} links, {len(case.events)} dated or placed events. {count['conflict']} conflicts, {count['unusual']} unusual."]
    for one in check.found[:most]:
        out += ["", f"{one.level.upper()} {one.code}: {one.what}"] + [f"  - {line}" for line in one.because] + [f"  Look: {one.look}"]
    if len(check.found) > most:
        out += ["", f"{len(check.found) - most} more: use --all, or --person P-1 for one person."]
    out += ["", "Not checked:"] + ([f"  {times} {why}, for example {'; '.join(check.silent[why])}" for why, times in check.unchecked.most_common()] or ["  nothing was left out"])
    out.append("  dates inside free text, and everything the record does not say")
    return "\n".join(out)


def as_data(check):
    return {"people": len(check.case.people), "links": len(check.case.links), "findings": [asdict(one) for one in check.found],
            "not_checked": [{"what": why, "count": times, "examples": check.silent[why]} for why, times in check.unchecked.most_common()]}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots consistency", description=__doc__.splitlines()[0])
    parser.add_argument("place", nargs="?", default=".", help="family.md, a folder of registers or a folder with a tree (default: this folder)")
    parser.add_argument("--person", help="only remarks about this person_id")
    parser.add_argument("--all", action="store_true", help="show every remark, not the first 40")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        case = open_case(args.place)
        if args.person and args.person not in case.people:
            raise ValueError(f"no person {args.person}")
        check = Check(case).run(args.person)
    except (OSError, ValueError) as error:
        print(f"broots consistency: {error}", file=sys.stderr)
        return 2
    print(json.dumps(as_data(check), ensure_ascii=False, indent=1) if args.json else report(check, len(check.found) if args.all else 40))
    return 0


if __name__ == "__main__":
    sys.exit(main())
