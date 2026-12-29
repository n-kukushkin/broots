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

from . import charts
from .chapters import Chapter, Chapters, is_person_file, number
from .charts import cut, esc, year_of
from .family import Record, into_git
from .impact import LOOKALIKES, NON_BIOLOGICAL, OPEN, SUPPORTED, clean

MARK = '<meta name="generator" content="broots book">'
SAFE_ID = re.compile(r"[\w.-]+")
MEMORY = ("memory", "oral", "interview", "recollection", "memoir")
UNPROVEN = SUPPORTED | OPEN  # every status this program knows, apart from "contradicted"

WORDS = {
    "title": "Family book", "contents": "Start", "timeline": "Timeline", "documents": "Documents",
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
    "lived": "Lived", "tree": "Family tree", "fan": "Ancestors", "map": "Map", "figures": "The family in figures", "clash": "The sources disagree",
    "for": "For", "against": "Against", "why": "Why", "used": "Used for", "centre": "Ancestors of", "lives": "Lives", "whose": "Whose", "everybody": "everybody",
    "until": "Moves until", "play": "Play", "moves": "Who went where", "events": "Year by year", "close": "Close", "all_papers": "Show among all documents",
    "dashed": "Dashed: this link is not proven, only possible.",
    "dotted": "Dotted: adoptive, foster, step or another tie that is not by birth.",
    "fan_note": "The chosen person stands in the middle. Each ring outwards is one generation older. Dashed fields rest on a link that is not proven; empty fields are ancestors nobody has found yet.",
    "map_note": "Each line is one person's move. The dates are those of the record; between them the person may have lived elsewhere. The coast is drawn roughly.",
    "lives_note": "Dots are documents and memories: open them. A pale bar has no known end; a dashed edge is an approximate or unproven year.",
    "n_people": "people", "n_generations": "generations", "n_places": "places", "n_sources": "sources", "n_memories": "memories",
    "km": "{} km", "about_n": "about {}", "f_oldest": "years: the longest life with two exact, documented years, {}", "f_far": "in a straight line, the longest way of one life: {}",
    "f_total": "all proven moves of the family together, in straight lines", "f_children": "children of {}, as far as this book knows", "f_name": "the name {} returns: {}",
    "f_links": "links between parent and child rest on a document or on the words of somebody who knew. The others are drawn dashed",
    "reader_note": "Choose, and every page shows how you are related. Your own line lights up in the tree.",
    "background": "The world around", "background_note": "Pages about a time, a place or a trade. They explain; they prove nothing about a person of this book.",
    "reveal": "What do you think?", "whole": "The whole story", "in_chapter": "People in this chapter", "onward": "Read on", "behind": "Papers behind it",
    "places": "Places", "families": "Families", "read_in": "In these chapters", "stories": "Lives, one by one",
    "box": {"history": "The world around them", "research": "How we know", "question": "What we are still looking for"},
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
:root{--ink:#23262c;--soft:#5d6470;--line:#d9d3c7;--paper:#fbf8f2;--card:#fffdf9;--accent:#1f5c6b;--memory:#f4ead4;--deep:#1d3a44;--warm:#b4552f;--glow:#e8b04a}
*{box-sizing:border-box}
html{scroll-padding-top:4rem}
body{margin:0;background:var(--paper);color:var(--ink);font:18px/1.62 "Iowan Old Style",Palatino,"Palatino Linotype",Georgia,"PT Serif",serif}
main,.in{max-width:44rem;margin:auto;padding:0 1.1rem}
h1,h2,h3{line-height:1.2;text-wrap:balance;font-weight:400}
h2{font-size:1.9rem;margin:2.4rem 0 .3rem}h3{font-size:1.12rem;font-weight:700;margin:1.7rem 0 .3rem}
h1,h2,h3,p,li,dt,dd,option{unicode-bidi:plaintext}
a{color:var(--accent);text-underline-offset:.18em}p,ul{margin:.5rem 0}li{margin:.4rem 0}
header{background:var(--deep);color:#f6efe2;padding:3.2rem 0 1.6rem}header a{color:inherit;text-decoration:none}
header h1{font-size:clamp(2.4rem,7vw,4.1rem);margin:0;letter-spacing:-.01em}.under{font-size:1.15rem;color:#d9cfbb;margin:.5rem 0 1.3rem}
.faces{display:flex;flex-wrap:wrap;gap:.5rem;margin:1.2rem 0}.faces a,.portrait{display:block;width:62px;height:62px;border-radius:50%;background:#35545f center 18%/cover;border:2px solid #e9dfca}
.faces a:hover{border-color:var(--glow)}.portrait{float:right;width:150px;height:180px;border-radius:12px;border-color:var(--line);margin:2.4rem 0 .6rem 1.2rem}
.portrait:not([style]),.faces a:not([style]){display:none}
.strip{display:flex;flex-wrap:wrap;gap:.3rem 1.6rem;border-top:1px solid #48636c;padding-top:.8rem;color:#d9cfbb;font-size:.95rem}.strip b{font-size:1.5rem;font-weight:400;color:#fff;margin-right:.15rem}.strip a:hover{text-decoration:underline}
.inside header{padding:.9rem 0}.inside header h1{font-size:1.25rem}.inside header .under,.inside .faces,.inside .strip,.inside .reader{display:none}
nav{position:sticky;top:0;z-index:2;background:var(--paper);border-bottom:1px solid var(--line)}nav .in{display:flex;max-width:54rem;gap:0 1.3rem;overflow-x:auto;scrollbar-width:none}
nav a{padding:.75rem 0 .6rem;font-size:.95rem;text-decoration:none;white-space:nowrap;border-bottom:3px solid transparent}nav a:hover,nav a.on{border-color:var(--warm);color:var(--ink)}
.soft{color:var(--soft);font-size:.9rem}.word{font-style:italic}
.opening{margin:2rem 0;font-size:1.12rem}.opening>h3:first-child{font-size:1.9rem;font-weight:400;margin-top:0}.opening h3+p::first-letter{float:left;font-size:3.5em;line-height:.85;padding:.06em .08em 0 0;color:var(--warm)}
.kind{color:var(--warm);font-size:.86rem;letter-spacing:.04em;margin:0}.chapter>.kind{margin-top:2.6rem}.chapter>h2{font-size:clamp(2.1rem,6vw,3.3rem);margin:.2rem 0 .5rem;letter-spacing:-.01em}.chapter>.lead{font-size:1.25rem;line-height:1.45;color:var(--soft);font-style:italic;margin:.2rem 0 1.2rem}
.prose{hanging-punctuation:first}.chapter .prose{font-size:1.08rem}.chapter .prose>p:first-child::first-letter{float:left;font-size:3.5em;line-height:.85;padding:.06em .08em 0 0;color:var(--warm)}.prose>p{margin:.85rem 0}.prose ol{padding-left:1.3rem}
.children .prose{font-size:1.28rem;line-height:1.7}.switch{display:flex;gap:.5rem;flex-wrap:wrap}.switch a,.also{border:1px solid var(--accent);border-radius:99px;padding:.25rem .9rem;text-decoration:none;font-size:.95rem}.switch a.on{background:var(--accent);color:#fff}.also{font-size:.86rem;padding:.15rem .7rem}
blockquote{margin:1.3rem 0;padding:.1rem 0 .1rem 1.3rem;border-left:3px solid var(--warm);font-size:1.12em;font-style:italic}
figure{margin:1.6rem 0}figure img{margin:0;min-height:2rem}figcaption{color:var(--soft);font-size:.9rem;margin-top:.35rem}figure.lead{float:right;width:min(17rem,45%);margin:.4rem 0 1rem 1.6rem}.sides figure{margin:.3rem 0}.sides figcaption{display:none}
.box{margin:1.6rem 0;padding:.9rem 1.2rem;border-radius:10px;background:#e9f0ef;font-size:.97rem}.box h4{margin:.1rem 0 .3rem;font-size:1.02rem}.box.research{background:#f1ece1}.box.question{background:none;border:1.5px dashed var(--warm)}.box.question h4{color:var(--warm)}
.reveal{margin:1.6rem 0;border:1px solid var(--accent);border-radius:10px;padding:.2rem 1.2rem}.reveal summary{cursor:pointer;color:var(--accent);font-weight:700;padding:.65rem 0}.drawing{margin-top:1.6rem;margin-bottom:1.6rem}
.chapter>footer{clear:both;border-top:1px solid var(--line);margin-top:2.6rem;padding-bottom:2rem}.heads{display:flex;flex-wrap:wrap;gap:.5rem .8rem}.heads a{display:flex;align-items:center;gap:.5rem;text-decoration:none}.heads i{width:42px;height:42px;border-radius:50%;background:center 18%/cover;border:1px solid var(--line)}
.onward{list-style:none;padding:0}.onward a{font-size:1.15rem}
.part{font-size:1.5rem;border-top:1px solid var(--line);padding-top:1.3rem}.cards{list-style:none;padding:0;max-width:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(16rem,1fr));gap:1.4rem}.cards li{margin:0;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}.cards li>div{padding:.8rem 1.1rem 1rem}.cards h3{margin:.15rem 0 .3rem;font-size:1.35rem;font-weight:400}.cards h3 a{color:var(--ink);text-decoration:none}.cards h3 a:hover{text-decoration:underline}.cards p{margin:.2rem 0 .5rem}
.cards li:first-child:last-child,.cards .big+li:last-child{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.7fr)}.cards li:first-child:last-child .cover,.cards .big+li:last-child .cover{height:100%;min-height:11rem}.cover{display:block;height:11rem;background:#dfe5e2 center 22%/cover}.cover:not([style]){height:.5rem;background:var(--accent)}.cards .big{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr)}.cards .big .cover{height:100%;min-height:17rem}.cards .big h3{font-size:clamp(1.7rem,4vw,2.6rem)}.cards .big>div{padding:1.6rem 1.8rem;align-self:center;font-size:1.1rem}
.memory{background:var(--memory);padding:.8rem 1.1rem;margin:1rem 0;border-radius:8px}.warn{border:2px solid #9b3322;background:#fff;color:#7c2415;padding:.6rem 1rem}
.reader{margin:1.4rem 0 .4rem;padding:1rem 1.1rem;background:#27495480;border:1px solid #48636c;border-radius:10px;display:flex;flex-wrap:wrap;gap:.2rem .9rem}.reader label{font-size:.88rem;flex:1 1 13rem;min-width:0;display:flex;flex-direction:column;justify-content:space-between}
.reader p{flex-basis:100%;font-size:.88rem;color:#d9cfbb;margin:.4rem 0 0}
select,button{font:inherit;color:var(--ink);background:#fff;border:1px solid var(--soft);border-radius:7px;min-height:44px;max-width:100%;padding:.3rem .6rem}select{width:100%}button{cursor:pointer}
.path{border-left:3px solid var(--glow);padding-left:.9rem;margin:1rem 0}.path:empty{display:none}
.list,.facts,.moves{list-style:none;padding:0}.list li,.moves li{border-bottom:1px solid var(--line);padding:.5rem 0;margin:0}
.facts li{display:grid;grid-template-columns:9.5rem 1fr;gap:1rem;align-items:baseline;border-bottom:1px solid var(--line);padding:.55rem 0;margin:0}.facts b{font-size:1.55rem;font-weight:400;color:var(--warm);white-space:nowrap}
dl{display:grid;grid-template-columns:6.5rem 1fr;gap:.4rem 1rem}dt{color:var(--soft)}dd{margin:0;min-width:0;overflow-wrap:anywhere}.years{grid-template-columns:minmax(6.5rem,13rem) 1fr}
img{display:block;max-width:100%;height:auto;margin:.8rem 0;border:1px solid var(--line);border-radius:4px}
article{border-bottom:1px solid var(--line);padding-bottom:1rem}.used{font-size:.92rem}.used ul{padding-left:1.1rem;margin:.1rem 0}
.clash{border:1px solid var(--warm);border-radius:10px;padding:.7rem 1rem;margin:.7rem 0;background:var(--card)}.clash p{margin:.25rem 0}.clash .head{color:var(--warm);font-weight:700}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:.3rem 1.4rem}.two div+div{border-left:1px dashed var(--warm);padding-left:1rem}
.wide{width:min(74rem,100vw - 2.2rem);margin-left:50%;transform:translateX(-50%)}
.wide>h2,.wide>h3,.wide>p,.wide>ul,.wide>dl,.wide>.tools,.wide>.pick{max-width:41.8rem;margin-left:auto;margin-right:auto}
.scroll{overflow-x:auto;margin:.8rem 0;border:1px solid var(--line);border-radius:12px;background:var(--card)}.scroll svg{display:block;margin:auto}
svg text{font-family:"Iowan Old Style",Palatino,"Palatino Linotype",Georgia,"PT Serif",serif;fill:var(--ink)}svg .nm{font-size:14.5px}svg .yr{font-size:12px;fill:var(--soft)}svg a{cursor:pointer;text-decoration:none}
.tree{width:max(min(100%,var(--w)),calc(var(--w)*.7));height:auto;padding:.6rem}
.ln{fill:none;stroke:#9a9384;stroke-width:1.8}.ln.open{stroke:var(--warm);stroke-dasharray:6 5}.ln.other{stroke-dasharray:1.5 4;stroke-linecap:round}
.card rect{fill:#fff;stroke:#c9c1b1}.card:hover rect,.card:focus rect{stroke:var(--accent);stroke-width:2.2}.card image{clip-path:circle(50%)}
.led .card:not(.mine){opacity:.5}.led .ln:not(.mine){opacity:.35}.card.mine rect{fill:#fdf3dc;stroke:var(--glow);stroke-width:2.4}.ln.mine{stroke:var(--glow);stroke-width:3.4}.card.from rect{fill:var(--glow)}.led .card:hover{opacity:1}
.key svg{vertical-align:middle}
.fan{width:100%;min-width:640px;max-width:1080px;padding:.8rem}.fan text{text-anchor:middle}.part path{fill:var(--c);stroke:#fffdf9;stroke-width:2;fill-opacity:.88}.part text,.centre text{fill:#fff}.part .yr,.centre .yr{fill:#f1e9da}
.part:hover path,.part:focus path{fill-opacity:1}.part.open path{fill-opacity:.13;stroke:var(--c);stroke-dasharray:6 5}.part.open text{fill:var(--ink)}.gap{fill:#f1ece1;stroke:#fffdf9;stroke-width:2}.centre path{fill:var(--deep)}
.paged .fanbox{display:none}.paged .fanbox.on{display:block}.pick{display:block;font-size:.9rem;color:var(--soft);}.pick select{max-width:22rem;display:block}
.map{width:100%;min-width:640px;border-radius:12px}.sea{fill:#dfe9ea}.land{fill:#f6f0e3;stroke:#c6bda9;stroke-width:.8}
.move path{fill:none;stroke:var(--warm);stroke-width:2.2;stroke-linecap:round;opacity:.82}.move path:first-of-type{stroke-dasharray:var(--l);animation:draw 1.5s ease-out}.move.open path:first-of-type{stroke-dasharray:6 6;animation:none}
.move:hover path{stroke:var(--accent);stroke-width:4;opacity:1}@keyframes draw{from{stroke-dashoffset:var(--l)}to{stroke-dashoffset:0}}
.place circle{fill:var(--deep);stroke:#fff;stroke-width:2}.map .place text{font-size:15px;paint-order:stroke;stroke:#fffdf9;stroke-width:4px;stroke-linejoin:round}
.tools{display:flex;flex-wrap:wrap;gap:.6rem 1.2rem;align-items:end;font-size:.9rem;color:var(--soft)}.tools[hidden]{display:none}.tools label{flex:1 1 12rem}input[type=range]{width:100%;min-height:44px;accent-color:var(--warm);display:block}output{color:var(--ink);font-weight:700}
.lives{width:100%;min-width:680px;padding:.6rem .4rem}.grid{stroke:#ebe4d6}.bar{fill:#8fb0b4}.fade{fill:#cfdcdc}.life:hover .bar{fill:var(--accent)}.mark circle{fill:var(--warm);stroke:#fff;stroke-width:1.5}.mark:hover circle{r:7px}.blur{stroke:var(--soft);stroke-width:1.6;stroke-dasharray:3 3}
dialog{border:0;border-radius:14px;padding:1.2rem 1.4rem;width:min(46rem,94vw);max-height:90vh;color:var(--ink);background:var(--card);box-shadow:0 20px 70px #0006}dialog::backdrop{background:#16282fb0}dialog form{position:sticky;top:0;text-align:right;height:0}dialog article{border:0}
.asked{border-left:3px solid var(--glow);padding-left:.8rem;margin-right:6rem}.asked:empty{display:none}
.paged section{display:none}.paged section.on{display:block}
a:focus-visible,select:focus-visible,button:focus-visible,.scroll:focus-visible{outline:3px solid var(--glow);outline-offset:2px}
@media screen{.off{display:none}svg .off{display:inline;opacity:.13}.move.off{display:none}.pick[hidden]{display:none}}
@media (max-width:40rem){.cards li,.cards li.big,.cards li:first-child:last-child,.cards .big+li:last-child{display:block}.cards li .cover[style],.cards .big+li:last-child .cover[style]{min-height:13rem;height:13rem}}
@media (max-width:30rem){figure.lead{float:none;width:auto;margin:1rem 0}.facts li{grid-template-columns:1fr;gap:0}.portrait{width:104px;height:126px}dl,.years{grid-template-columns:5.6rem 1fr}.two div+div{border-left:0;border-top:1px dashed var(--warm);padding:.4rem 0 0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
@media print{@page{size:A4;margin:17mm 15mm}@page:first{margin:0}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}body{background:none;font-size:11pt}nav,.reader,.screen,dialog{display:none!important}
 header,.inside header{height:296mm;padding:75mm 22mm 0;break-after:page}header h1,.inside header h1{font-size:46pt}.inside header .under{display:block}.inside .faces,.inside .strip{display:flex}.faces a{width:20mm;height:20mm}
 main,.in{max-width:none;padding:0}.wide{width:auto;margin:0;transform:none}.paged section,section{display:block}section.new,.print-page{break-before:page}
 .scroll{overflow:visible;border:0}.tree,.fan,.map,.lives{width:100%!important;min-width:0;padding:0}.move path:first-of-type{animation:none;stroke-dasharray:none}
 h2,h3,h4{break-after:avoid}.cards{display:block}.cards li,.cards li.big,.cards li:first-child:last-child,.cards .big+li:last-child{border:0;display:block;border-radius:0}.cover{display:none}.cards h3{margin:0}details::details-content{content-visibility:visible;height:auto}.reveal summary{list-style:none}blockquote,figure,.box,.reveal{break-inside:avoid}figure.lead{width:60mm}img{max-height:72mm;width:auto}li,dd,img,.memory,.path,.clash,article,svg,section:not(.new):not(#contents){break-inside:avoid}h2+p,.path{break-after:avoid}a{color:inherit;text-decoration:none}.memory{background:none;border:1px solid var(--soft)}}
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
 function all(q,f,root){(root||document).querySelectorAll(q).forEach(f)}
 function byId(id){return document.getElementById(id)}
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
 function reader(){all('[data-path]',function(b){fill(b,b.dataset.path,true)});all('[data-near]',function(b){fill(b,b.dataset.near,false)});
  var line=Object.create(null),queue=who.value?[who.value]:[];while(queue.length){var p=queue.pop();if(line[p])continue;line[p]=1;(D.edges[p]||[]).forEach(function(e){if(e[1]==='u')queue.push(e[0])})}
  all('.tree',function(t){t.classList.toggle('led',!!who.value);
   all('.card',function(c){c.classList.toggle('mine',!!line[c.dataset.card]);c.classList.toggle('from',c.dataset.card===who.value)},t);
   all('.ln',function(l){l.classList.toggle('mine',!!(line[l.dataset.a]&&line[l.dataset.b]&&l.dataset.kind==='up'))},t)});
  var c=byId('centre');if(c&&who.value&&byId('fan').querySelector('[data-fan="'+CSS.escape(who.value)+'"]')){c.value=who.value;c.onchange()}}
 // A picture is stored once, beside its document. The tree and the cover borrow it.
 function picture(id){var a=document.querySelector('article[data-doc="'+CSS.escape(id)+'"] img');return a&&a.src}
 all('[data-face]',function(i){var s=picture(i.dataset.face);if(s)i.setAttribute('href',s)});
 all('[data-bg]',function(i){var s=picture(i.dataset.bg);if(s)i.style.backgroundImage='url("'+s+'")'});
 all('img[data-pic]',function(i){var s=picture(i.dataset.pic);if(s)i.src=s});
 window.onbeforeprint=function(){all('details',function(d){d.open=true})};
 var centre=byId('centre');if(centre)centre.onchange=function(){all('[data-fan]',function(f){f.classList.toggle('on',f.dataset.fan===centre.value)})};
 function only(root,id,more){all('[data-who]',function(e){var there=!id||(' '+e.dataset.who+' ').indexOf(' '+id+' ')>=0,on=there&&(!more||more(e));(e.closest('dd')||e).classList.toggle('off',!on);
   var dt=e.closest('dd')&&e.closest('dd').previousElementSibling;if(dt)dt.classList.toggle('off',!on)},root)}
 var whose=byId('whose');if(whose){whose.parentNode.hidden=false;whose.onchange=function(){only(byId('timeline'),whose.value)}}
 var mover=byId('mover'),until=byId('until'),play=byId('play'),clock;
 function moves(){if(until)byId('when').textContent=until.value;only(byId('map'),mover.value,function(e){return !until||!e.dataset.year||+e.dataset.year<=+until.value})}
 if(mover){mover.closest('.tools').hidden=false;mover.onchange=moves;if(until){until.oninput=function(){clearInterval(clock);moves()};
  play.onclick=function(){clearInterval(clock);until.value=until.min;moves();clock=setInterval(function(){until.value=+until.value+1;moves();if(until.value===until.max)clearInterval(clock)},90)}}}
 // A document opens over the page, so that the reader does not lose the place.
 var paper=byId('paper');
 function open(id,from){var a=document.querySelector('article[data-doc="'+CSS.escape(id)+'"]');if(!a||!paper.showModal)return false;
  var c=a.cloneNode(true),s=paper.querySelector('.sheet'),li=from&&from.closest('li[data-claim]');all('[id]',function(e){e.removeAttribute('id')},c);s.textContent='';s.appendChild(c);
  paper.querySelector('.asked').textContent=li?li.dataset.claim:'';if(!paper.open)paper.showModal();paper.scrollTop=0;return true}
 document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href]');if(e.target===paper)paper.close();if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return;
  var h=a.getAttribute('href');if(h.indexOf('#d-')===0){if(open(decodeURIComponent(h.slice(3)),a))e.preventDefault()}else if(h.charAt(0)==='#'){if(paper.open)paper.close();if(h===location.hash)show()}});
 function show(){var id='';try{id=decodeURIComponent(location.hash.slice(1))}catch(e){}
  if(paper.open)paper.close();var t=id&&byId(id),s=t&&t.closest('section')||byId('contents');
  document.body.classList.toggle('inside',s.id!=='contents');all('section',function(x){x.classList.toggle('on',x===s)});
  all('nav a',function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+(t?id:'contents'))});
  // A wide drawing on a narrow screen opens at its middle, not at its empty edge.
  all('.scroll',function(b){if(!b.dataset.seen&&b.clientWidth&&b.scrollWidth>b.clientWidth){b.dataset.seen=1;b.scrollLeft=(b.scrollWidth-b.clientWidth)/2}});
  if(t&&t!==s)t.scrollIntoView();else if(id)scrollTo(0,0)}
 document.body.classList.add('paged');document.querySelector('.reader').hidden=false;who.onchange=gen.onchange=reader;window.onhashchange=show;show();reader()})();
"""


# Family papers may be in Russian. Its letters are written as codes: the repository is in English only.
VOWELS = "\u0430\u0435\u0438\u043e\u0443\u044b\u044d\u044e\u044f\u044caeiouy"
PATRONYMIC = re.compile(r".+(\u043e\u0432\u0438\u0447|\u0435\u0432\u0438\u0447|\u0438\u0447|\u043e\u0432\u043d\u0430|\u0435\u0432\u043d\u0430|\u0438\u0447\u043d\u0430|ovich|evich|yich|ovna|evna|ichna)")


# Words that join a given name with another surname of the same person, and so allow a longer gap.
# The Russian ones: by marriage, born, maiden, former, name, surname.
RENAMED = re.compile(r"\u0437\u0430\u043c\u0443\u0436.*|\u043c\u0443\u0436\u0443|\u0443\u0440\u043e\u0436\u0434.*|\u0440\u043e\u0436\u0434\u0435\u043d.*|\u0434\u0435\u0432\u0438\u0447.*|\u0431\u044b\u0432\u0448.*|nee|born|married|maiden|formerly|known|called|name|alias|aka|\u0438\u043c\u044f|\u0438\u043c\u0435\u043d\u0438|\u0444\u0430\u043c\u0438\u043b\u0438\u044f|\u0444\u0430\u043c\u0438\u043b\u0438\u0438|\u0436\u0435")


FIELD = "\x1f"  # divides the fields of a row when they are searched for names together


def fold(text):
    """Lower case without accents, apostrophes and invisible characters, so that yo equals ye and a soft hyphen disappears."""
    text = "".join(c for c in unicodedata.normalize("NFKD", re.sub("['\u2018\u2019\u02bc`]|(?<=\\w)[*]+(?=\\w)", "", html.unescape(text))) if unicodedata.category(c) not in ("Mn", "Cf")).casefold()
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


class Close(tuple):
    """A pair that counts only side by side. "Anne Abramovich" may be a second name and a surname, or a name and a patronymic
    that brothers share: "Gertrude Abramovich" must be found, "Lesnoy Sergey Ivanovich" is somebody else."""

    def __eq__(self, other):
        return isinstance(other, Close) and tuple.__eq__(self, other)

    def __hash__(self):
        return hash(("close", *self))


# Family names that a register may put first without a comma: Lesnaya Anna. The Russian endings are written as codes.
FAMILY_FIRST = re.compile(r".{2,}(?:\u043e\u0432\u0430?|\u0435\u0432\u0430?|\u0438\u043d\u0430?|\u044b\u043d\u0430?|\u0430\u044f|\u043e\u0438|\u0438\u0438|\u044b\u0438|\u044b\u0445|\u043a\u043e|\u0443\u043a|\u044e\u043a|ova?|eva?|aya|skiy|sky)")
TITLES = {"mr", "mrs", "ms", "miss", "dr", "sir", "lady"}


def name_words(name):
    words = re.findall(r"[^\W\d_]+", re.sub(r"[\u00ad\u200b-\u200f'\u2018\u2019\u02bc`]", "", unicodedata.normalize("NFC", name)))
    words = [fold(w) for w in [w for w in words if not w.islower()] or words]
    return [w for w in words if w not in TITLES] or words


def name_pairs(name):
    """Pairs of words that together give a person away; a single word when the register has no more."""
    words = name_words(name)
    if len(words) < 2:
        return {(w, "") for w in words}
    before, _, after = name.partition(",")
    family, given = name_words(before), name_words(after)
    if len(family) == 1 and given:  # "Vance, Gertrude Anne": people write "Gertrude Anne Vance"
        return {(one, family[0]) for one in given} | (name_pairs(after) if len(given) > 1 else set())
    fathers = [i for i, w in enumerate(words) if i and PATRONYMIC.fullmatch(w)]
    if len(words) > 2 and fathers:  # the given name stands before the patronymic
        given = words[fathers[0] - 1]
        pairs = {(given, w) for i, w in enumerate(words) if i != fathers[0] - 1}
        if fathers[0] == len(words) - 1 and not words[-1].endswith(("\u043d\u0430", "na")):
            pairs |= {Close((w, words[-1])) for w in words[:-2]}
        return pairs
    pairs = {(a, b) for i, a in enumerate(words) for b in words[i + 1:]}
    if len(words) == 2 and FAMILY_FIRST.fullmatch(words[0]):
        pairs.add((words[1], words[0]))
    return pairs


@lru_cache(maxsize=None)
def pieces(word):
    """Every run of at least six letters in a word, and the word itself."""
    word = word[:80]
    return {word[a:b] for a in range(len(word)) for b in range(a + 6, len(word) + 1)} | {word}


def run_together(text, joined):
    """True if both names stand in an address or a handle without a gap: gertrudevance@example.com, @GertrudeVance."""
    for chunk in text.split():
        chunk = chunk.strip(".,:;!?()[]\"")
        if re.search(r"[@/:._\d-]|[^\W\d_][A-Z]", chunk) and any(not joined.isdisjoint(pieces(word)) for word in re.findall(r"[^\W\d_]+", fold(chunk))):
            return True
    return False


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
    for part in re.sub(r"(?<=\w)\.(?=[^\W\d_])", " ", fold(text)).split(FIELD):
        words, stops, commas = [], set(), set()
        for token in re.findall(r"[^\W\d_]+|[.,;!?|]", part):
            if token in TITLES:
                continue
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
                if isinstance(pair[-1], Close) and (i + 1 in stops or i + 1 not in commas):
                    near = []  # "Sergey Ivanovich Lesnoy" is a brother; "Abramovich, Gertrude" is she
                elif isinstance(pair, Close) or len(pair) == 3 and reach < 5:  # surname first: only side by side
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
        own = [value for key, value in attrs.items() if key in ("id", "href", "value", "alt", "aria-label") and value]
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


def bare(data):
    """A photograph without what the camera wrote into it: place, owner, date, comments. Only the way it is turned stays."""
    if data.startswith(b"\xff\xd8"):
        out, at = [data[:2]], 2
        while data[at:at + 1] == b"\xff" and at + 4 <= len(data) and data[at + 1] != 0xDA:
            kind, size = data[at + 1], 2 + int.from_bytes(data[at + 2:at + 4], "big")
            part = data[at:at + size]
            if kind == 0xE1 and part[4:10] == b"Exif\0\0":
                order = "big" if part[10:12] == b"MM" else "little"
                start = 10 + int.from_bytes(part[14:18], order)
                for i in range(int.from_bytes(part[start:start + 2], order)):
                    tag = part[start + 2 + 12 * i:start + 14 + 12 * i]
                    turn = int.from_bytes(tag[8:10], order)
                    if int.from_bytes(tag[:2], order) == 0x112 and 1 < turn < 9:
                        out.append(b"\xff\xe1\0\x22Exif\0\0MM\0*\0\0\0\x08\0\x01\x01\x12\0\x03\0\0\0\x01\0" + bytes([turn]) + bytes(6))
            elif kind not in {0xE1, 0xFE, *range(0xE3, 0xEE), 0xEF}:  # colours stay
                out.append(part)
            at += size
        # Phones append further pictures and videos, with their own notes, after the end of the first one.
        end = data.rfind(b"\xff\xd9") if data.count(b"\xff\xd8\xff") == 1 else data.find(b"\xff\xd9", at)
        return b"".join(out) + data[at:end + 2 if end > 0 else None]
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        out, at = [data[:8]], 8
        while at + 12 <= len(data):
            size = 12 + int.from_bytes(data[at:at + 4], "big")
            if data[at + 4:at + 8] not in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"):
                out.append(data[at:at + size])
            at += size
        return b"".join(out)
    return data


def split_ids(text):
    return [part.strip() for part in re.split(r"[;,]", text) if part.strip()]


csv.field_size_limit(2 ** 31 - 1)  # a cemetery register may name thousands of people in one field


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
OPENING = "opening"  # stories/opening.md stands at the beginning of the book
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
        self.hidden_numbers = self.joined = None
        self.hidden_pairs = set().union(*map(self.names, hidden))
        for pid in namesakes:
            if pid not in self.people:
                raise ValueError(f"--namesake {pid}: no such person is shown")
            own = FIELD.join(clean(self.people[pid], column) for column in NAMES)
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
        self.unsure, seen = set(), set()  # births and deaths whose date no document supports
        for row in self.claims.values():
            key = (clean(row, "subject_person_ids"), clean(row, "claim_type").casefold())
            if key[1] in ("birth", "death") and key not in seen:
                seen.add(key)
                if (clean(row, "status").casefold() or "unassessed") not in SUPPORTED:
                    self.unsure.add(key)
        self.links = self.load_links(folder / "relationship-register.csv")
        self.places, self.events = self.load_places(folder)
        self.stories, self.chapters = self.load_stories(folder / "stories")
        self.chosen = False  # True when somebody named the chapters and their order
        self.pictures = self.load_pictures(folder / "documents")

    def name(self, pid):
        return clean(self.people[pid], "preferred_label") or pid

    @staticmethod
    def names(row):
        """Name pairs of one person from every name column."""
        found = set()
        for name in [name for column in NAMES for name in re.split(r"[;|\n]", clean(row, column))]:
            pairs, maiden = name_pairs(name), re.match(r"\s*(\w+)", fold(name))
            if maiden and RENAMED.fullmatch(maiden[1]) and all(not pair[1] for pair in pairs):
                # "nee Stone" is no name by itself: her parents are called Stone too.
                pairs = {(own, pair[0]) for pair in pairs for own in name_words(clean(row, "preferred_label")) if own != pair[0]}
            found |= pairs
        return found

    def mentions_hidden(self, text):
        folded = fold(text)
        numbers = (i for i in self.hidden_ids if not i.isdigit())
        return (any(re.search(rf"(?<![\w-]){re.escape(fold(i))}(?![\w-])", folded) for i in numbers) or self.points_hidden(text)
                or mentions(text, self.hidden_pairs) is not None or run_together(text, self.hidden_joined()))

    def hidden_joined(self):
        if self.joined is None:
            self.joined = {one + other for a, b in self.hidden_pairs if a and b for one, other in ((a, b), (b, a))}
        return self.joined

    def points_hidden(self, text):
        """The number of a hidden person in any dress: (<P-3>), #p-P-3, person:p_3."""
        if self.hidden_numbers is None:
            numbers = [{int(found[1]) for found in (re.fullmatch(r"P-(\d+)", one) for one in ids) if found} for ids in (self.hidden_ids, self.people)]
            self.hidden_numbers = numbers[0] - numbers[1]
        return any(int(number) in self.hidden_numbers for number in re.findall(r"(?<![^\W_])(?:[Pp][-\u2010-\u2015_]|P\s?[.#]?\s?|(?i:person)\W{0,2}(?:p\W{0,2})?)(\d+)", urllib.parse.unquote(html.unescape(text))))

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
            free = people == "person_ids" and is_background(row)  # a page about a time or a trade concerns nobody in person
            if not ids and not free or not set(ids) <= set(self.people):
                reason = f"{people} is empty" if not ids else "it concerns someone who is not shown"
            elif self.mentions_hidden(urllib.parse.unquote(FIELD.join(clean(row, column) for column in (key, "status", *texts)))):
                reason = "it names someone who is not shown"
            else:
                kept[clean(row, key)] = row
                continue
            self.left_out += 1
            self.notes.append(f"{clean(row, key)}: left out, {reason}")
        return kept

    def load_places(self, folder):
        """({place: (latitude, longitude)}, [what happened to whom, when and where])"""
        places = {}
        for row in read_rows(folder / "place-register.csv", "place_id"):
            try:
                lat, lon = float(clean(row, "latitude")), float(clean(row, "longitude"))
            except ValueError:
                lat = lon = 999
            if abs(lat) <= 90 and abs(lon) <= 180:
                places[clean(row, "place_name")] = (lat, lon)
            else:
                self.notes.append(f"{clean(row, 'place_id')}: not on the map, latitude and longitude must be numbers in degrees")
        events = []
        for number, row in self.filtered(folder / "event-register.csv", "event_id", "person_id", ("date", "place_name")).items():
            kind = clean(row, "event_type").casefold()
            if clean(row, "place_name") not in places or kind not in ("born", "lived", "died") or clean(row, "person_id") not in self.people:
                self.notes.append(f"{number}: not on the map, it needs one person, one of born, lived, died, and a place of place-register.csv")
                continue
            events.append({"person_id": clean(row, "person_id"), "event_type": kind, "date": clean(row, "date"), "place": clean(row, "place_name"),
                           "open": (clean(row, "status").casefold() or "unassessed") not in SUPPORTED})
        return places, events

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
            why = clean(row, "rationale")
            if status not in SUPPORTED and why and not self.mentions_hidden(why):
                link["why"] = why
        for key in refuted & set(links):
            links[key]["open"] = True
        return links

    def load_stories(self, folder):
        """({"opening" or a person: text}, {file name: chapter})"""
        stories, chapters = {}, []
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            name = path.stem
            if path.is_symlink():
                self.notes.append(f"stories/{path.name}: left out, it is a link to another place")
                continue
            chapter = None
            if name not in self.people and name != OPENING:
                if is_person_file(name, self.people, self.hidden_ids):
                    self.notes.append(f"stories/{path.name}: left out, no such person is shown")
                    continue
                chapter = Chapter(name, path.read_text(encoding="utf-8-sig"))
                if not chapter.whole or not re.fullmatch(r"[\w-]+", name):
                    self.notes.append(f"stories/{path.name}: left out. A chapter begins with \"# Title\", \"- kind: story\" and a line \"---\" before its text; "
                                      "its file name has only letters, digits and hyphens")
                    continue
                if chapter.unread or set(chapter["people"]) - set(self.people):
                    # A slip such as "persons: P-9" or "P-1 P-9" must not publish what was meant to stay out.
                    strange = chapter.unread + [f"no such person is shown: {one[:40]}" for one in chapter["people"] if one not in self.people]
                    self.left_out += 1
                    self.notes.append(f"stories/{path.name}: left out, {'; '.join(strange)}")
                    continue
                words = re.sub(r"(?<=[a-z])(?=[A-Z])|[-_\d]+", " ", name)
                if self.points_hidden(name.upper()) or self.mentions_hidden(words) or mentions_anywhere(words, self.hidden_pairs) or run_together(name + ".md", self.hidden_joined()):
                    self.left_out += 1
                    self.notes.append(f"stories/{path.name}: left out, its file name names someone who is not shown")
                    continue
            text = re.sub(r"<!--.*?(-->|\Z)", "", path.read_text(encoding="utf-8-sig"), flags=re.S).strip()
            top, body = chapter.words() if chapter else ("", text)
            # "[Grace](P-9), born in Boston" points to one hidden person even without the surname.
            linked = {number(target.strip().lstrip("#")) for target in re.findall(r"\]\(([^)]*)\)", text)} | set(chapter["people"] if chapter else ())
            if linked & self.hidden_ids or self.points_hidden(text) or self.mentions_hidden(top) or any(self.mentions_hidden(part) for _, part in Printed(markdown(body, self.people)).parts):
                self.left_out += 1
                self.notes.append(f"stories/{path.name}: left out, it names someone who is not shown")
            elif chapter:
                chapters.append(chapter)
            elif text:
                stories[name] = text
        # A version for children does not outlive its story: it tells the same about the same people.
        while lost := [one for one in chapters if one["version of"] and one["version of"] not in {other.name for other in chapters}]:
            chapters = [one for one in chapters if one not in lost]
            self.left_out += len(lost)
            self.notes += [f"stories/{one.name}.md: left out, its story {one['version of']} is not in the book" for one in lost]
        return stories, {one.name: one for one in sorted(chapters, key=lambda one: one.order)}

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
                pictures[path.stem] = f"data:image/{kind};base64,{base64.b64encode(bare(data)).decode('ascii')}"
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


def inline(text, people, papers=(), chapters=()):
    """Emphasis and links to people, documents and chapters of the book. Every other link becomes plain text."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    out, end = [], 0
    for match in re.finditer(r"\[([^\]]+)\]\(([^)]*)\)", text):
        target = match.group(2).strip().lstrip("#")
        out.append(esc(text[end:match.start()]))
        kind = "p" if target in people else "d" if target in papers else ""
        if target.startswith("chapter:") and target[8:] in chapters:
            kind, target = "c", target[8:]
        out.append(f'<a href="#{kind}-{esc(target)}">{esc(match.group(1))}</a>' if kind else esc(match.group(1)))
        end = match.end()
    text = "".join(out) + esc(text[end:])
    text = re.sub(r"\*\*(\S(?:.*?\S)?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"(?<![\w*])\*(\S(?:.*?\S)?)\*(?![\w*])", r"<em>\1</em>", text)


def markdown(text, people, papers=(), chapters=()):
    """The small part of Markdown that a story needs: headings, paragraphs, lists, quotations."""
    out, items, lines, quote = [], [], [], []
    numbered = False

    def shown(part):
        return inline(part, people, papers, chapters)

    def flush():
        if lines:
            out.append(f"<p>{shown(' '.join(lines))}</p>")
        if items:
            tag = "ol" if numbered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{shown(item)}</li>" for item in items) + f"</{tag}>")
        if quote:
            out.append("<blockquote>" + "".join(f"<p>{shown(part)}</p>" for part in " ".join(quote).split("\n") if part.strip()) + "</blockquote>")
        for one in (lines, items, quote):
            one.clear()

    for line in (raw.strip() for raw in text.splitlines()):
        heading, item, count = re.match(r"#{1,6}\s+(.*)", line), re.match(r"[-*]\s+(.*)", line), re.match(r"\d{1,2}[.)]\s+(.*)", line)
        if line.startswith(">"):
            if not quote:
                flush()
            quote.append(line.lstrip("> ") or "\n")
        elif heading or not line:
            flush()
            if heading:
                out.append(f"<h3>{shown(heading.group(1))}</h3>")
        elif item or count and (not lines and not quote):
            if lines or quote or items and numbered != bool(count):
                flush()
            numbered = bool(count)
            items.append((item or count).group(1))
        elif items:
            items[-1] += " " + line
        elif quote:
            quote.append(line)
        else:
            lines.append(line)
    flush()
    return "\n".join(out)


def is_background(artifact):
    return clean(artifact, "source_type").casefold().startswith("background")


def is_memory(artifact):
    kind = clean(artifact, "source_type").casefold()
    return any(re.search(rf"\b{word}", kind) for word in MEMORY)


def case_chapters(case):
    """Chapters whose events go into the timeline: a version for children repeats those of its story."""
    return [one for one in case.chapters.values() if one["version of"] not in case.chapters]


class Book:
    def __init__(self, case, title=None, subtitle="", reader=("", 0)):
        self.case, self.w = case, WORDS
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
        w, status = self.w, clean(row, "status").casefold() or "unassessed"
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
        return f'<li data-claim="{esc(clean(row, "claim_text"))}">{esc(clean(row, "claim_text"))}<br><span class="soft">{". ".join(parts)}.</span>{clash}</li>'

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
            facts = " · ".join(filter(None, (clean(row, "source_type"), clean(row, "record_date"), clean(row, "place_as_written"))))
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
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="robots" content="noindex">{MARK}<title>{esc(self.title)}</title><style>{CSS}</style></head><body>
{self.cover()}<nav><div class="in">{nav}</div></nav>
<main>{"".join(body)}</main><dialog id="paper"><form method="dialog"><button>{w["close"]}</button></form><p class="asked"></p><div class="sheet"></div></dialog>
<script type="application/json" id="data">{data}</script><script>{SCRIPT}{PAGE}</script></body></html>
"""


STEPS = ["self", "child", "grandchild", "great-grandchild"]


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
    parser.add_argument("--subtitle", default="", help="a line under the title (default: the years of the book)")
    parser.add_argument("--for", dest="reader", default="", metavar="ID", help="a copy for one reader: the person of the book whom they know")
    parser.add_argument("--as", dest="who", default="self", choices=STEPS, help="who the reader is to that person (default: self)")
    parser.add_argument("--chapters", metavar="NAMES", help="only these chapters, in this order: names of files in stories/, with commas between them")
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
                record.write_case(folder, born=WORDS["born"], died=WORDS["died"], lived=WORDS["lived"])
                case = Case(folder, args.include_living, args.namesake)
            case.notes += into_git(args.out, args.family) + record.notes + [f'{name}:{number} still repeats the corrected value "{wrong}"'
                                          for name, number, _, wrong in record.repeated()]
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
        write(args.out, Book(case, args.title, args.subtitle, (args.reader, STEPS.index(args.who))).html())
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
