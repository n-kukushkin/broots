"""Build a family book from the registers of a case: one HTML file that needs no network."""
import argparse
import base64
import csv
import html
import json
import re
import sys
import tempfile
import unicodedata
import urllib.parse
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path

from .family import Record, into_git
from .impact import LOOKALIKES, NON_BIOLOGICAL, OPEN, SUPPORTED, clean

MARK = '<meta name="generator" content="broots book">'
SAFE_ID = re.compile(r"[\w.-]+")
MEMORY = ("memory", "oral", "interview", "recollection", "memoir")
UNPROVEN = SUPPORTED | OPEN  # every status this program knows, apart from "contradicted"

WORDS = {
    "title": "Family book", "contents": "People", "timeline": "Timeline", "documents": "Documents",
    "memories": "Family memories", "about": "How to read this book", "reader": "Whom in the book do you know?",
    "choose": "choose a person", "self": "I am this person", "gen": ["their child", "their grandchild", "their great-grandchild"],
    "i_am": "Who are you to them?", "you": "You", "possibly": "possibly", "parents": "Parents", "children": "Children",
    "partners": "Spouses", "known": "What we know", "sources": "Sources", "differs": "Told or written differently",
    "hidden_source": "Some sources are left out of this book", "no_source": "No source yet", "open": "Still open",
    "born": "Born", "died": "Died", "undated": "Without a year", "people": "People", "kept": "Kept at", "link": "Web page", "named": "Names",
    "memory_note": "These are memories, not documents. They are kept even where a document says otherwise.",
    "status": {"single-source": "one source", "corroborated": "several independent sources",
               "strongly-corroborated": "many independent sources", "hypothesis": "a guess, not proven",
               "unresolved": "unresolved", "family-memory": "known only from family memory", "unassessed": "not assessed", "contradicted": "sources say otherwise"},
    "role": {"legal": "legal", "adoptive": "adoptive", "foster": "foster", "guardianship": "guardian", "guardian": "guardian",
             "step": "step-parent", "household": "same household", "social": "raised the child", "godparent": "godparent"},
    "private": "Private copy: living people are included. Do not pass it on without their consent.",
    "about_text": ["“Possibly” beside a relative means that the link is not proven.",
                   "Each statement says how many sources support it. Family memories stand apart from documents.",
                   "To get a PDF, choose Print in the browser and save as PDF."],
    "left_out": "Some records are left out because they name people who are living, may be living, or are not in the list of people.",
    "js": {"self": "This is you.", "anc": ["your parent", "your grandparent", "your great-grandparent"], "great": "great-",
           "far": "your ancestor, generations back: ", "desc": "your descendant", "common": "You are both descended from ",
           "family": "Connected with you through other relatives.", "none": "No path from you is known.",
           "possibly": "Possibly: one link on the way is not proven.", "possibly_word": "possibly", "you": "You"},
}

CSS = """
:root{--ink:#22252b;--soft:#5b626d;--line:#cfd3d8;--paper:#fbfaf7;--accent:#285a68;--memory:#f3ead8}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:18px/1.6 Georgia,"PT Serif",serif}
main,header,nav{max-width:42rem;margin:auto;padding:0 1.1rem}
header{padding-top:2rem}h1,h2,h3{line-height:1.25;text-wrap:balance;font-weight:400}h1{font-size:2.2rem;margin:.2rem 0}
h2{font-size:1.75rem;margin:2.2rem 0 .3rem}h3{font-size:1.1rem;font-weight:700;margin:1.7rem 0 .3rem}
h1,h2,h3,p,li,dt,dd,option{unicode-bidi:plaintext}
a{color:var(--accent);text-underline-offset:.18em}p,ul{margin:.5rem 0}li{margin:.4rem 0}
nav{display:flex;flex-wrap:wrap;gap:.2rem 1.2rem;border-bottom:1px solid var(--line);padding-top:.6rem;padding-bottom:.6rem}
nav a{padding:.45rem 0;font-size:.95rem}.soft{color:var(--soft);font-size:.9rem}.word{font-style:italic}
.memory{background:var(--memory);padding:.7rem 1rem;margin:1rem 0}.warn{border:2px solid #9b3322;padding:.6rem 1rem}
.reader{margin:1.2rem 0;display:flex;flex-wrap:wrap;gap:.8rem}.reader label{font-size:.85rem;color:var(--soft);flex:1 1 9rem;min-width:0;display:flex;flex-direction:column;justify-content:space-between}
select{width:100%;font:inherit;color:var(--ink);background:#fff;border:1px solid var(--soft);min-height:44px;max-width:100%;padding:.3rem .5rem}
.path{border-left:3px solid var(--accent);padding-left:.9rem;margin:1rem 0}.path:empty{display:none}
.list{list-style:none;padding:0}.list li{border-bottom:1px solid var(--line);padding:.5rem 0}
dl{display:grid;grid-template-columns:6.5rem 1fr;gap:.4rem 1rem}dt{color:var(--soft)}dd{margin:0;min-width:0;overflow-wrap:anywhere}
img{display:block;max-width:100%;height:auto;margin:.8rem 0;border:1px solid var(--line)}
.paged section{display:none}.paged section.on{display:block}
a:focus-visible,select:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
@media print{@page{margin:18mm 16mm}body{background:none;font-size:11pt}nav,.reader,.screen{display:none}
 main,header{max-width:none;padding:0}.paged section,section{display:block}section.new{break-before:page}
 h2,h3{break-after:avoid}img{max-height:20cm}li,dd,img,.memory,.path,section:not(.new):not(#contents){break-inside:avoid}h2+p,.path{break-after:avoid}a{color:inherit;text-decoration:none}.memory{background:none;border:1px solid var(--soft)}}
"""

# relate() is a pure function so that it can be tested on its own.
SCRIPT = """
function relate(edges,from,gen,to){
 function walk(kinds,proven){var seen=Object.create(null),queue=[from];seen[from]=[];
  while(queue.length){var p=queue.shift();if(p===to)return seen[p];
   (edges[p]||[]).forEach(function(e){if(kinds.indexOf(e[1])<0||(proven&&e[2])||seen[e[0]])return;seen[e[0]]=seen[p].concat([e]);queue.push(e[0])})}
  return null}
 var all=['u','d','s'],r=walk(['u'],true)||walk(['u'],false)||walk(all,true)||walk(all,false);if(!r)return null;
 var kinds=new Array(gen+1).join('u')+r.map(function(e){return e[1]}).join(''),up=kinds.match(/^u*/)[0].length;
 return {people:[from].concat(r.map(function(e){return e[0]})),open:r.map(function(e){return e[2]}),unsure:r.some(function(e){return e[2]}),
  kind:!kinds?'self':/^u+$/.test(kinds)?'anc':/^d+$/.test(kinds)?'desc':/^u+d+$/.test(kinds)?'common':'family',
  steps:kinds.length,turn:up<gen?null:[from].concat(r.map(function(e){return e[0]}))[up-gen]}}
"""
PAGE = """
(function(){var D=JSON.parse(document.getElementById('data').textContent),W=D.words,who=document.getElementById('who'),gen=document.getElementById('gen');
 function ancestor(n){return n<=W.anc.length?W.anc[n-1]:W.great&&n<7?W.anc[1].replace('grand',new Array(n-1).join(W.great)+'grand'):W.far+n}
 function link(id){var a=document.createElement('a');a.href='#p-'+encodeURIComponent(id);a.textContent=D.names[id];return a}
 function fill(box,id,full){box.textContent='';if(!who.value)return;var g=+gen.value,r=relate(D.edges,who.value,g,id),line=document.createElement(full?'p':'span');box.appendChild(line);
  if(!r){line.textContent=W.none;return}
  var t={self:W.self,anc:ancestor(r.steps),desc:W.desc,common:W.common,family:W.family}[r.kind];
  line.textContent=t.charAt(0).toUpperCase()+t.slice(1);if(r.kind==='common')line.textContent+=D.names[r.turn];if(!/\\.$/.test(line.textContent))line.textContent+='.';
  if(r.unsure)line.textContent+=' '+W.possibly;
  if(!full||r.kind==='self')return;var p=document.createElement('p');p.className='soft';
  if(g){p.append(W.you);for(var i=1;i<g;i++)p.append(' → '+ancestor(i));p.append(' → ')}
  r.people.forEach(function(x,i){if(i)p.append(' → '+(r.open[i-1]?W.possibly_word+' ':''));p.append(!g&&!i?W.you:link(x))});box.appendChild(p)}
 function reader(){document.querySelectorAll('[data-path]').forEach(function(b){fill(b,b.dataset.path,true)});document.querySelectorAll('[data-near]').forEach(function(b){fill(b,b.dataset.near,false)})}
 function show(){var id='';try{id=decodeURIComponent(location.hash.slice(1))}catch(e){}
  var t=id&&document.getElementById(id),s=t&&t.closest('section')||document.getElementById('contents');
  document.querySelectorAll('section').forEach(function(x){x.classList.toggle('on',x===s)});if(t&&t!==s)t.scrollIntoView();else if(id)scrollTo(0,0)}
 document.body.classList.add('paged');document.querySelector('.reader').hidden=false;who.onchange=gen.onchange=reader;window.onhashchange=show;show();reader()})();
"""


def esc(text):
    return html.escape(str(text), quote=True)


# Family papers may be in Russian. Its letters are written as codes: the repository is in English only.
VOWELS = "\u0430\u0435\u0438\u043e\u0443\u044b\u044d\u044e\u044f\u044caeiouy"
PATRONYMIC = re.compile(r".+(\u043e\u0432\u0438\u0447|\u0435\u0432\u0438\u0447|\u0438\u0447|\u043e\u0432\u043d\u0430|\u0435\u0432\u043d\u0430|\u0438\u0447\u043d\u0430|ovich|evich|yich|ovna|evna|ichna)")


# Words that join a given name with another surname of the same person, and so allow a longer gap.
# The Russian ones: by marriage, born, maiden, former, name, surname.
RENAMED = re.compile(r"\u0437\u0430\u043c\u0443\u0436.*|\u043c\u0443\u0436\u0443|\u0443\u0440\u043e\u0436\u0434.*|\u0440\u043e\u0436\u0434\u0435\u043d.*|\u0434\u0435\u0432\u0438\u0447.*|\u0431\u044b\u0432\u0448.*|nee|born|married|maiden|formerly|known|called|name|alias|aka|\u0438\u043c\u044f|\u0438\u043c\u0435\u043d\u0438|\u0444\u0430\u043c\u0438\u043b\u0438\u044f|\u0444\u0430\u043c\u0438\u043b\u0438\u0438|\u0436\u0435")


def fold(text):
    """Lower case without accents, apostrophes and invisible characters, so that yo equals ye and a soft hyphen disappears."""
    text = "".join(c for c in unicodedata.normalize("NFKD", re.sub("['’\u02bc`]", "", html.unescape(text))) if unicodedata.category(c) not in ("Mn", "Cf")).casefold()
    return re.sub(r"(?<=\w)[-‐‑]\s+(?=\w)", "", text)  # a word broken at the end of a line


@lru_cache(maxsize=None)
def forms(word):
    """Pattern for the grammatical forms of a folded name, English or Russian: Anna, Anne, Annoy; Lesnaya, Lesnoy; Pavel, Pavlu."""
    base = word.rstrip(VOWELS)
    if len(base) < 2:
        return re.compile(re.escape(word[0]) + f"[{VOWELS}]+")
    if len(base) > 2 and base[-2] in "\u0435\u043e\u044f":
        base = re.escape(base[:-2]) + f"(?:{base[-2:]}|[\u044c\u0438]?{base[-1]})"
    return re.compile(base + f"[{VOWELS}]*(?:\u043c|\u043c\u0438|\u0445|\u0433\u043e|\u043c\u0443|e?s)?")


def name_pairs(name):
    """Pairs of words that together give a person away; a single word when the register has no more."""
    words = re.findall(r"[^\W\d_]+", re.sub(r"[\u00ad\u200b-\u200f'’\u02bc`]", "", unicodedata.normalize("NFC", name)))
    words = [fold(w) for w in [w for w in words if not w.islower()] or words]
    fathers = [i for i, w in enumerate(words) if i and PATRONYMIC.fullmatch(w)]
    if len(words) < 2:
        return {(w, "") for w in words}
    if len(words) > 2 and fathers:  # the given name stands before the patronymic
        given = words[fathers[0] - 1]
        return {(given, w) for i, w in enumerate(words) if i != fathers[0] - 1}
    return {(a, b) for i, a in enumerate(words) for b in words[i + 1:]}


def mentions_anywhere(text, pairs):
    """True if both names of a pair stand anywhere in a short document, such as a form with one name in each line."""
    words = set(re.findall(r"[^\W\d_]+", fold(text)))
    return any(all(any(forms(name).fullmatch(word) for word in words) for name in pair if name) for pair in pairs)


def spelled_out(drawing, pairs):
    """True if the letters of both names of a pair stand in a drawing in order, whatever tags, spaces or lines divide them.
    Neighbouring words may form a short name by chance: then a harmless drawing is left out, and the program says so."""
    text = re.sub(r"<!--.*?-->|<!\[CDATA\[|\]\]>", "", drawing, flags=re.S)
    letters = "".join(re.findall(r"[^\W\d_]+", fold(re.sub(r"<[^>]*>", "", text))))
    return any(all(forms(name).search(letters) for name in pair if name) for pair in pairs)


def mentions(text, pairs):
    """The first pair found in the text, in any order and grammatical form."""
    aside = re.sub(r"\([^()]*\)", " ", text)  # "Lesnaya (Dubova) Anna"
    if aside != text:
        found = mentions(aside, pairs)
        if found:
            return found
    index = {}
    for pair in pairs:
        index.setdefault(pair[0][0], []).append(pair)
        if pair[1]:
            index.setdefault(pair[1][0], []).append((pair[1], pair[0], pair))
    for part in re.split(r"[|;!?]", fold(text)):
        words, stops, commas = [], set(), set()
        for token in re.findall(r"[^\W\d_]+|[.,]", part):
            words.append(token) if token.isalpha() else (stops if token == "." else commas).add(len(words))
        for i, word in enumerate(words):
            candidates = index.get(word[0], ())
            if not any(forms(pair[0]).fullmatch(word) for pair in candidates):
                continue
            # "Anna Petrovna Lesnaya", "Anna, born Lesnaya", "Anna and Pyotr Lesnoy", "Lily Mary Jane Living"
            plain = not commas & {i + 1, i + 2, i + 3} or words[i + 1:i + 2] in (["and"], ["\u0438"])
            reach = next((5 for w in words[i + 1:i + 5] if RENAMED.fullmatch(w)), 3 if plain else 2)
            for pair in candidates:
                if not forms(pair[0]).fullmatch(word):
                    continue
                if not pair[1]:
                    return pair
                if len(pair) == 3 and reach < 5:  # surname first: only side by side
                    near = words[i + 1:i + 2] if i + 1 not in stops else []
                else:
                    near = words[i + 1:i + 1 + reach]
                if any(forms(pair[1]).fullmatch(other) for other in near):
                    return pair[-1] if len(pair) == 3 else pair
    return None


class Printed(HTMLParser):
    """Everything the finished page contains apart from the program's own style and script: (place, text)."""

    INLINE = {"a", "em", "strong", "span"}

    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.parts, self.place, self.skip, self.data = [["title", ""]], "title", False, False
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.data = tag == "script" and attrs.get("type") == "application/json"
        self.skip = tag == "style" or tag == "script" and not self.data
        if attrs.get("id") and tag in ("section", "h3"):
            self.place = attrs["id"]
        elif tag == "option" and SAFE_ID.fullmatch(attrs.get("value") or "") and not attrs["value"].isdigit():
            self.place = "p-" + attrs["value"]
        if tag not in self.INLINE:
            self.parts.append([self.place, ""])
        own = [value for key, value in attrs.items() if key in ("id", "href", "value") and value]
        self.parts[-1:-1] = [[self.place, urllib.parse.unquote(value).replace("_", " ")] for value in own]

    def handle_endtag(self, tag):
        self.skip = False
        if tag not in self.INLINE:
            self.parts.append([self.place, ""])

    def handle_data(self, text):
        if self.data:
            data = json.loads(text)
            self.parts += [["reader data", value] for value in [*data["names"], *data["names"].values()]]
        elif not self.skip:
            self.parts[-1][1] += text


def split_ids(text):
    return [part.strip() for part in re.split(r"[;,]", text) if part.strip()]


def read_rows(path, key, required=False):
    if not path.exists():
        if required:
            raise ValueError(f"{path.name} not found")
        return []
    with open(path, encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if any(isinstance(v, str) and v.strip() for v in row.values())]
    seen = set()
    for row in rows:
        number = clean(row, key)
        if not SAFE_ID.fullmatch(number):
            raise ValueError(f"{path.name}: {key} {number!r} may hold only letters, digits, dot, dash and underscore")
        if number in seen:
            raise ValueError(f"{path.name}: {number} is repeated")
        seen.add(number)
    return rows


PICTURES = {".svg": ("svg+xml", b"<svg"), ".png": ("png", b"\x89PNG"), ".jpg": ("jpeg", b"\xff\xd8\xff"), ".jpeg": ("jpeg", b"\xff\xd8\xff")}
NAMES = ("preferred_label", "names_as_written", "normalized_name_variants")


class Case:
    """What may be shown. Anything that names a person who is not shown is left out as a whole."""

    def __init__(self, folder, include_living=False, namesakes=()):
        folder = Path(folder)
        self.notes, self.left_out, self.living = [], 0, include_living
        rows = read_rows(folder / "person-register.csv", "person_id", required=True)
        shown = [r for r in rows if include_living or clean(r, "living_status").casefold() == "deceased"]
        self.people = {clean(r, "person_id"): r for r in shown}
        hidden = [r for r in rows if clean(r, "person_id") not in self.people]
        self.hidden_ids = {clean(r, "person_id") for r in hidden}
        self.hidden_pairs = set().union(*map(self.names, hidden))
        for pid in namesakes:
            if pid not in self.people:
                raise ValueError(f"--namesake {pid}: no such person is shown")
            own = " | ".join(clean(self.people[pid], column) for column in NAMES)
            allowed = {pair for pair in self.hidden_pairs if mentions(own, {pair})}
            self.hidden_pairs -= allowed
            self.notes.append(f"{pid}: their name is allowed, although {len(allowed)} name forms of hidden people match it")
        if hidden:
            self.notes.append(f"{len(hidden)} people left out: living_status is not deceased")
        if not self.people:
            raise ValueError("nobody to show: only people with living_status deceased are included")
        self.artifacts = self.filtered(folder / "artifact-register.csv", "artifact_id", "person_ids",
                                       ("source_title", "summary", "names_as_written", "place_as_written", "repository_or_archive",
                                        "archival_reference", "record_date", "source_type", "public_link"))
        self.claims = self.filtered(folder / "claims-register.csv", "claim_id", "subject_person_ids", ("claim_text",))
        self.links = self.load_links(folder / "relationship-register.csv")
        self.stories = self.load_stories(folder / "stories")
        self.pictures = self.load_pictures(folder / "documents")

    def name(self, pid):
        return clean(self.people[pid], "preferred_label") or pid

    @staticmethod
    def names(row):
        """Name pairs of one person from every name column."""
        return set().union(*(name_pairs(name) for column in NAMES for name in re.split(r"[;|\n]", clean(row, column))))

    def mentions_hidden(self, text):
        folded = fold(text)
        numbers = (i for i in self.hidden_ids if not i.isdigit())
        return (any(re.search(rf"(?<![\w-]){re.escape(fold(i))}(?![\w-])", folded) for i in numbers)
                or mentions(text, self.hidden_pairs) is not None)

    def check(self, page):
        """Refuse a finished page that still names a hidden person anywhere."""
        found = {}
        for place, text in Printed(page).parts:
            if text.strip() and self.mentions_hidden(text):
                found.setdefault(place, " ".join(text.split())[:80])
        if found:
            some = "".join(f"\n  #{place}: {text}" for place, text in list(found.items())[:10])
            raise ValueError(f"nothing was written: {len(found)} places name someone who is not shown{some}\n"
                             "Correct the registers. If p-ID is a deceased person with the same name, add --namesake ID")

    def filtered(self, path, key, people, texts):
        kept = {}
        for row in read_rows(path, key):
            ids = split_ids(clean(row, people))
            if not ids or not set(ids) <= set(self.people):
                reason = f"{people} is empty" if not ids else "it concerns someone who is not shown"
            elif self.mentions_hidden(urllib.parse.unquote(" | ".join(clean(row, column) for column in (key, "status", *texts)))):
                reason = "it names someone who is not shown"
            else:
                kept[clean(row, key)] = row
                continue
            self.left_out += 1
            self.notes.append(f"{clean(row, key)}: left out, {reason}")
        return kept

    def load_links(self, path):
        links, refuted = {}, set()
        for row in read_rows(path, "relationship_id"):
            number, kind = clean(row, "relationship_id"), clean(row, "relationship_type").casefold()
            a, b = clean(row, "person_a_id"), clean(row, "person_b_id")
            kind = "spouse-of" if kind == "spouse" else kind
            if kind not in ("parent-of", "spouse-of"):
                self.notes.append(f"{number}: skipped, " + (f"write {kind} as parent-of" if kind in LOOKALIKES else f"unknown type {kind!r}"))
                continue
            if a not in self.people or b not in self.people:
                self.notes.append(f"{number}: left out, it concerns someone who is not shown")
                continue
            if a == b:
                raise ValueError(f"{number}: a person cannot be related to themselves")
            key = (kind, *(sorted((a, b)) if kind == "spouse-of" else (a, b)))
            status = clean(row, "status").casefold() or "unassessed"
            if status == "contradicted":
                refuted.add(key)
                self.notes.append(f"{number}: left out as contradicted")
                continue
            if status not in UNPROVEN:
                self.notes.append(f"{number}: unknown status {status!r}, shown as not proven")
            role = clean(row, "biological_legal_household").casefold()
            link = links.setdefault(key, {"open": False, "role": role if role in NON_BIOLOGICAL else ""})
            link["open"] = link["open"] or status not in SUPPORTED
        for key in refuted & set(links):
            links[key]["open"] = True
        return links

    def load_stories(self, folder):
        stories = {}
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            if path.is_symlink():
                self.notes.append(f"stories/{path.name}: left out, it is a link to another place")
                continue
            if path.stem not in self.people:
                self.notes.append(f"stories/{path.name}: left out, no such person is shown")
                continue
            text = re.sub(r"<!--.*?(-->|\Z)", "", path.read_text(encoding="utf-8-sig"), flags=re.S).strip()
            if any(self.mentions_hidden(part) for _, part in Printed(markdown(text, self.people)).parts):
                self.left_out += 1
                self.notes.append(f"stories/{path.name}: left out, it names someone who is not shown")
            elif text:
                stories[path.stem] = text
        return stories

    def load_pictures(self, folder):
        """Pictures of the documents that are shown, as data for the page: {artifact_id: data address}."""
        pictures = {}
        for path in sorted(folder.iterdir()) if folder.is_dir() else []:
            kind, start = PICTURES.get(path.suffix.lower(), (None, None))
            if not kind:
                continue
            if path.stem not in self.artifacts or path.stem in pictures or path.is_symlink():
                self.notes.append(f"documents/{path.name}: left out, "
                                  + ("one picture for a document is enough" if path.stem in pictures else "no such document is shown"))
                continue
            data = path.read_bytes()
            text = ""
            if kind == "svg+xml":
                try:
                    text = data.decode("utf-8")
                except UnicodeDecodeError:
                    pass
                if not text or "<!ENTITY" in text.upper() or re.search(r"encoding=.(?!utf-8)", text[:200], re.I):
                    self.notes.append(f"documents/{path.name}: left out, only plain UTF-8 drawings can be searched for names")
                    continue
            if start not in data[:1000 if text else len(start)]:
                self.notes.append(f"documents/{path.name}: left out, the file is not what its name says")
            elif text and (self.mentions_hidden(re.sub(r"<[^>]*>", " ", text)) or self.mentions_hidden(re.sub(r'[<>="]', "|", text))
                           or any(mentions_anywhere(re.sub(r"<[^>]*>", gap, text), self.hidden_pairs) for gap in ("", " "))
                           or spelled_out(text, self.hidden_pairs)):
                self.left_out += 1
                self.notes.append(f"documents/{path.name}: left out, it names someone who is not shown")
            else:
                pictures[path.stem] = f"data:image/{kind};base64,{base64.b64encode(data).decode('ascii')}"
        return pictures

    def relatives(self, pid):
        found = {"parents": [], "children": [], "partners": []}
        for (kind, a, b), link in self.links.items():
            if pid in (a, b):
                group = "partners" if kind == "spouse-of" else "parents" if pid == b else "children"
                found[group].append((b if pid == a else a, link))
        return found

    def edges(self):
        """Steps for the reader's path: up to a parent, down to a child, sideways to a spouse."""
        edges = {pid: [] for pid in self.people}
        for (kind, a, b), link in self.links.items():
            edges[b].append([a, "s" if kind == "spouse-of" else "u", int(link["open"])])
            edges[a].append([b, "s" if kind == "spouse-of" else "d", int(link["open"])])
        return edges


def inline(text, people, papers=()):
    """Emphasis and links to people and documents of the book. Every other link becomes plain text."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    out, end = [], 0
    for match in re.finditer(r"\[([^\]]+)\]\(([^)]*)\)", text):
        target = match.group(2).strip().lstrip("#")
        out.append(esc(text[end:match.start()]))
        kind = "p" if target in people else "d" if target in papers else ""
        out.append(f'<a href="#{kind}-{esc(target)}">{esc(match.group(1))}</a>' if kind else esc(match.group(1)))
        end = match.end()
    text = "".join(out) + esc(text[end:])
    text = re.sub(r"\*\*(\S(?:.*?\S)?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"(?<![\w*])\*(\S(?:.*?\S)?)\*(?![\w*])", r"<em>\1</em>", text)


def markdown(text, people, papers=()):
    """The small part of Markdown that a story needs: headings, paragraphs, lists, quotations."""
    out, items, lines = [], [], []

    def flush():
        if lines:
            out.append(f"<p>{inline(' '.join(lines), people, papers)}</p>")
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(item, people, papers)}</li>" for item in items) + "</ul>")
        lines.clear()
        items.clear()

    for line in (raw.strip() for raw in text.splitlines()):
        heading, item = re.match(r"#{1,6}\s+(.*)", line), re.match(r"[-*]\s+(.*)", line)
        if heading or not line:
            flush()
            if heading:
                out.append(f"<h3>{inline(heading.group(1), people, papers)}</h3>")
        elif item:
            if lines:
                flush()
            items.append(item.group(1))
        elif items:
            items[-1] += " " + line
        else:
            lines.append(line.lstrip("> "))
    flush()
    return "\n".join(out)


def is_memory(artifact):
    kind = clean(artifact, "source_type").casefold()
    return any(re.search(rf"\b{word}", kind) for word in MEMORY)


def year_of(text):
    match = re.search(r"(?<!\d)(\d{4})(?!\d)", text)
    return int(match.group(1)) if match else None


class Book:
    def __init__(self, case, title=None):
        self.case, self.w = case, WORDS
        self.title = title or self.w["title"]

    def person(self, pid, link=None):
        extra = []
        if link and link["open"]:
            extra.append(f'<span class="word">{self.w["possibly"]}</span> ')
        role = f' <span class="soft">({self.w["role"][link["role"]]})</span>' if link and link["role"] else ""
        return "".join(extra) + f'<a href="#p-{esc(pid)}">{esc(self.case.name(pid))}</a>' + role

    def document(self, aid):
        return f'<a href="#d-{esc(aid)}">{esc(clean(self.case.artifacts[aid], "source_title") or aid)}</a>'

    def years(self, pid):
        row = self.case.people[pid]
        born, died = clean(row, "birth_estimate"), clean(row, "death_estimate")
        return esc(f"{born or '?'} – {died or '?'}") if born or died else ""

    def row(self, label, value):
        return f"<dt>{label}</dt><dd>{value}</dd>" if value else ""

    def claim(self, row):
        w, status = self.w, clean(row, "status").casefold() or "unassessed"
        parts = [f'<span class="word">{esc(w["status"].get(status, status))}</span>']
        for column, label in (("artifact_ids", w["sources"]), ("contradicting_artifact_ids", w["differs"])):
            ids = split_ids(clean(row, column))
            shown = [self.document(i) for i in ids if i in self.case.artifacts]
            if shown:
                parts.append(f"{label}: " + "; ".join(shown))
            if len(shown) < len(ids):
                parts.append(w["hidden_source"])
            if not ids and column == "artifact_ids":
                parts.append(w["no_source"])
        return f'<li>{esc(clean(row, "claim_text"))}<br><span class="soft">{". ".join(parts)}.</span></li>'

    def memory(self, aid):
        row = self.case.artifacts[aid]
        date = clean(row, "record_date")
        return (f'<div class="memory"><p>{esc(clean(row, "summary"))}</p><p class="soft">{self.document(aid)}'
                f'{", " + esc(date) if date else ""}</p></div>')

    def person_page(self, pid):
        case, w = self.case, self.w
        out = [f'<section id="p-{esc(pid)}"{" class=new" if pid in case.stories else ""}><h2>{esc(case.name(pid))}</h2><p class="soft">{self.years(pid)}</p>',
               f'<div class="path" data-path="{esc(pid)}" aria-live="polite"></div>']
        if pid in case.stories:
            out.append(markdown(case.stories[pid], case.people, case.artifacts))
        for aid, row in case.artifacts.items():
            if aid in case.pictures and re.search(r"photo", clean(row, "source_type"), re.I) and pid in split_ids(clean(row, "person_ids")):
                title = esc(clean(row, "source_title") or aid)
                out.append(f'<img src="{case.pictures[aid]}" alt="{title}"><p class="soft">{self.document(aid)}</p>')
        family = "".join(self.row(w[group], "<br>".join(self.person(p, link) for p, link in people))
                         for group, people in case.relatives(pid).items())
        if family:
            out.append(f"<dl>{family}</dl>")
        claims = [r for r in case.claims.values() if pid in split_ids(clean(r, "subject_person_ids"))]
        for heading, chosen in ((w["known"], [r for r in claims if clean(r, "status").casefold() in SUPPORTED]),
                                (w["open"], [r for r in claims if clean(r, "status").casefold() not in SUPPORTED])):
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
        order = sorted(self.case.people, key=lambda p: -(year_of(clean(self.case.people[p], "birth_estimate")) or 0))
        items = "".join(f'<li>{self.person(p)} <span class="soft">{self.years(p)}</span><br>'
                        f'<span class="soft" data-near="{esc(p)}"></span></li>' for p in order)
        about = "".join(f"<p>{line}</p>" for line in self.w["about_text"])
        gone = f'<p>{self.w["left_out"]}</p>' if self.case.left_out or self.case.hidden_ids else ""
        return (f'<section id="contents"><h2>{self.w["contents"]}</h2><ul class="list">{items}</ul>'
                f'<h3>{self.w["about"]}</h3><div class="soft">{about}{gone}</div></section>')

    def events(self):
        """(year or None, date as written, text) from the lives of people and the dates of documents."""
        found = []
        for pid, row in self.case.people.items():
            for column, word in (("birth_estimate", "born"), ("death_estimate", "died")):
                if clean(row, column):
                    found.append((clean(row, column), f'{self.w[word]}: {self.person(pid)}'))
        found += [(clean(r, "record_date"), self.document(aid)) for aid, r in self.case.artifacts.items()]
        rows = [(year_of(date), date, text) for date, text in found]
        return sorted(rows, key=lambda r: (r[0] is None, r[0] or 0, r[1] if re.match(r"\d{4}", r[1]) else ""))

    def timeline(self):
        rows = "".join(f'<dt>{esc(date) or self.w["undated"]}</dt><dd>{text}</dd>' for _, date, text in self.events())
        return f'<section id="timeline" class="new"><h2>{self.w["timeline"]}</h2><dl>{rows}</dl></section>'

    def sources(self, anchor, heading, ids, note=""):
        case, w, out = self.case, self.w, []
        for aid in ids:
            row = case.artifacts[aid]
            kept = ", ".join(filter(None, (clean(row, "repository_or_archive"), clean(row, "archival_reference"))))
            facts = " · ".join(filter(None, (clean(row, "source_type"), clean(row, "record_date"), clean(row, "place_as_written"))))
            title, picture = esc(clean(row, "source_title") or aid), case.pictures.get(aid)
            out.append(f'<h3 id="d-{esc(aid)}">{title}</h3><p class="soft">{esc(facts)}</p>'
                       + (f'<img src="{picture}" alt="{title}">' if picture else "") +
                       f'<p>{esc(clean(row, "summary"))}</p><dl>'
                       + self.row(w["named"], esc(clean(row, "names_as_written"))) + self.row(w["kept"], esc(kept)) + self.row(w["link"], self.web(row))
                       + self.row(w["people"], "<br>".join(map(self.person, split_ids(clean(row, "person_ids"))))) + "</dl>")
        return f'<section id="{anchor}" class="new"><h2>{heading}</h2>{note}{"".join(out)}</section>' if out else ""

    @staticmethod
    def web(row):
        address = clean(row, "public_link")
        return f'<a href="{esc(address)}" rel="noreferrer">{esc(urllib.parse.unquote(address))}</a>' if address else ""

    def reader(self):
        w = self.w
        people = "".join(f'<option value="{esc(p)}">{esc(self.case.name(p))}</option>' for p in self.case.people)
        steps = "".join(f'<option value="{n}">{text}</option>' for n, text in enumerate([w["self"], *w["gen"]]))
        return (f'<div class="reader" hidden><label>{w["reader"]}<select id="who"><option value="">{w["choose"]}</option>{people}</select></label>'
                f'<label>{w["i_am"]}<select id="gen">{steps}</select></label></div>')

    def html(self):
        """The finished page, checked as a whole."""
        page = self.render()
        self.case.check(page)
        return page

    def render(self):
        case, w = self.case, self.w
        memories = [a for a, r in case.artifacts.items() if is_memory(r)]
        papers = [a for a in case.artifacts if a not in memories]
        body = [self.contents(), *map(self.person_page, case.people), self.timeline(),
                self.sources("documents", w["documents"], papers),
                self.sources("memories", w["memories"], memories, f'<p class="soft">{w["memory_note"]}</p>')]
        tabs = [("contents", True), ("timeline", True), ("documents", papers), ("memories", memories)]
        nav = "".join(f'<a href="#{key}">{w[key]}</a>' for key, there in tabs if there)
        data = json.dumps({"names": {p: case.name(p) for p in case.people}, "edges": case.edges(), "words": w["js"]},
                          ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
        warning = f'<p class="warn">{w["private"]}</p>' if case.living else ""
        return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="robots" content="noindex">{MARK}<title>{esc(self.title)}</title><style>{CSS}</style></head><body>
<header><h1>{esc(self.title)}</h1>{warning}{self.reader()}</header><nav>{nav}</nav>
<main>{"".join(body)}</main>
<script type="application/json" id="data">{data}</script><script>{SCRIPT}{PAGE}</script></body></html>
"""


def write(path, text):
    """Replace only an earlier book, never another file."""
    path = Path(path)
    if path.exists() and MARK not in path.read_text(encoding="utf-8", errors="replace"):
        raise ValueError(f"{path} exists and is not a broots book; nothing was changed")
    path.write_text(text, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots book", description=__doc__)
    parser.add_argument("--family", default="family.md", help="the record of a small case (default: family.md in this folder)")
    parser.add_argument("--case-dir", help="instead of family.md: folder with person-register.csv and, if any, the other registers and stories/")
    parser.add_argument("--out", default="book.html", help="HTML file to write (default: book.html)")
    parser.add_argument("--title")
    parser.add_argument("--include-living", action="store_true", help="private copy with everybody, marked as such")
    parser.add_argument("--namesake", action="append", default=[], metavar="ID",
                        help="a deceased person who shares a name with someone hidden; their name is then allowed everywhere")
    args = parser.parse_args(argv)
    try:
        if args.case_dir:
            case = Case(args.case_dir, args.include_living, args.namesake)
        else:
            record = Record(args.family)
            with tempfile.TemporaryDirectory() as folder:
                record.write_case(folder, born=WORDS["born"], died=WORDS["died"])
                case = Case(folder, args.include_living, args.namesake)
            case.notes += into_git(args.out, args.family) + record.notes + [f'{name}:{number} still repeats the corrected value "{wrong}"'
                                          for name, number, _, wrong in record.repeated()]
        write(args.out, Book(case, args.title).html())
    except (OSError, ValueError, csv.Error) as error:
        print(f"broots book: {error}", file=sys.stderr)
        return 2
    for note in case.notes:
        print(f"note: {note}", file=sys.stderr)
    print(f"{args.out}: {len(case.people)} people, {len(case.artifacts)} sources, {len(case.pictures)} pictures, {len(case.stories)} stories. "
          "Read it before you share it: first names alone, pet names, descriptions and pictures of living people are not recognised.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
