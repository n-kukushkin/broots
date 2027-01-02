"""Build a family book from the registers of a case: one HTML file that needs no network."""
import argparse
import csv
import json
import re
import sys
import tempfile
import urllib.parse
from pathlib import Path

from . import book_labels, charts, textio
from .case import OPENING, Case, is_background, is_memory
from .chapters import Chapters, number
from .charts import cut, esc, year_of
from .family import Record, into_git
from .evidence import clean, split_ids, standing, status_of
from .look import CSS, PAGE, SCRIPT, WORDS
from . import together
from .prose import inline, markdown

PRIVATE = '<meta name="broots-include-living" content="yes">'
MARK = '<meta name="generator" content="broots book">'


def case_chapters(case):
    """Chapters whose events go into the timeline: a version for children repeats those of its story."""
    return [one for one in case.chapters.values() if one["version of"] not in case.chapters]


class Book:
    def __init__(self, case, title=None, subtitle="", reader=("", 0), labels=None):
        self.case, self.w = case, labels["words"] if labels else WORDS
        self.language = f'lang="{labels["lang"]}" dir="{labels["dir"]}"' if labels else 'lang="en"'
        self.title, self.subtitle, self.start = title or self.w["title"], subtitle, reader
        self.chapters = Chapters(self)

    def markdown(self, text):
        return markdown(text, self.case.people, self.case.artifacts, self.case.chapters)

    def text(self, line):
        return inline(line, self.case.people, self.case.artifacts, self.case.chapters)

    def person(self, pid, link=None):
        extra = []
        if link and link["open"]:
            extra.append(f'<span class="word">{self.w["possibly"]}</span> ')
        role = f' <span class="soft">({self.w["role"][link["role"]]})</span>' if link and link["role"] else ""
        role += f'<br><span class="soft">{esc(link["why"])}</span>' if link and link["open"] and link.get("why") else ""
        return "".join(extra) + f'<a href="#p-{esc(pid)}">{esc(self.case.name(pid))}</a>' + role

    def document(self, aid):
        return f'<a href="#d-{esc(aid)}">{esc(clean(self.case.artifacts[aid], "source_title") or aid)}</a>'

    def years(self, pid):
        row = self.case.people[pid]
        born, died = clean(row, "birth_estimate"), clean(row, "death_estimate")
        return esc(f"{born or '?'} – {died or '?'}") if born or died else ""

    def short(self, pid):
        row = self.case.people[pid]
        return charts.short(clean(row, "birth_estimate"), clean(row, "death_estimate"), ((pid, "birth") in self.case.unsure, (pid, "death") in self.case.unsure))

    def row(self, label, value):
        return f"<dt>{label}</dt><dd>{value}</dd>" if value else ""

    def claim(self, row):
        w, status = self.w, status_of(row)
        parts = [f'<span class="word">{esc(w["status"].get(status, status))}</span>']
        against = [i for i in split_ids(clean(row, "contradicting_artifact_ids")) if i in self.case.artifacts]
        for column, label in (("artifact_ids", w["sources"]), ("contradicting_artifact_ids", w["differs"])):
            ids = split_ids(clean(row, column))
            shown = [self.document(i) for i in ids if i in self.case.artifacts]
            if shown:
                parts.append(f"{label}: " + "; ".join(shown))
            if len(shown) < len(ids):
                parts.append(w["hidden_source"])
            if not ids and column == "artifact_ids":
                parts.append(w["no_source"])
        clash = self.clash(row, against) if against else ""
        # Sharing checks should not need to guess the translated birth label.
        birth = ' data-broots-event="birth"' if self.w is not WORDS and clean(row, "claim_type").casefold() == "birth" else ""
        return f'<li{birth} data-claim="{esc(clean(row, "claim_text"))}">{esc(clean(row, "claim_text"))}<br><span class="soft">{". ".join(parts)}.</span>{clash}</li>'

    def clash(self, row, against):
        """Both sides of a contradiction next to each other, and why one was preferred."""
        w, why = self.w, clean(row, "rationale")

        def side(ids, label):
            told = "".join(f'<p>{esc(cut(clean(self.case.artifacts[i], "summary"), 220))}</p><p class="soft">{self.document(i)}</p>' for i in ids if i in self.case.artifacts)
            return f"<div><b>{label}</b>{told}</div>" if told else ""

        why = f'<p><b>{w["why"]}:</b> {esc(why)}</p>' if why and not self.case.mentions_hidden(why) else ""
        return (f'<div class="clash"><p class="head">{w["clash"]}</p><div class="two">{side(split_ids(clean(row, "artifact_ids")), w["for"])}'
                f'{side(against, w["against"])}</div>{why}</div>')

    def memory(self, aid):
        row = self.case.artifacts[aid]
        date = clean(row, "record_date")
        return (f'<div class="memory"><p>{esc(clean(row, "summary"))}</p><p class="soft">{self.document(aid)}'
                f'{", " + esc(date) if date else ""}</p></div>')

    def person_page(self, pid):
        case, w = self.case, self.w
        face = charts.portraits(case).get(pid)
        out = [f'<section id="p-{esc(pid)}"{" class=new" if pid in case.stories else ""}>'
               + (f'<a class="portrait" href="#d-{esc(face)}" data-bg="{esc(face)}" aria-label="{esc(clean(case.artifacts[face], "source_title") or face)}"></a>' if face else "")
               + f'<h2>{esc(case.name(pid))}</h2><p class="soft">{self.years(pid)}</p>',
               f'<div class="path" data-path="{esc(pid)}" aria-live="polite"></div>']
        if pid in case.stories:
            out.append(f'<div class="prose">{self.markdown(case.stories[pid])}</div>')
        told = self.chapters.listed("people", pid)
        if told:
            out.append(f'<h3>{w["read_in"]}</h3><ul>' + "".join(f"<li>{one}</li>" for one in told) + "</ul>")
        for aid, row in case.artifacts.items():
            if aid in case.pictures and aid != face and re.search(r"photo", clean(row, "source_type"), re.I) and pid in split_ids(clean(row, "person_ids")):
                title = esc(clean(row, "source_title") or aid)
                out.append(f'<img src="{case.pictures[aid]}" alt="{title}"><p class="soft">{self.document(aid)}</p>')
        family = "".join(self.row(w[group], "<br>".join(self.person(p, link) for p, link in people))
                         for group, people in case.relatives(pid).items())
        if family:
            out.append(f"<dl>{family}</dl>")
        claims = [r for r in case.claims.values() if pid in split_ids(clean(r, "subject_person_ids"))]
        for heading, chosen in ((w["known"], [r for r in claims if standing(r) == "proven"]), (w["disputed"], [r for r in claims if standing(r) == "disputed"]),
                                (w["open"], [r for r in claims if standing(r) in ("open", "refuted")])):
            if chosen:
                out.append(f"<h3>{heading}</h3><ul>" + "".join(map(self.claim, chosen)) + "</ul>")
        mine = [aid for aid, r in case.artifacts.items() if pid in split_ids(clean(r, "person_ids"))]
        memories = [aid for aid in mine if is_memory(case.artifacts[aid])]
        if memories:
            out.append(f'<h3>{w["memories"]}</h3>' + "".join(map(self.memory, memories)))
        papers = [aid for aid in mine if aid not in memories]
        if papers:
            out.append(f'<h3>{w["documents"]}</h3><ul>' + "".join(f"<li>{self.document(a)}</li>" for a in papers) + "</ul>")
        return "\n".join(out) + "</section>"

    def contents(self):
        """The first page. With chapters it is the contents of a book, and the tree and the list of people get pages of their own."""
        case, w = self.case, self.w
        order = sorted(case.people, key=lambda p: -(year_of(clean(case.people[p], "birth_estimate")) or 0))
        items = "".join(f'<li>{self.person(p)} <span class="soft">{self.years(p)}</span><br>'
                        f'<span class="soft" data-near="{esc(p)}"></span></li>' for p in order)
        about = "".join(f"<p>{line}</p>" for line in w["about_text"])
        gone = f'<p>{w["left_out"]}</p>' if case.left_out or case.hidden_ids else ""
        opening = f'<div class="opening">{self.markdown(case.stories[OPENING])}</div>' if OPENING in case.stories else ""
        tree = charts.tree(case, w, self.short) if len(case.people) > 1 and case.links else ""
        found = charts.facts(case, w)
        figures = (f'<h2 id="figures">{w["figures"]}</h2><ul class="facts">' + "".join(f"<li><b>{number}</b><span>{text}</span></li>" for number, text in found) + "</ul>") if len(found) > 1 else ""
        everybody = f'<h2 id="people">{w["people"]}</h2><ul class="list">{items}</ul>'
        about = f'<h3>{w["about"]}</h3><div class="soft">{about}{gone}</div>'
        if not case.chapters:
            tree = f'<div class="wide print-page"><h2 id="tree">{w["tree"]}</h2>{tree}</div>' if tree else ""
            return f'<section id="contents">{opening}{tree}{figures}{everybody}{about}</section>', ""
        lives = "".join(f'<li>{self.person(p)} <span class="soft">{self.years(p)}</span>' + (f"<br>{esc(first[1])}" if (first := re.match(r"#+\s+(.+)", case.stories[p])) else "") + "</li>"
                        for p in case.people if p in case.stories)
        lives = f'<h2>{w["stories"]}</h2><ul class="list">{lives}</ul>' if lives else ""
        return (f'<section id="contents">{opening}{self.chapters.contents()}{lives}{figures}{about}</section>',
                self.chart("tree", w["tree"], tree) + f'<section class="new">{everybody}</section>')

    def chart(self, anchor, heading, drawing, note=""):
        note = f'<p class="soft">{note}</p>' if note else ""
        return f'<section id="{anchor}" class="new wide"><h2>{heading}</h2>{note}{drawing}</section>' if drawing else ""

    def events(self):
        """(year or None, date as written, text) from the lives of people and the dates of documents."""
        found = []
        for pid, row in self.case.people.items():
            for column, word, kind in (("birth_estimate", "born", "birth"), ("death_estimate", "died", "death")):
                maybe = f' <span class="word">({self.w["possibly"]})</span>' if (pid, kind) in self.case.unsure else ""
                if clean(row, column):
                    found.append((clean(row, column), f'{self.w[word]}: {self.person(pid)}{maybe}', pid))
        found += [(clean(r, "record_date"), self.document(aid), " ".join(split_ids(clean(r, "person_ids")))) for aid, r in self.case.artifacts.items()]
        found += [(e["date"], f'{self.w["lived"]}: {self.person(e["person_id"])}, {esc(e["place"])}' + (f' <span class="word">({self.w["possibly"]})</span>' if e["open"] else ""), e["person_id"]) for e in self.case.events if e["event_type"] == "lived"]
        for one in case_chapters(self.case):
            found += [(date, f'{esc(what)}{", " + esc(place) if place else ""} <span class="soft">({self.chapters.link(one)})</span>', " ".join(one["people"])) for date, what, place in one.events]
        rows = [(year_of(date), date, f'<span data-who="{esc(who)}">{text}</span>') for date, text, who in found]
        return sorted(rows, key=lambda r: (r[0] is None, r[0] or 0, r[1] if re.match(r"\d{4}", r[1]) else ""))

    def timeline(self):
        rows = "".join(f'<dt>{esc(date) or self.w["undated"]}</dt><dd>{text}</dd>' for _, date, text in self.events())
        lives = charts.lifelines(self.case, self.w)
        who = "".join(f'<option value="{esc(p)}">{esc(self.case.name(p))}</option>' for p in self.case.people)
        pick = f'<label class="pick screen" hidden>{self.w["whose"]}<select id="whose"><option value="">{self.w["everybody"]}</option>{who}</select></label>'
        return (f'<section id="timeline" class="new wide"><h2>{self.w["timeline"]}</h2>{pick}{lives}<h3>{self.w["events"]}</h3><dl class="years">{rows}</dl></section>')

    def sources(self, anchor, heading, ids, note=""):
        case, w, out = self.case, self.w, []
        for aid in ids:
            row = case.artifacts[aid]
            kept = ", ".join(filter(None, (clean(row, "repository_or_archive"), clean(row, "archival_reference"))))
            kind = clean(row, "source_type")
            label = book_labels.source_type(kind, w)
            facts = " · ".join(filter(None, (label, clean(row, "record_date"), clean(row, "place_as_written"))))
            title, picture = esc(clean(row, "source_title") or aid), case.pictures.get(aid)
            used = "".join(f'<li>{esc(clean(c, "claim_text"))} <span class="soft">{", ".join(self.person(p) for p in split_ids(clean(c, "subject_person_ids")))}</span></li>'
                           for c in case.claims.values() if aid in split_ids(clean(c, "artifact_ids")) and not is_memory(row))
            out.append(f'<article data-doc="{esc(aid)}"><h3 id="d-{esc(aid)}">{title}</h3><p class="soft">{esc(facts)}</p>'
                       + (f'<img src="{picture}" alt="{title}">' if picture else "") +
                       f'<p>{esc(clean(row, "summary"))}</p><dl>'
                       + self.row(w["named"], esc(clean(row, "names_as_written"))) + self.row(w["kept"], esc(kept)) + self.row(w["link"], self.web(row))
                       + self.row(w["people"], "<br>".join(map(self.person, split_ids(clean(row, "person_ids"))))) + "</dl>"
                       + (f'<div class="used"><p class="soft">{w["used"]}</p><ul>{used}</ul></div>' if used else "")
                       + (f'<p class="used"><span class="soft">{w["read_in"]}:</span> {"; ".join(told)}</p>' if (told := self.chapters.listed("sources", aid)) else "") + "</article>")
        return f'<section id="{anchor}" class="new"><h2>{heading}</h2>{note}{"".join(out)}</section>' if out else ""

    @staticmethod
    def web(row):
        address = clean(row, "public_link")
        address = address if re.match(r"https?://", address, re.I) else ""
        return f'<a href="{esc(address)}" rel="noreferrer">{esc(urllib.parse.unquote(address))}</a>' if address else ""

    def reader(self):
        w, (who, steps_up) = self.w, self.start
        people = "".join(f'<option value="{esc(p)}"{" selected" if p == who else ""}>{esc(self.case.name(p))}</option>' for p in self.case.people)
        steps = "".join(f'<option value="{n}"{" selected" if n == steps_up else ""}>{text}</option>' for n, text in enumerate([w["self"], *w["gen"]]))
        return (f'<div class="reader" hidden><label>{w["reader"]}<select id="who"><option value="">{w["choose"]}</option>{people}</select></label>'
                f'<label>{w["i_am"]}<select id="gen">{steps}</select></label><p>{w["reader_note"]}</p></div>')

    def cover(self):
        case, w = self.case, self.w
        known = [year for p in case.people.values() for column in ("birth_estimate", "death_estimate") if (year := year_of(clean(p, column)))]
        under = self.subtitle or (f"{min(known)} – {max(known)}" if len(set(known)) > 1 else "")
        faces = "".join(f'<a href="#p-{esc(p)}" data-bg="{esc(aid)}" aria-label="{esc(case.name(p))}"></a>' for p, aid in list(charts.portraits(case).items())[:12])
        strip = "".join(f'<a href="{address}"><b>{number}</b> {text}</a>' for number, text, address in charts.figures(case, w, is_memory))
        warning = f'<p class="warn">{w["private"]}</p>' if case.living else ""
        return (f'<header><div class="in"><h1><a href="#contents">{esc(self.title)}</a></h1>' + (f'<p class="under">{esc(under)}</p>' if under else "")
                + (f'<div class="faces">{faces}</div>' if faces else "") + (f'<div class="strip">{strip}</div>' if strip else "") + f'{warning}{self.reader()}</div></header>')

    def html(self):
        """The finished page, checked as a whole."""
        page = self.render()
        self.case.check(page)
        return page

    def render(self):
        case, w = self.case, self.w
        memories = [a for a, r in case.artifacts.items() if is_memory(r)]
        around = [a for a, r in case.artifacts.items() if is_background(r)]
        papers = [a for a in case.artifacts if a not in memories and a not in around]
        fan, places = charts.fans(case, w, self.short), charts.world_map(case, w)
        contents, apart = self.contents()
        body = [contents, *map(self.chapters.page, case.chapters.values()), apart, *map(self.person_page, case.people),
                self.chart("fan", w["fan"], fan, w["fan_note"]), self.chart("map", w["map"], places), self.timeline(),
                self.sources("documents", w["documents"], papers),
                self.sources("memories", w["memories"], memories, f'<p class="soft">{w["memory_note"]}</p>'),
                self.sources("background", w["background"], around, f'<p class="soft">{w["background_note"]}</p>')]
        tabs = [("contents", True), ("tree", 'id="tree"' in contents + apart), ("people", apart), ("fan", fan), ("map", places), ("timeline", True), ("documents", papers), ("memories", memories), ("background", around)]
        nav = "".join(f'<a href="#{key}">{w[key]}</a>' for key, there in tabs if there)
        data = json.dumps({"names": {p: case.name(p) for p in case.people}, "edges": case.edges(), "words": w["js"]},
                          ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
        return f"""<!DOCTYPE html>
<html {self.language}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="robots" content="noindex">{MARK}{PRIVATE if case.living else ""}{f'<meta name="broots-revision" content="{case.revision}">' if case.revision else ""}<title>{esc(self.title)}</title><style>{CSS}</style></head><body>
{self.cover()}<nav><div class="in">{nav}</div></nav>
{f'<p class="draft">{esc(w["draft"].format(case.conflicts))}</p>' if case.conflicts else ""}<main>{"".join(body)}</main><dialog id="paper"><form method="dialog"><button>{w["close"]}</button></form><p class="asked"></p><div class="sheet"></div></dialog>
<script type="application/json" id="data">{data}</script><script>{SCRIPT}{PAGE}</script></body></html>
"""


STEPS = ["self", "child", "grandchild", "great-grandchild"]


def write(path, text):
    """Replace only an earlier book, never another file."""
    path = Path(path)
    if path.exists():
        previous = path.read_text(encoding="utf-8", errors="replace")
        if MARK not in previous:
            raise ValueError(f"{path} exists and is not a broots book; nothing was changed")
        # Older books lack the marker. Keep them intact on the first private build.
        if MARK + PRIVATE in text and MARK + PRIVATE not in previous:
            raise ValueError("Use a separate --out for --include-living. This book is not marked private")
        # A plain rebuild uses English. Keep it from replacing a translated edition.
        language = re.compile(r'<html lang="([^"]+)"')
        old, new = language.search(previous), language.search(text)
        if old and new and old[1].lower() != new[1].lower():
            raise ValueError("This book uses another language. Supply its --labels or choose a different --out")
    textio.replace(path, text)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots book", description=__doc__)
    parser.add_argument("--family", default="family.md", help="the record of a small case (default: family.md in this folder)")
    parser.add_argument("--case-dir", help="instead of family.md: folder with person-register.csv and, if any, the other registers and stories/")
    parser.add_argument("--out", default="book.html", help="HTML file to write (default: book.html)")
    parser.add_argument("--label-template", action="store_true", help="print the JSON to translate for this reader and exit")
    parser.add_argument("--labels", type=Path, help="local JSON with the book language, direction and translated labels")
    parser.add_argument("--title")
    parser.add_argument("--subtitle", default="", help="a line under the title (default: the years of the book)")
    parser.add_argument("--for", dest="reader", default="", metavar="ID", help="a copy for one reader: the person of the book whom they know")
    parser.add_argument("--as", dest="who", default="self", choices=STEPS, help="who the reader is to that person (default: self)")
    parser.add_argument("--chapters", metavar="NAMES", help="only these chapters, in this order: names of files in stories/, with commas between them")
    parser.add_argument("--include-living", action="store_true", help="private copy with everybody, marked as such")
    parser.add_argument("--namesake", action="append", default=[], metavar="ID",
                        help="a deceased person who shares a name with someone hidden; their name is then allowed everywhere")
    parser.add_argument("--draft", action="store_true", help="build it although the places of the folder contradict each other; the book says so on top")
    args = parser.parse_args(argv)
    if args.label_template:
        print(json.dumps(book_labels.template(), indent=2))
        return 0
    try:
        labels = book_labels.read(args.labels) if args.labels else None
        words = labels["words"] if labels else WORDS
        home = Path(args.case_dir) if args.case_dir else Path(args.family).parent
        name = "family.md" if args.case_dir else Path(args.family).name  # a copy under another name is compared like the original
        if args.draft and args.include_living:
            raise ValueError("a draft never shows somebody who may be living. Settle the contradiction first, or build the draft without --include-living")
        seen = together.view(home, name)
        if seen.hard and not args.draft and (args.case_dir or "family.md" not in seen.invalid):  # its own mistakes are listed when it is read, below
            raise ValueError("no book was built, because this folder contradicts itself:\n  " + "\n  ".join(seen.hard[:10])
                             + "\nCorrect the place that is wrong. To look at it as it stands: --draft")
        if seen.lives:
            raise ValueError(f"no book was built: {', '.join(seen.lives[:5])} are living in one place and dead in the other. Decide this first")
        if args.case_dir:
            case = Case(args.case_dir, args.include_living, args.namesake, together.alive(seen))
        else:
            record = Record(args.family)
            with tempfile.TemporaryDirectory() as folder:
                record.write_case(folder, born=words["born"], died=words["died"], lived=words["lived"])
                case = Case(folder, args.include_living, args.namesake, together.alive(seen))
            case.notes += into_git(args.out, args.family) + record.notes + [f'{name}:{number} still repeats the corrected value "{wrong}"'
                                          for name, number, _, wrong in record.repeated()]
        case.revision, case.conflicts = seen.revision, len(seen.hard)
        if args.reader and args.reader not in case.people:
            raise ValueError(f"--for {args.reader}: no such person is shown")
        if args.chapters:
            wanted = [name.strip() for name in args.chapters.split(",") if name.strip()]
            missing = [name for name in wanted if name not in case.chapters]
            if missing:
                raise ValueError(f"--chapters: there is no chapter {', '.join(missing)} in this book")
            own = {name: one for name, one in case.chapters.items() if one["version of"] in wanted and name not in wanted}
            case.chosen = True
            case.chapters = {**{name: case.chapters[name] for name in wanted}, **own}
        if seen.revision and together.revision(home, name) != seen.revision:
            raise ValueError("no book was built: somebody changed the family while it was being read. Try again")
        write(args.out, Book(case, args.title, args.subtitle, (args.reader, STEPS.index(args.who)), labels).html())
    except (OSError, ValueError, csv.Error) as error:
        print(f"broots book: {error}", file=sys.stderr)
        return 2
    for note in case.notes:
        print(f"note: {note}", file=sys.stderr)
    print(f"{args.out}: {len(case.people)} people, {len(case.artifacts)} sources, {len(case.pictures)} pictures, {len(case.stories)} stories, {len(case.chapters)} chapters. "
          "Read it before you share it: first names alone, pet names, descriptions and pictures of living people are not recognised.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
