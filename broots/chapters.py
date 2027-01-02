"""Chapters: texts of the book that stand on their own and may be about any number of people, papers, places and other chapters.

A chapter is a file in stories/. It opens with a title and a few lines about itself, then "---", then the text:

    # The saw
    - kind: story
    - people: P-10, P-11
    - sources: S-8, S-16
    - lead: One sentence that makes somebody want to read on.
    ---
    He had carried it for four thousand miles ...

The format is described in broots/guides/family-book.md.
"""
import copy
import re

from . import charts
from .charts import cut, esc

# What a chapter may be. Any other word is printed as it is written: the list helps to think, it does not limit.
KINDS = {
    "story": "A story", "biography": "A life", "couple": "Two people", "generations": "Through the generations", "family line": "A family line",
    "event": "A day in history", "place": "A place", "investigation": "An investigation", "forgotten": "Nearly forgotten",
    "crossing paths": "Crossing paths", "photograph": "A photograph", "heirloom": "A thing that was kept", "theme": "One theme, many lives",
    "history": "The world around them", "children": "For children", "research note": "How we know", "open question": "Still open",
}
ONE = ("kind", "part", "order", "years", "lead", "picture", "version of")
MANY = ("people", "families", "places", "sources", "chapters", "mistakes")
NAME = re.compile(r"[\w-]+")
PERSON_FILE = re.compile(r"P-\d+")
LINK = re.compile(r"(!?)\[([^\]]*)\]\(([^)]*)\)")
DRAWN = ("compare", "map", "lives", "tree")
TEXT = ("history", "research", "question", "reveal", "aside")


def number(text):
    """"p-3 (Grace)" is P-3."""
    found = re.fullmatch(r"\s*([PS]-\d+)\s*(?:\(.*\))?\.?\s*", text, re.I)
    return found[1].upper() if found else text.strip()


class Chapter:
    def __init__(self, name, text):
        self.name, self.title, self.notes, self.events, self.also = name, "", [], [], {}
        self.fields = {**{key: "" for key in ONE}, **{key: [] for key in MANY}}
        lines = re.sub(r"<!--.*?(-->|\Z)", "", text, flags=re.S).strip().splitlines()
        if lines and re.match(r"#\s+\S", lines[0]):
            self.title = lines.pop(0).lstrip("# ").strip()
        head = next((i for i, line in enumerate(lines) if line.strip() == "---"), None)
        self.text = "\n".join(lines if head is None else lines[head + 1:]).strip()
        for line in lines[:head or 0]:
            found = re.match(r"[-*]\s+([A-Za-z ]+?)\s*:\s*(.*)", line.strip())
            key, value = (found[1].casefold(), found[2].strip()) if found else ("", "")
            if key == "event":
                self.events.append([part.strip() for part in (value + "||").split("|")[:3]])
            elif key == "chapters":
                for one in filter(None, (part.strip() for part in re.split(r",(?![^()]*\))", value))):
                    other = re.fullmatch(r"([\w-]+)\s*(?:\((.*)\))?", one)
                    if other:
                        self.also[other[1]] = other[2] or ""
                        self.fields[key].append(other[1])
                    else:
                        self.notes.append(f"write \"chapters:\" as names of files, with a reason in brackets: {one!r}")
            elif key in MANY:
                self.fields[key] += [number(part) if key in ("people", "sources") else part.strip() for part in re.split("[;,]" if key in ("people", "sources") else ";", value) if part.strip()]
            elif key in ONE:
                self.fields[key] = value
            elif line.strip():
                self.notes.append(f"not read at the top: {line.strip()[:60]!r}")
        self.unread = [note for note in self.notes if note.startswith("not read")]
        self.whole = bool(self.title and self.fields["kind"] and self.text)
        # What the text itself points to belongs to the chapter, whether or not the top repeats it.
        for _, _, target in LINK.findall(self.text):
            target = number(target.strip().lstrip("#"))
            key = "chapters" if target.startswith("chapter:") else "people" if target.startswith("P-") else "sources"
            self.add(key, target[8:] if key == "chapters" else target)
        for kind, rest, _ in blocks(self.text):
            if kind in DRAWN:
                for target in rest.split():
                    self.add("sources" if kind == "compare" else "people", number(target.strip(",;")))
        for key in ("picture",):
            if self.fields[key]:
                self.add("sources", self.fields[key])

    def __getitem__(self, key):
        return self.fields[key]

    def add(self, key, value):
        if value and value not in self.fields[key] and not re.match(r"\w+:", value):
            self.fields[key].append(value)

    @property
    def label(self):
        kind = self["kind"]
        return KINDS.get(kind.casefold(), kind[:1].upper() + kind[1:])

    @property
    def order(self):
        found = re.match(r"\d+", self["order"])
        return (int(found[0]) if found else 10 ** 6, self.title)

    def words(self):
        """Every word a reader can see, for the check that nobody hidden is named."""
        shown = [self.title, *(self[key] for key in ONE), *self["families"], *self["places"], *self.also.values(), *(" ".join(one) for one in self.events)]
        return " | ".join(shown), re.sub(r"^:::.*?$", lambda m: "\n" + m[0].strip(": ") + ".\n", self.text, flags=re.M)

    def problems(self, people, sources, chapters):
        """What this chapter points to and is not there."""
        found = [f"there is no person {one}" for one in self["people"] if one not in people]
        found += [f"there is no source {one}" for one in self["sources"] if one not in sources]
        found += [f"there is no chapter {one}" for one in (*self["chapters"], self["version of"]) if one and one not in chapters]
        found += [f"unknown block \"::: {kind}\", shown as an aside" for kind, _, _ in blocks(self.text) if kind and kind not in DRAWN + TEXT]
        if self.text.count("\n:::") + self.text.startswith(":::") and not balanced(self.text):
            found.append("a block \":::\" is not closed with a line \":::\"")
        return self.notes + found


def balanced(text):
    marks = [line.strip() for line in text.splitlines() if line.strip().startswith(":::")]
    depth = 0
    for mark in marks:
        kind = mark.strip(": ").split(" ")[0]
        if kind in DRAWN:
            continue
        depth += 1 if kind else -1
        if depth not in (0, 1):
            return False
    return depth == 0


def blocks(text):
    """The text in pieces: (kind or "", what follows the kind, body). "::: map P-1 P-2" draws and has no body; the others run to a line ":::"."""
    pieces, kind, rest, body = [], "", "", []
    for line in text.splitlines():
        mark = re.match(r"\s*:::\s*(.*)", line)
        if not mark:
            body.append(line)
            continue
        if kind or "\n".join(body).strip():
            pieces.append((kind, rest, "\n".join(body)))
        word, _, after = mark[1].strip().partition(" ")
        kind, rest, body = word.casefold(), after.strip(), []
        if kind in DRAWN:
            pieces.append((kind, rest, ""))
            kind, rest = "", ""
    if kind or "\n".join(body).strip():
        pieces.append((kind, rest, "\n".join(body)))
    return pieces


def is_person_file(name, people, hidden):
    return name in people or name in hidden or bool(PERSON_FILE.fullmatch(name))


def only(case, people):
    """The same case with fewer people, for a small drawing inside a chapter."""
    small = copy.copy(case)
    small.people = {p: case.people[p] for p in people if p in case.people}
    small.links = {key: link for key, link in case.links.items() if key[1] in small.people and key[2] in small.people}
    small.events = [event for event in case.events if event["person_id"] in small.people]
    return small


class Chapters:
    """Draws the chapters of a book. The book gives the words, the people and the papers."""

    def __init__(self, book):
        self.book, self.case, self.w = book, book.case, book.w
        self.all = book.case.chapters

    def label(self, chapter):
        return self.w.get("kinds", {}).get(chapter["kind"].casefold(), chapter.label)

    def own(self):
        """Chapters in the order of the book, without the versions that belong to another chapter."""
        return [one for one in self.all.values() if one["version of"] not in self.all]

    def versions(self, name):
        return [one for one in self.all.values() if one["version of"] == name]

    def link(self, chapter, text=None):
        return f'<a href="#c-{esc(chapter.name)}">{esc(text or chapter.title)}</a>'

    def listed(self, key, value):
        """"Read more" on the page of a person or a paper."""
        return [self.link(one) + f' <span class="soft">{esc(self.label(one))}</span>' for one in self.all.values() if value in one[key]]

    def figure(self, aid, caption="", cls=""):
        row = self.case.artifacts.get(aid)
        if row is None or aid not in self.case.pictures:
            return ""
        title = row.get("source_title") or aid
        return (f'<figure{cls}><a href="#d-{esc(aid)}"><img data-pic="{esc(aid)}" alt="{esc(title)}"></a>'
                f'<figcaption>{self.book.text(caption) if caption else esc(title)}</figcaption></figure>')

    def body(self, chapter):
        out = []
        for kind, rest, text in blocks(chapter.text):
            if not kind:
                out.append(self.prose(text))
            elif kind == "compare":
                sides = "".join(self.side(aid.strip(",;")) for aid in rest.split())
                out.append(f'<div class="two sides">{sides}</div>' if sides else "")
            elif kind in DRAWN:
                small = only(self.case, [p.strip(",;") for p in rest.split()])
                drawing = (charts.world_map(small, self.w, plain=True) if kind == "map" else charts.lifelines(small, self.w) if kind == "lives"
                           else charts.tree(small, self.w, self.book.short) if len(small.people) > 1 else "")
                out.append(f'<div class="wide drawing">{drawing}</div>' if drawing else "")
            elif kind == "reveal":
                out.append(f'<details class="reveal"><summary>{self.book.text(rest or self.w["reveal"])}</summary>{self.prose(text)}</details>')
            else:
                heading = rest or self.w["box"].get(kind, "")
                out.append(f'<aside class="box {kind if kind in TEXT else "aside"}">' + (f"<h4>{self.book.text(heading)}</h4>" if heading else "") + self.prose(text) + "</aside>")
        return "".join(out)

    def prose(self, text):
        """Paragraphs, with pictures that stand on a line of their own."""
        out, rest = [], []
        for line in text.splitlines():
            picture = re.fullmatch(r"\s*!\[([^\]]*)\]\(\s*#?([^)]*?)\s*\)\s*", line)
            if picture:
                out += [self.book.markdown("\n".join(rest)), self.figure(picture[2], picture[1])]
                rest = []
            else:
                rest.append(line)
        return "".join([*out, self.book.markdown("\n".join(rest))])

    def side(self, aid):
        row = self.case.artifacts.get(aid)
        if row is None:
            return ""
        return (f'<div>{self.figure(aid)}<p>{esc(cut(row.get("summary") or "", 320))}</p>'
                f'<p class="soft">{self.book.document(aid)}</p></div>')

    def page(self, chapter):
        case, w, name = self.case, self.w, chapter.name
        first = self.all.get(chapter["version of"], chapter)
        family = [first, *self.versions(first.name)]
        switch = "".join(f'<a href="#c-{esc(one.name)}"{" class=on" if one is chapter else ""}>{esc(self.label(one) if one is not first else w["whole"])}</a>'
                         for one in family) if len(family) > 1 else ""
        people = [p for p in chapter["people"] if p in case.people]
        faces = charts.portraits(case)
        heads = "".join(f'<a href="#p-{esc(p)}">' + (f'<i data-bg="{esc(faces[p])}"></i>' if p in faces else "") + f'{esc(case.name(p))}</a>' for p in people)
        picture = self.figure(chapter["picture"], cls=' class="lead"') if chapter["picture"] else ""
        out = [f'<section id="c-{esc(name)}" class="new chapter{" children" if chapter["kind"].casefold() == "children" else ""}">'
               f'<p class="kind">{esc(chapter["part"] + " · " if chapter["part"] else "")}{esc(self.label(chapter))}{esc(" · " + chapter["years"] if chapter["years"] else "")}</p>'
               f'<h2>{esc(chapter.title)}</h2>' + (f'<p class="lead">{self.book.text(chapter["lead"])}</p>' if chapter["lead"] else "")
               + (f'<p class="switch screen">{switch}</p>' if switch else "") + picture + f'<div class="prose">{self.body(chapter)}</div>', '<footer>']
        if people:
            out.append(f'<h3>{w["in_chapter"]}</h3><p class="heads">{heads}</p>')
        onward = self.onward(chapter)
        if onward:
            out.append(f'<h3>{w["onward"]}</h3><ul class="onward">{onward}</ul>')
        papers = [aid for aid in chapter["sources"] if aid in case.artifacts]
        rows = self.book.row(w["behind"], "; ".join(map(self.book.document, papers)))
        for key, kind in (("places", "place"), ("families", "family line")):
            rows += self.book.row(w[key], "; ".join(self.about(kind, key, one, chapter) for one in chapter[key]))
        if rows:
            out.append(f"<dl>{rows}</dl>")
        return "".join(out) + "</footer></section>"

    def about(self, kind, key, value, here):
        """The name of a place or family, linked to the chapter that is about it."""
        found = next((one for one in self.all.values() if one["kind"].casefold() == kind and value in one[key] and one is not here), None)
        return self.link(found, value) if found else esc(value)

    def onward(self, chapter):
        """Where to go from here, each with its reason; without a choice of the author, the next chapter of the book."""
        chosen = [self.all[one] for one in chapter["chapters"] if one in self.all and one != chapter.name]
        own = self.own()
        if not chosen and chapter in own:
            chosen = own[own.index(chapter) + 1:][:1]
        return "".join(f'<li>{self.link(one)}' + (f'<br><span class="soft">{esc(chapter.also.get(one.name) or one["lead"])}</span>' if chapter.also.get(one.name) or one["lead"] else "") + "</li>"
                       for one in chosen)

    def card(self, chapter, big=False):
        picture = chapter["picture"] or next((aid for aid in chapter["sources"] if aid in self.case.pictures), "")
        young = "".join(f' <a class="also" href="#c-{esc(one.name)}">{esc(self.label(one))}</a>' for one in self.versions(chapter.name))
        return (f'<li{" class=big" if big else ""}><a class="cover" href="#c-{esc(chapter.name)}" tabindex="-1" aria-hidden="true"' + (f' data-bg="{esc(picture)}"' if picture in self.case.pictures else "") + "></a>"
                f'<div><p class="kind">{esc(self.label(chapter))}{esc(" · " + chapter["years"] if chapter["years"] else "")}</p><h3>{self.link(chapter)}</h3>'
                + (f'<p>{self.book.text(chapter["lead"])}</p>' if chapter["lead"] else "") + f"{young}</div></li>")

    def contents(self):
        """The chapters on the first page, part by part."""
        parts = {}
        for one in self.own():
            if self.book.case.chosen and parts and list(parts)[-1][1] != one["part"]:
                parts[len(parts), one["part"]] = []  # in an order somebody chose a part may come twice
            key = list(parts)[-1] if self.book.case.chosen and parts else (0, one["part"])
            parts.setdefault(key, []).append(one)
        out, first = [], True
        for (_, part), chapters in parts.items():
            cards = "".join(self.card(one, first and i == 0) for i, one in enumerate(chapters))
            out.append((f'<h2 class="part">{esc(part)}</h2>' if part else "") + f'<ul class="cards">{cards}</ul>')
            first = False
        return f'<div class="chapters">{"".join(out)}</div>' if out else ""
