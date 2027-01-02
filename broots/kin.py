"""Who is who to one person: the family as it is recorded, seen from the one who tells it.

    broots kin [PERSON] [--case PLACE] [--json]

Prints a small scheme of the ancestors, how everyone else is connected, and who is connected to nobody. An agent runs it after it wrote down
what a person told, before it answers: a missing link or a wrong generation is seen at once. It reads links, never guesses them.
"""
import argparse
import json
import sys
from heapq import heappop, heappush

from .together import for_person

STEP = {"parent": 1, "child": -1, "partner": 0}
WAYS = 64


class Kin:
    def __init__(self, case, person):
        if person not in case.people:
            raise ValueError(f"there is no person {person}")
        self.case, self.root, self.children, self.lines = case, person, {}, {}
        for child, parents in case.parents.items():
            for parent in parents:
                self.children.setdefault(parent, {})[child] = parents[parent]
        self.paths = self.walk()

    def near(self, person):
        """Neighbours: up, down, across. A parent who is not a parent by birth is a neighbour too, with the role."""
        for step, found in (("parent", self.case.parents.get(person, {})), ("child", self.children.get(person, {})), ("partner", self.case.partners.get(person, {}))):
            for other, link in sorted(found.items()):
                yield step, other, link

    def rank(self, path):
        """Shorter first, then what is proven, then what is at least not doubted. Numbers of people come last of all, so they never decide what is certain."""
        links = [link for _, _, link in path]
        return (len(path), sum(link.get("standing") != "proven" for link in links), sum(map(doubtful, links)), [-STEP[step] for step, _, _ in path],
                [(self.case.people[person].name if person in self.case.people else "", person) for _, person, _ in path])

    def walk(self):
        """The best way to everyone, by blood before by marriage: {person: [(step, person, link)]}."""
        paths = {}
        for blood in (True, False):  # first only up and then down; afterwards everything that is left
            done, queue = set(), []
            for person, path in list(paths.items()) or [(self.root, [])]:
                heappush(queue, (self.rank(path), person, path))
            while queue:
                _, here, path = heappop(queue)
                turned = any(step != "parent" for step, _, _ in path)
                if (here, blood and turned) in done:
                    continue
                done.add((here, blood and turned))
                paths.setdefault(here, path)
                for step, other, link in self.near(here):
                    if other == self.root or blood and (step == "partner" or step == "parent" and turned or link.get("role")) or not blood and other in paths:
                        continue
                    if all(other != passed for _, passed, _ in path):
                        way = [*path, (step, other, link)]
                        heappush(queue, (self.rank(way), other, way))
        return paths

    def above(self, person):
        """{ancestor by blood: [(the people on the way, the person included, whether every link of it is proven)]}, shorter and proven ways first.

        Where cousins married again and again the ways double with every generation, so of one ancestor only the first WAYS are kept."""
        if person not in self.lines:
            found, level = {person: [(frozenset(), True)]}, {person: [(frozenset(), True)]}
            while level:
                following = {}
                for child, ways in level.items():
                    for parent, link in self.case.parents.get(child, {}).items():
                        if not link.get("role"):
                            following.setdefault(parent, []).extend((way | {child}, sure and link.get("standing") == "proven") for way, sure in ways if parent not in way and parent != child)
                level = {parent: sorted(ways, key=lambda one: not one[1])[:max(0, WAYS - len(found.get(parent, ())))] for parent, ways in following.items()}
                level = {parent: ways for parent, ways in level.items() if ways}
                for parent, ways in level.items():
                    found.setdefault(parent, []).extend(ways)
            self.lines[person] = found
        return self.lines[person]

    def connections(self, person):
        """Every independent tie by blood: [{"through", "up", "down", "certain"}], the nearest first. Two shared parents are two ties, and each stands on its own proof.
        An ancestor to whom both come only over somebody they share already is no tie of its own."""
        mine, theirs, found = self.above(self.root), self.above(person), {}
        for shared in set(mine) & set(theirs):
            for one, first in mine[shared]:
                for other, second in theirs[shared]:
                    if not one & other:
                        key = (len(one), len(other), shared)
                        found[key] = found.get(key, False) or first and second
        return [{"through": shared, "up": up, "down": down, "certain": sure} for (up, down, shared), sure in
                sorted(found.items(), key=lambda one: (one[0][0] + one[0][1], not one[1], one[0][0], self.case.people[one[0][2]].name, one[0][2]))]

    def ties(self, person):
        """The ties that make the relation what word() calls it, for example the two parents of siblings."""
        steps = [step for step, _, _ in self.paths[person]]
        return [one for one in self.connections(person) if (one["up"], one["down"]) == (steps.count("parent"), steps.count("child"))] if steps and self.by_blood(person) else []

    def generation(self, person):
        return sum(STEP[step] for step, _, _ in self.paths[person])

    def by_blood(self, person):
        steps = [step for step, _, _ in self.paths[person]]
        return "partner" not in steps and steps == sorted(steps, reverse=True) and not any(link.get("role") for _, _, link in self.paths[person])

    def certain(self, person):
        """At least one whole way of proven links makes this relation. What somebody only told is not marked with "?" in the scheme, and is not certain either."""
        return any(one["certain"] for one in self.ties(person)) or all(link.get("standing") == "proven" for _, _, link in self.paths[person])

    def uneven(self, person):
        """Proven through one common ancestor, not through the other: "proven through Ben; through Ada it is not"."""
        ties = self.ties(person)
        sure, open_ = ([self.case.name(one["through"]) for one in ties if one["certain"] == wanted] for wanted in (True, False))
        if sure and open_ and ties[0]["up"] and ties[0]["down"]:
            return f"proven through {' and '.join(sure)}; not proven through {' and '.join(open_)}"
        return "through one parent only as far as is known; that the other parents are different people is not proven" if sure and self.other_parents(person) == "said" else ""

    def word(self, person):
        """A plain English name of the relation, or nothing when only the way itself says it."""
        steps = [step for step, _, _ in self.paths[person]]
        if not steps or not self.by_blood(person):
            return "partner" if steps == ["partner"] else ""
        up, down = steps.count("parent"), steps.count("child")
        great = lambda count, word: "great-" * (count - 2) + ("grand" if count > 1 else "") + (word if count < 2 or word != "aunt or uncle" else "aunt or granduncle")
        if not down:
            return great(up, "parent")
        if not up:
            return great(down, "child")
        if up == 1 or down == 1:
            word = "sibling" if up == down else great(up - 1, "aunt or uncle") if down == 1 else great(down - 1, "niece or nephew")
        else:
            away = abs(up - down)
            word = f"cousin, degree {min(up, down) - 1}" + (f", {away} generation{'s' * (away > 1)} apart" if away else "")
        other = self.other_parents(person)  # what is certain must not carry a word that is only said
        return word + (", through one parent only" if other == "proven" or other == "said" and not self.certain(person) else "")

    def other_parents(self, person):
        """Only one shared parent, when both have another parent by birth on record: "proven", "said" by somebody, or "" when it cannot be told."""
        way, up = [self.root, *(other for _, other, _ in self.paths[person])], sum(step == "parent" for step, _, _ in self.paths[person])
        if not up or up == len(way) - 1:
            return ""
        first, second = ({parent: link for parent, link in self.case.parents.get(way[place], {}).items() if not link.get("role")} for place in (up - 1, up + 1))
        if len(set(first) & set(second)) != 1 or any(one["through"] != way[up] for one in self.ties(person)):
            return ""  # both parents, or the same relation once more over other people
        known = [[link for parent, link in one.items() if parent not in other and not doubtful(link)] for one, other in ((first, second), (second, first))]
        return "" if not all(known) else "proven" if all(any(link.get("standing") == "proven" for link in one) for one in known) else "said"

    def way(self, person):
        """child of Stepan, who is partner of Antonina, who is parent of Gennady."""
        names, steps = [self.root, *(other for _, other, _ in self.paths[person])], self.paths[person]
        return ", who is ".join(f"{link['role'] + ' ' if link.get('role') else ''}{step} of {self.case.name(names[at])}{' (possibly)' if doubtful(link) else ''}"
                                for at, (step, _, link) in reversed(list(enumerate(steps))))

    def scheme(self):
        lines = [self.case.name(self.root)]

        def up(person, before, line):
            parents = [(parent, link) for parent, link in sorted(self.case.parents.get(person, {}).items()) if parent not in line]
            for place, (parent, link) in enumerate(parents):
                last = place == len(parents) - 1
                role = f" ({link['role']})" if link.get("role") else ""
                either = f" (or {', '.join(map(self.case.name, link['alternatives']))})" if link.get("alternatives") else ""
                lines.append(f"{before}{'└─ ' if last else '├─ '}{'? ' if doubtful(link) else ''}{self.case.name(parent)}{role}{either}")
                up(parent, before + ("   " if last else "│  "), line | {parent})

        up(self.root, "", {self.root})
        return lines

    def as_data(self):
        shown = lambda person: {"id": person, "name": self.case.people[person].name, "generation": self.generation(person), "relation": self.word(person), "by_blood": self.by_blood(person),
                                "certain": self.certain(person), "way": self.way(person), "ties": self.connections(person), "uneven": self.uneven(person)}
        order = sorted(self.paths, key=lambda person: (len(self.paths[person]), person))
        return {"person": self.root, "scheme": self.scheme(), "people": [shown(person) for person in order if person != self.root],
                "not_connected": [{"id": person, "name": one.name} for person, one in self.case.people.items() if person not in self.paths]}


def doubtful(link):
    """The record itself says "possibly", or its sources disagree. A link that somebody only told is not marked: that is the usual case."""
    return link.get("status") == "hypothesis" or link.get("standing") == "disputed"


def shown(data):
    lines, up = ["Everyone to the right of a name is a parent of that person; ? = the record says only \"possibly\".", "", *data["scheme"]], [one for one in data["people"] if one["way"] and not (one["by_blood"] and one["generation"] > 0 and "aunt" not in one["relation"] and "cousin" not in one["relation"])]
    if up:
        lines += ["", "Beside this line:"]
        lines += [f"  {one['name']}: {one['way']}" + (f" = {one['relation']}" if one["relation"] else " = connected by marriage or upbringing, not by blood") + (f" ({one['uneven']})" if one["uneven"] else "") for one in up]
    if data["not_connected"]:
        lines += ["", "NOT CONNECTED to anyone above, so the record does not say who they are to this person:"]
        lines += [f"  {one['id']} {one['name']}" for one in data["not_connected"]]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots kin", description="Show who is who to one person, and who is not connected to anybody.")
    parser.add_argument("person", nargs="?", help="ID of the person who tells, for example P-1 (default: the first in the record)")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--notebook", help="read only the people and relationships in this trial notebook")
    source.add_argument("--case", help="family folder, its family.md, tables or a tree (default: this folder)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.notebook is not None:
            from . import notebook_kin
            case, person, note = notebook_kin.for_person(args.notebook, args.person)
        else:
            case, person, note = for_person("." if args.case is None else args.case, args.person)
        data = Kin(case, person).as_data()
        if note:
            print(note, file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else shown(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
