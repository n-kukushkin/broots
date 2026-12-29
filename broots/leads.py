"""What an imported tree already knows about its own evidence, and where to go first.

A tree file is full of forgotten work: a call number in a note, a page, a web address, the name of a collection. This finds them, says for
each person what kind of ground there is, and puts the next steps in order. Everything it names is a lead: somebody wrote the reference
down, nobody here has read the record. It proves nothing and changes nothing.
"""
import html
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from .consistency import Check
from .evidence import circle
from .research import biological, from_tree
from .tree import node_of, unpack

W = r"(?<![^\W_])"
NUMBER = r"[\s.:#\u2116\u00ba\u00b0]*"
# fond, inventory, file, sheet: the archives of Eastern Europe and the Caucasus, in Russian, Ukrainian and Latin letters.
FOND = re.compile(
    rf"{W}(?:\u0444\u043e\u043d\u0434\w*|\u0444|fonds?|f){NUMBER}(?P<fond>(?:[^\W\d_]-?\s?)?\d+[^\W\d_]?)[\s,;/]*"
    rf"(?:\u043e\u043f\u0438\u0441\w*|\u043e\u043f|opis|op|inventory|inv){NUMBER}(?P<series>\d+[^\W\d_]?)(?![^\W_])"
    rf"(?:[\s,;/]*(?:\u0434\u0435\u043b\w*|\u0434|\u0441\u043f\u0440\w*|delo|file|spr|d){NUMBER}(?P<unit>\d+[^\W\d_]?))?", re.I)
SHEET = r"(?:\u043b\u043b?|\u0430\u0440\u043a\w*|\u0441\u043a\u0430\u043d\w*|sheets?|folios?|fol|ll?)"
MORE = re.compile(rf"[\s,;]*(?:(?:{SHEET}|\u0434|\u0441\u043f\u0440|d){NUMBER}\d+\w?(?:\s*(?:\u043e\u0431|verso|v|r)\b\.?)?(?:\s*[-\u2013\u2014]\s*\d+(?:\s*(?:\u043e\u0431|verso|v)\b\.?)?)?)", re.I)
CODE = r"(?P<archive>[A-Z\u0400-\u042f][\w.]*[A-Z\u0400-\u042f]\w*)"
COMPACT = re.compile(rf"{W}{CODE}[\s,.:-]*(?P<fond>(?:[A-Z\u0420]-)?\d+[^\W\d_]?)([-/])(?P<series>\d+[^\W\d_]?)\3(?P<unit>\d+[^\W\d_]?)(?![\d/-])")
# A word of an archive with a number. One of the strong words is enough; page and volume alone say too little.
STRONG = r"legajo|expediente|expte|partida|acta|atto|busta|fascicolo|sygn\w*|sygnatura|signatur|bestand|cote|roll|reel|certificate|entry|dgs|item|akt|urkunde|call number|reference"
WEAK = r"folio|fol|tomo|libro|registro|volume|vol|book|band|page|p|pag|image|seite|strona|karta|sheet"
WORDED = re.compile(rf"{W}(?:(?:{STRONG}|{WEAK})\b(?:\s?(?:no?|nr|num|number)\b)?{NUMBER}[A-Z]{{0,3}}[ -]?\d[\w/.-]*[\s,;]*)+", re.I)
OTHERS = [("FamilySearch", re.compile(r"ark:/\d+/[\w:.-]+\w|\b(?:FHL|GS|FamilySearch)?\s*(?:micro)?film\s*(?:no\.?|number|#)?\s*\d{6,9}\b", re.I)),
          ("The National Archives, UK", re.compile(r"\b(?:RG|HO|WO|BT|ADM|CO|FO|PROB|IR|MH|AIR)\s?\d{1,3}(?:/\d+)+\b")),
          ("National Archives, USA", re.compile(r"(?:\bNARA\b[\s,]*)?\b[MT]\d{3,4}\b[\s,]*roll\s*\d+|\bNARA\b[^\n;]{0,40}?\d+", re.I))]
DOUBT = re.compile(r"\?|\b(?:or|possibly|probably|perhaps|unclear|illegible|wrong|rejected|\u0438\u043b\u0438|\u0432\u043e\u0437\u043c\u043e\u0436\u043d\u043e|\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e|\u043e\u0448\u0438\u0431\w*|\u043d\u0435\u0432\u0435\u0440\u043d\w*)\b", re.I)
URL = re.compile(r"https?://[^\s<>\"']+[^\s<>\"'.,;:)]")
# Somebody else's tree is not a source of its own.
TREES = re.compile(r"smart match|discovery|web site|family trees?\b|world tree|pedigree|geni\b|wikitree|gedcom|\u0434\u0435\u0440\u0435\u0432", re.I)
FIELDS = {"PAGE", "TEXT", "NOTE", "CALN", "REFN", "TITL", "SOUR", "PUBL", "WWW"}
GROUND = ("reference", "record", "web", "note", "tree", "nothing")  # from the best ground to none
MEANS = {"reference": "a call number or page of an archive is written down", "record": "a collection of indexed records is named", "web": "a web address is given",
         "note": "only words of the author", "tree": "copied from other people's trees", "nothing": "no source at all"}


@dataclass(frozen=True)
class Lead:
    kind: str  # reference, record, web, note, tree
    person: str
    event: str  # what it stands at: born, died, married, or empty
    text: str  # as written in the file
    archive: str = ""
    unit: str = ""  # the book or file, to see who else is in it
    doubt: bool = False
    fact: str = ""


def unpacked(text):
    """MyHeritage and others leave web markup in notes, sometimes packed twice."""
    for _ in range(3):
        text = html.unescape(text)
    return text


def plain(text):
    return " ".join(re.sub(r"<[^<>]{0,500}>", " ", unpacked(text)).split())


def references(text):
    """[(text as written, archive, book or file, doubtful)]. Nothing is put together that was not written together."""
    text, found, taken = URL.sub(" ", plain(text)), [], []
    free = lambda match: not any(a < match.end() and match.start() < b for a, b in taken)

    def keep(start, end, archive, unit):
        taken.append((start, end))
        clause = re.split(r"[.;]\s+(?=[^\W\d_])", text[max(0, start - 60):start])[-1] + text[start:end + 2]
        found.append((text[start:end].strip(" ,;"), archive, unit, bool(DOUBT.search(clause))))

    for match in FOND.finditer(text):
        end = match.end()
        while more := MORE.match(text, end):
            end = more.end()
        code = re.search(rf"{W}{CODE}(?:\s*\([^()]*\))?[\s,.:;]*$", text[max(0, match.start() - 40):match.start()])
        start = match.start() - (len(text[max(0, match.start() - 40):match.start()]) - code.start()) if code else match.start()
        keep(start, end, code["archive"] if code else "", "-".join(re.sub(r"\s", "", part) for part in (match["fond"], match["series"], match["unit"]) if part))
    for archive, pattern in OTHERS:
        for match in pattern.finditer(text):
            if free(match):
                keep(match.start(), match.end(), archive, match[0].strip())
    for match in COMPACT.finditer(text):
        if free(match):
            keep(match.start(), match.end(), match["archive"], "-".join((match["fond"], match["series"], match["unit"])))
    for match in WORDED.finditer(text):
        if free(match) and re.search(rf"{W}(?:{STRONG})\b", match[0], re.I):
            keep(match.start(), match.end(), "", "")
    return found


def of_fact(fact, people, sources):
    """Every lead in one statement."""
    node, out = node_of(fact), []
    event = {"BIRT": "born", "DEAT": "died", "MARR": "married", "CHR": "christened", "BAPM": "baptised", "BURI": "buried", "RESI": "lived"}.get(fact["kind"], "")

    def add(kind, text, **more):
        out.extend(Lead(kind, person, event, text, fact=fact["fact_id"], **more) for person in people)

    def look(node, inside=False):
        value = node.value if node.tag in FIELDS or node.tag.startswith("_") and re.search(r"ARCH|FOND|OPIS|DELO|LINK|URL|REF", node.tag) else ""
        if node.tag == "SOUR":
            record = sources.get(node.value)
            title, sort = (record if record else (plain(node.value), ""))
            text = plain(" ".join([node.get("PAGE"), *(kid.get("TEXT") for kid in node.kids if kid.tag == "DATA")]))
            found = references(f"{title}; {text}") if not TREES.search(f"{sort} {title}") else []
            if title and not found:
                add("tree" if TREES.search(f"{sort} {title}") else "record", f"{title}: {text}"[:300].strip(": "))
            if record and found:  # what stands in the title is seen nowhere else; what stands on the page is found below
                for one in references(title) or ([] if references(text) else found):
                    add("reference", one[0], archive=one[1], unit=one[2], doubt=one[3])
            value, inside = "" if record else node.value, True
        seen = references(value) if value and not value.startswith("@") else []
        for text, archive, unit, doubt in seen:
            add("reference", text, archive=archive, unit=unit, doubt=doubt)
        addresses = list(dict.fromkeys(URL.findall(unpacked(value)))) if fact["kind"] != "OBJE" else []
        for address in addresses:
            add("web", address)
        if value and node.tag == "NOTE" and not seen and not addresses and len(plain(value)) > 3:
            add("note", plain(value)[:300])
        for kid in node.kids:
            look(kid, inside)

    if fact["kind"] != "OBJE":
        look(node)
    return out


def leads(tree):
    ids, couples, sources = {row["xref"]: row["person_id"] for row in tree.people}, defaultdict(list), {}
    for row in tree.records:
        if row["kind"] == "SOUR":
            below = {node.tag: node.value for node in unpack(row["details"])}
            sources[row["xref"]] = (plain(below.get("TITL") or below.get("ABBR") or below.get("TEXT", ""))[:120], f"{below.get('_TYPE', '')} {below.get('PUBL', '')}")
    facts = tree.living_facts()
    for fact in facts:
        if fact["kind"] in ("HUSB", "WIFE") and fact["value"] in ids:
            couples[fact["owner"]].append(ids[fact["value"]])
    out = []
    for fact in facts:
        people = [ids[fact["owner"]]] if fact["owner"] in ids else couples.get(fact["owner"], [])
        out += of_fact(fact, people, sources) if people else []
    return list(dict.fromkeys(out))


class Survey:
    """The state of a tree: its ground, its lines, and the steps that promise most."""

    def __init__(self, tree, root=None):
        self.case, self.leads = from_tree(tree, tree.folder), leads(tree)
        case = self.case
        if not case.people:
            raise ValueError("the tree has nobody in it")
        self.root = root or next(iter(case.people))
        self.of = defaultdict(list)
        for lead in self.leads:
            self.of[lead.person].append(lead)
        self.ground = {person: min((lead.kind for lead in self.of[person]), key=GROUND.index, default="nothing") for person in case.people}
        self.pictures = sum(fact["kind"] == "OBJE" for fact in tree.living_facts())
        self.parents = {child: [parent for parent, link in above.items() if biological(link) and parent in case.people] for child, above in case.parents.items()}
        self.line, order = {self.root: 0}, [self.root]
        looped = circle({child: set(above) for child, above in self.parents.items()})
        for person in order:  # nearest first
            for parent in self.parents.get(person, ()):
                if parent not in self.line:
                    self.line[parent] = self.line[person] + 1
                    order.append(parent)
        self.above = {}  # how many ancestors stand on each person
        for person in reversed(order):
            self.above[person] = set().union(*({parent} | self.above.get(parent, set()) for parent in self.parents.get(person, ()))) if self.parents.get(person) and not looped else set()
        self.check = Check(case).run()

    def steps(self, most=8):
        """[(what to do, why)], the most useful first. What holds up more ancestors and lies nearer comes first."""
        case, out = self.case, []
        for one in self.check.found:
            if one.level == "conflict" and any(person in self.line for person in one.people):
                near = next(person for person in one.people if person in self.line)
                out.append((0, (-len(self.above[near]), self.line[near]), f"Look at a contradiction: {one.what}", one.look))
        for child in self.line:
            open_ones = [parent for parent in self.parents.get(child, ()) if case.links["parent-of", parent, child]["standing"] != "proven"]
            if not open_ones:
                continue
            carried = len(set(open_ones).union(*(self.above[parent] for parent in open_ones)))
            names, place = " and ".join(map(case.name, open_ones)), (-carried, self.line[child])
            own = [lead for lead in self.of[child] if lead.kind == "reference" and not lead.doubt and lead.event in ("born", "christened", "married", "")]
            born = next((event for event in case.by[child]["birth"] if event.date or event.place), None)
            if own:
                out.append((1, place, f"Read the record named at {case.name(child)}: {own[0].text}", f"It may name the parents, here {names}. {carried} ancestors stand on that, and the file shows no proof"))
            elif case.people[child].living != "deceased" and self.line[child] < 3:
                out.append((2, place, f"Look at home for a birth or marriage certificate of {case.name(child)}", f"It names the parents, here {names}. {carried} ancestors stand on that"))
            else:
                out.append((2, place, f"Find a record that names {names} as parent{'s' * (len(open_ones) > 1)} of {case.name(child)} ({f'born {born.shown()}' if born else 'no date or place of birth'})",
                            f"{carried} ancestors stand on that; ground now: {MEANS[self.ground[child]]}"))
        for person in self.line:
            if not self.parents.get(person):
                born = next((event for event in case.by[person]["birth"] if event.date and event.place), None)
                if born:
                    out.append((3, (self.line[person], 0), f"Go further back from {case.name(person)}, born {born.shown()}", f"The line ends here with a date and a place, so a guide can be asked: sources \"birth {born.shown()}\""))
        out.sort(key=lambda step: step[:2])
        # Not only the first kind: a person needs something to read, something to find and something new.
        picked = [step for kind in range(4) for step in [one for one in out if one[0] == kind][:max(2, most // 3)]]
        return [step[2:] for step in dict.fromkeys(picked)][:most]

    def data(self):
        case, count = self.case, Counter(self.ground.values())
        line = [person for person in self.line if person != self.root]
        units = defaultdict(set)
        for lead in self.leads:
            if lead.kind == "reference" and lead.unit:
                units[" ".join(part for part in (lead.archive, lead.unit) if part)].add(lead.person)
        return {"root": self.root, "people": len(case.people), "ancestors": len(line), "generations": max(self.line.values()),
                "born_with_date": sum(any(event.date for event in case.by[person]["birth"]) for person in case.people),
                "born_with_place": sum(any(event.place for event in case.by[person]["birth"]) for person in case.people),
                "ground": {kind: count[kind] for kind in GROUND}, "ground_of_ancestors": {kind: sum(self.ground[person] == kind for person in line) for kind in GROUND},
                "references": [vars(lead) for lead in self.leads if lead.kind == "reference"], "shared_books": {unit: sorted(people) for unit, people in units.items() if len(people) > 1},
                "web": sum(lead.kind == "web" for lead in self.leads), "pictures": self.pictures,
                "conflicts": sum(one.level == "conflict" for one in self.check.found), "unusual": sum(one.level == "unusual" for one in self.check.found),
                "steps": [{"do": do, "why": why} for do, why in self.steps()]}

    def report(self):
        one, case = self.data(), self.case
        out = [f"{one['people']} people. From {case.name(self.root)}: {one['ancestors']} ancestors in {one['generations']} generations.",
               f"Born: {one['born_with_date']} with a date, {one['born_with_place']} with a place. Dates against each other: {one['conflicts']} conflicts, {one['unusual']} unusual (see consistency).",
               "", "The best ground the file names, people in all (ancestors):"]
        out += [f"  {one['ground'][kind]:>5} ({one['ground_of_ancestors'][kind]})  {MEANS[kind]}" for kind in GROUND]
        shared = sorted(one["shared_books"].items(), key=lambda item: -len(item[1]))
        doubtful = sum(lead["doubt"] for lead in one["references"])
        out += ["", f"{len(one['references'])} references to archives" + (f", {doubtful} of them marked as doubtful" if doubtful else "") + f"; {one['web']} web addresses."]
        out += [f"  one book for {len(people)} people: {unit}" for unit, people in shared[:5]]
        if one["pictures"]:
            out.append(f"{one['pictures']} pictures are only named in the file. Download them while the site still has them.")
        out += ["", "Where to go first:"] + [f"  {n}. {step['do']}\n     {step['why']}" for n, step in enumerate(one["steps"], 1)]
        return "\n".join(out + ["", "All of this is what somebody wrote. A reference counts as a source only after the record was read."])
