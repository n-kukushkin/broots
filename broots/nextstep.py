"""What to do next, and why that before anything else. Proposes, changes nothing.

    broots next [PERSON] [--case PLACE] [--all] [--json]

It goes from one person up, line by line, and stops at the first link that is not proven: whoever stands above it may be somebody else's
ancestor. What could overturn the present picture comes before what could only add to it. Every step names its reason and what it rests on.
"""
import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date

from . import routing
from .consistency import Check
from .coverage import Coverage, rows_of
from .kin import Kin
from .names import unnamed
from .research import biological, open_case
from .together import warning

# In this order. The number is the place of the rule, the words are the reason shown to the person.
RULES = {"read": "it is already found and nobody has read it", "conflict": "two statements cannot both be true, and everything above rests on them",
         "disputed": "a source speaks against this link, and no reason is written why the other one is believed",
         "weighed": "a reason is written why this link is believed, but a source still speaks against it", "again": "an earlier empty search did not use what is known now",
         "home": "people who may be living have such papers at home, and no archive gives them out", "image": "the link rests on an index, a tree or a memory; the record itself names the parents",
         "parents": "the record of a birth or baptism names the parents, and here at least one is missing", "place": "without a year and a place nobody can say which archive has the record",
         "log": "it was planned in the log and has no result"}
ORDER = list(RULES)


@dataclass
class Step:
    rule: str
    people: tuple
    what: str
    why: str
    generation: int  # steps up from the one who asks; 99 = beside the line
    behind: int = 0  # people on record above this link, who depend on it
    where: tuple = ()  # what "broots where" says, or why it cannot
    careful: tuple = ()
    rests_on: tuple = ()  # numbers of links, searches or events
    ask: dict = None  # the record an institution could be asked for, see inquiry.py


class Next:
    def __init__(self, case, person):
        self.case, self.root, self.steps, self.held = case, person, [], []
        self.kin = Kin(case, person)
        self.log = Coverage(case, rows_of(case))
        self.climb()
        self.disagreements()
        self.searches()
        self.steps.sort(key=lambda one: (ORDER.index(one.rule) if one.rule in ("read", "conflict", "disputed") else 9, one.generation, ORDER.index(one.rule), -one.behind, one.people))

    def add(self, rule, people, what, **more):
        level = min((self.kin.generation(one) for one in people if one in self.kin.paths and self.kin.by_blood(one) and self.kin.generation(one) >= 0), default=99)
        self.steps.append(Step(rule, tuple(people), what, RULES[rule], level, **more))

    def above(self, person, seen=None):
        seen = set() if seen is None else seen
        for parent, link in self.case.parents.get(person, {}).items():
            if parent not in seen and biological(link):
                seen.add(parent)
                self.above(parent, seen)
        return seen

    def climb(self):
        queue, seen, papers = [(self.root, 0, False)], {self.root}, []
        while queue:
            child, depth, told = queue.pop(0)  # links really followed to come here, and whether one of them was only told
            parents = {parent: link for parent, link in self.case.parents.get(child, {}).items() if biological(link)}
            weak = {parent: link for parent, link in parents.items() if link["standing"] != "proven"}
            argued = {parent: link for parent, link in weak.items() if link["standing"] == "disputed"}
            open_links = {parent: link for parent, link in weak.items() if link["standing"] == "open"}
            for parent, link in argued.items():
                if link["why"]:
                    self.add("weighed", (child, parent), f"Find a third record that settles whether {self.case.name(parent)} is a parent of {self.case.name(child)}.", behind=len(self.above(parent)) + 1, rests_on=(*link["ids"], *link["against"]))
                    continue
                self.add("disputed", (child, parent), f"Settle whether {self.case.name(parent)} is a parent of {self.case.name(child)}: read both records again, the images and not the copies, and write why one is believed as \"because:\" right under the parent line.",
                         behind=len(self.above(parent)) + 1, rests_on=(*link["ids"], *link["against"]))
            alive = self.alive(child)
            if alive and (open_links or len(parents) < 2):
                papers.append((bool(open_links), depth, child, open_links))
            elif open_links or len(parents) < 2:
                self.record(child, open_links, {parent for parent, link in parents.items() if link["standing"] == "proven"}, set(argued), told)
            # People know their own parents and grandparents. Everybody else is reached only over links that hold.
            known = alive and depth < 2
            for parent, link in parents.items():
                by_word = known and link["standing"] == "open" and link["status"] != "hypothesis" and self.told(link)
                if parent not in seen and (link["standing"] == "proven" or by_word):
                    seen.add(parent)
                    queue.append((parent, depth + 1, told or link["standing"] != "proven"))
        if papers:  # one request to the family at a time: the paper that proves the highest link the family still knows
            self.home(*max(papers, key=lambda one: one[:2])[2:])
        self.waiting = sorted(self.above(self.root) - seen)

    def told(self, link):
        """The family said so, or it stands in their own tree file without a source. Somebody else's tree or an index is not their word."""
        kinds = [self.case.sources[ref].get("source_type") for ref in link["sources"] if ref in self.case.sources]
        return not any(kinds) or any("memory" in (kind or "").casefold() for kind in kinds)

    def alive(self, person):
        """Alive, or perhaps: nobody has said that they died."""
        living = self.case.people[person].living
        return living == "living" or living != "deceased" and not self.old(person)

    def old(self, person):
        if person in self.kin.paths and self.kin.by_blood(person) and self.kin.generation(person) > 2:
            return True  # a great-grandparent, unless the record says that they live
        today = date.today()
        return any(event.date.last and event.date.last.year < 1916 for event in self.case.by[person]["birth"]) or any(
            event.date.last and event.date.last <= today and event.standing != "refuted" for kind in ("death", "burial") for event in self.case.by[person][kind])

    def home(self, child, links):
        them = "the person who asks" if child == self.root else self.case.name(child)
        self.add("home", (child, *links), f"Ask at home for the birth or marriage certificate of {them}: it names the parents. The oldest relatives cannot wait.", behind=len(self.above(child)), rests_on=tuple(number for link in links.values() for number in link["ids"]))

    def record(self, child, links, proven, argued, told):
        events = self.case.by[child]["birth"] + self.case.by[child]["christening"]
        best = max(events, key=lambda one: (bool(one.date), bool(one.place)), default=None)
        when, place = (best.date.text if best.date else "", next((one.place for one in events if one.place), "")) if best else ("", "")
        name, careful = self.case.name(child), self.tried(child)
        if told:
            careful = (f"The way up to {name} was only told by the family. If a certificate says otherwise, this step is about another family.", *careful)
        behind, on = len(self.above(child)), tuple(number for link in links.values() for number in link["ids"])
        if unnamed(self.case.people[child].name):
            self.add("place", (child,), f"Find out the name of {name}, then the year and place of birth: from relatives, or from the birth and marriage records of the children.", behind=behind, careful=careful, rests_on=on)
        elif not when or not place:
            missing = " and ".join(word for word, known in (("the year", when), ("the place", place)) if not known)
            self.add("place", (child,), f"Find {missing} of the birth of {name}: look in the marriage, the death, the army papers, the census and the births of the children.", behind=behind, careful=careful, rests_on=on)
        else:
            who = "It should name " + (" or " if any(link["status"] == "hypothesis" for link in links.values()) else " and ").join(self.case.name(parent) for parent in links) + "; if it names others, this line changes." if links else "See whom it names: a source speaks against " + " and ".join(map(self.case.name, sorted(argued))) + "." if argued else f"It may name the other parent; {self.case.name(min(proven))} is known." if proven else "It names the parents."
            self.add("image" if links else "parents", (child, *links), f"Find the birth or baptism of {name}, {when}, {place}, and read the image of the entry itself. {who}", behind=behind, careful=careful, rests_on=on, **self.archive(place, when))

    def archive(self, place, date):
        data = routing.route(place, date, "birth")
        rows = data["fits"] + data["maybe"]
        if not rows:
            return {"where": (f"No row of broots says who recorded births in {place} then. Look it up as any-country.md describes; do not name an archive from memory.",)}
        letters = list(dict.fromkeys(ref for one in rows[:3] for ref in one["institutions"]))
        return {"ask": {"event": "birth", "place": place, "date": date, "institutions": letters, "sources": list(dict.fromkeys(ref for one in rows[:3] for ref in one["sources"]))}, "where": (*(f"{one['place']}: {one['keeper'] or 'the keeper then is not known'}; now: {one['where_now'] or 'not known'}" + (f" (possible: {one['why']})" if one["why"] else "") for one in rows[:3]), *(["If it is not online, one can write to them: request ideas"] if letters else []))}

    def tried(self, person):
        out = [f"Already read with nothing found, do not repeat: {one['source']}, {one['years'] or 'no years stated'} [{', '.join(one['searches'])}]" for one in self.log.negative if one["reliable"] and person in one["people"]]
        out += [f"Searched before, but the empty result proves little: {one['source']} [{', '.join(one['searches'])}], {one['reasons'][0]}" for one in self.log.negative if not one["reliable"] and person in one["people"]]
        return tuple(out + [f"Was blocked before: {one.source} [{one.id}]. Look for another copy, or write to the keeper." for one in self.log.visits if one.outcome == "blocked" and person in one.people])

    def disagreements(self):
        for one in Check(self.case).run().found:
            if one.level == "conflict":
                self.add("conflict", one.people, f"{one.what}. {one.look}", rests_on=one.because, behind=max((len(self.above(person)) for person in one.people if person in self.case.people), default=0))

    def searches(self):
        def held(people, only_living=False):
            """Nobody is sent to look for the living, nor for people who may belong to another family."""
            known = [person for person in people if person in self.case.people]
            return bool(known) and all(self.alive(person) or not only_living and person in self.waiting for person in known)

        for one in self.log.left:
            if one["kind"] in ("not opened", "no result") and held(one["people"], one["kind"] == "not opened"):
                self.held.append(one["what"])
                continue
            if one["kind"] == "not opened":
                self.add("read", one["people"], f"Open and read what was only listed: {one['what']}", rests_on=tuple(one["searches"]))
            elif one["kind"] == "no result":
                self.add("log", one["people"], f"Do the planned search: {one['what']}", rests_on=tuple(one["searches"]))
        for one in self.log.recheck:
            people = [person for old in self.log.negative if old["searches"] == one["searches"] for person in old["people"]]
            if held(people):
                self.held.append(f"{one['source']} again")
                continue
            self.add("again", people, f"Search {one['source']} again: {one['what']}.", rests_on=tuple(one["searches"]))


def as_data(found):
    return {"person": found.root, "steps": [asdict(one) for one in found.steps], "waiting": [{"id": person, "name": found.case.people[person].name} for person in found.waiting if person in found.case.people],
            "held_back": found.held, "not_considered": "what the person asked for, costs, sources nobody has written down, and whether a record survives"}


def shown(found, most=3):
    case, out = found.case, []
    if not found.steps:
        return (f"No step follows from the record for {case.name(found.root)}. That does not mean the search is finished: say what was covered (broots coverage), what was not, and which new fact would open the question again.")
    for number, one in enumerate(found.steps[:most], 1):
        out += [f"{number}. {one.what}", f"   why now: {one.why}" + (f"; {one.behind} people on record depend on it" if one.behind > 1 else "")]
        out += [f"   where: {line}" for line in one.where] + [f"   careful: {line}" for line in one.careful] + ([f"   rests on: {', '.join(one.rests_on[:6])}"] if one.rests_on else []) + [""]
    if len(found.steps) > most:
        out += [f"{len(found.steps) - most} more steps: --all.", ""]
    if found.waiting:
        names = ", ".join(map(case.name, [person for person in found.waiting if person in case.people][:6]))
        out += [f"Not yet: nothing is proposed for {names}{' and others' if len(found.waiting) > 6 else ''}. The links below them are not proven, so they may belong to another family.", ""]
    if found.held:
        out += [f"Held back, though the log plans it: {'; '.join(found.held[:5])}. It is about people who may be living, or who stand above a link that is not proven.", ""]
    return "\n".join(out + ["This order comes from the record alone. It knows nothing of what the person wishes, what a step costs, or whether a record survives."])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots next", description=__doc__.splitlines()[0])
    parser.add_argument("person", nargs="?", help="whose ancestors are looked for (default: the first person of the record)")
    parser.add_argument("--case", default=".", help="family folder, its family.md, tables or a tree (default: this folder)")
    parser.add_argument("--all", action="store_true", help="every step, not the first three")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        case = open_case(args.case)
        if not case.people:
            raise ValueError("the record has no people yet")
        found = Next(case, args.person or next(iter(case.people)))
        note = warning(args.case)
        print(note, end="\n" * bool(note), file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(as_data(found), ensure_ascii=False, indent=2) if args.json else shown(found, len(found.steps) if args.all else 3))
    return 0


if __name__ == "__main__":
    sys.exit(main())
