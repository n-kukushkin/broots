"""How the book looks: its words, styles, script and page."""

WORDS = {
    "title": "Family book", "contents": "Start", "timeline": "Timeline", "documents": "Documents",
    "memories": "Family memories", "about": "How to read this book", "reader": "Whom in the book do you know?",
    "choose": "choose a person", "self": "I am this person", "gen": ["their child", "their grandchild", "their great-grandchild"],
    "i_am": "Who are you to them?", "you": "You", "possibly": "possibly", "parents": "Parents", "children": "Children",
    "partners": "Spouses", "known": "What we know", "sources": "Sources", "differs": "Told or written differently",
    "hidden_source": "Some sources are left out of this book", "no_source": "No source yet", "open": "Still open", "disputed": "The sources disagree",
    "born": "Born", "died": "Died", "undated": "Without a year", "draft": "Draft, not for sharing: the family record contradicts itself (contradictions: {}). This shows only one side.", "people": "People", "kept": "Kept at", "link": "Web page", "named": "Names",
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
:root{--ink:#23262c;--soft:#5d6470;--line:#d9d3c7;--paper:#fbf8f2;--card:#fffdf9;--accent:#1f5c6b;--memory:#f4ead4;--deep:#1d3a44;--warm:#994324;--glow:#e8b04a}
*{box-sizing:border-box}
html{scroll-padding-top:4rem}
body{margin:0;background:var(--paper);color:var(--ink);font:1.125rem/1.62 "Iowan Old Style",Palatino,"Palatino Linotype",Georgia,"PT Serif",serif}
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
nav{position:sticky;top:0;z-index:2;background:var(--paper);border-bottom:1px solid var(--line)}nav .in{display:flex;max-width:54rem;gap:0 1.3rem;flex-wrap:wrap}
nav a{padding:.75rem 0 .6rem;font-size:.95rem;text-decoration:none;white-space:nowrap;border-bottom:3px solid transparent}nav a:hover,nav a.on{border-color:var(--warm);color:var(--ink)}
.draft{margin:0;padding:.7rem 1rem;background:#7a1f1f;color:#fff;text-align:center}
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
.part{font-size:1.5rem;border-top:1px solid var(--line);padding-top:1.3rem}.cards{list-style:none;padding:0;max-width:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:1.4rem}.cards li{margin:0;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}.cards li>div{padding:.8rem 1.1rem 1rem}.cards h3{margin:.15rem 0 .3rem;font-size:1.35rem;font-weight:400}.cards h3 a{color:var(--ink);text-decoration:none}.cards h3 a:hover{text-decoration:underline}.cards p{margin:.2rem 0 .5rem}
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
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:.3rem 1.4rem}.two div+div{border-left:1px dashed var(--warm);padding-left:1rem}
.wide{width:min(74rem,100vw - 2.2rem);margin-left:50%;transform:translateX(-50%)}
.wide>h2,.wide>h3,.wide>p,.wide>ul,.wide>dl,.wide>.tools,.wide>.pick{max-width:41.8rem;margin-left:auto;margin-right:auto}
.scroll{overflow-x:auto;margin:.8rem 0;border:1px solid var(--line);border-radius:12px;background:var(--card)}.scroll svg{display:block;margin:auto}
svg text{font-family:"Iowan Old Style",Palatino,"Palatino Linotype",Georgia,"PT Serif",serif;fill:var(--ink)}svg .nm{font-size:14.5px}svg .yr{font-size:12px;fill:var(--soft)}svg a{cursor:pointer;text-decoration:none}
.tree{width:max(min(100%,var(--w)),calc(var(--w)*.7));height:auto;padding:.6rem}
.ln{fill:none;stroke:#9a9384;stroke-width:1.8}.ln.open{stroke:var(--warm);stroke-dasharray:6 5}.ln.other{stroke-dasharray:1.5 4;stroke-linecap:round}
.card rect{fill:#fff;stroke:#c9c1b1}.card:hover rect,.card:focus rect{stroke:var(--accent);stroke-width:2.2}.card image{clip-path:circle(50%)}
.led .ln:not(.mine){opacity:.35}.card.mine rect{fill:#fdf3dc;stroke:var(--glow);stroke-width:2.4}.ln.mine{stroke:var(--glow);stroke-width:3.4}.card.from rect{fill:var(--glow)}.led .card:hover{opacity:1}
.key svg{vertical-align:middle}
.fan{width:100%;min-width:640px;max-width:1080px;padding:.8rem}.fan text{text-anchor:middle}.part path{fill:var(--c);stroke:#fffdf9;stroke-width:2;fill-opacity:.88}.part text,.centre text{fill:#fff}.part .yr,.centre .yr{fill:#f1e9da}
.part:hover path,.part:focus path{fill-opacity:1}.part.open path{fill-opacity:.13;stroke:var(--c);stroke-dasharray:6 5}.part.open text{fill:var(--ink)}.gap{fill:#f1ece1;stroke:#fffdf9;stroke-width:2}.centre path{fill:var(--deep)}
.paged .fanbox{display:none}.paged .fanbox.on{display:block}.pick{display:block;font-size:.9rem;color:var(--soft);}.pick select{display:block}
.map{width:100%;min-width:640px;border-radius:12px}.sea{fill:#dfe9ea}.land{fill:#f6f0e3;stroke:#c6bda9;stroke-width:.8}
.move path{fill:none;stroke:var(--warm);stroke-width:2.2;stroke-linecap:round;opacity:.82}.move path:first-of-type{stroke-dasharray:var(--l);animation:draw 1.5s ease-out}.move.open path:first-of-type{stroke-dasharray:6 6;animation:none}
.move:hover path{stroke:var(--accent);stroke-width:4;opacity:1}@keyframes draw{from{stroke-dashoffset:var(--l)}to{stroke-dashoffset:0}}
.place circle{fill:var(--deep);stroke:#fff;stroke-width:2}.map .place text{font-size:15px;paint-order:stroke;stroke:#fffdf9;stroke-width:4px;stroke-linejoin:round}
.tools{display:flex;flex-wrap:wrap;gap:.6rem 1.2rem;align-items:end;font-size:.9rem;color:var(--soft)}.tools[hidden]{display:none}.tools label{flex:1 1 12rem}input[type=range]{width:100%;min-height:44px;accent-color:var(--warm);display:block}output{color:var(--ink);font-weight:700}
.lives{width:100%;min-width:680px;padding:.6rem .4rem}.grid{stroke:#ebe4d6}.bar{fill:#8fb0b4}.fade{fill:#cfdcdc}.life:hover .bar{fill:var(--accent)}.mark circle{fill:var(--warm);stroke:#fff;stroke-width:1.5}.mark:hover circle{r:7px}.blur{stroke:var(--soft);stroke-width:1.6;stroke-dasharray:3 3}
dialog{border:0;border-radius:14px;padding:1.2rem 1.4rem;width:min(46rem,94vw);max-height:90vh;color:var(--ink);background:var(--card);box-shadow:0 20px 70px #0006}dialog::backdrop{background:#16282fb0}dialog form{position:sticky;top:0;text-align:right;height:0}dialog article{border:0}
.asked{border-left:3px solid var(--glow);padding-left:.8rem;margin-right:6rem}.asked:empty{display:none}
.paged section{display:none}.paged section.on{display:block}
body{overflow-wrap:anywhere}
:focus-visible{outline:3px solid #124f60;outline-offset:2px;box-shadow:0 0 0 3px white}
header :focus-visible{outline-color:var(--glow);box-shadow:0 0 0 3px var(--deep)}

nav a:focus-visible,.cover:focus-visible{outline-offset:-3px;box-shadow:inset 0 0 0 6px white}
.tools label,.heads a,.cards li,.two div{min-width:0}
.pick select{max-width:min(22rem,100%)}

.card.from .yr{fill:var(--ink)}
.fan .part:not(.open) path{fill-opacity:1;filter:brightness(.85)}
.fan .part:not(.open) text,.fan .centre text{fill:white}
svg a:focus-visible{outline:3px solid #111}
@media screen and (max-width:64rem){
 nav{position:static}html{scroll-padding-top:0}
 nav a{white-space:normal;padding:.4rem 0}
}
@media screen and (max-width:30rem){
 main,.in{padding:0 .6rem}
 .reader,.box,.reveal,.memory,dialog{padding:.5rem}
 .asked{margin-right:0}dialog form{position:static;height:auto}
 dl,.years{display:block}dd{margin-bottom:1rem}
 .portrait{float:none;max-width:100%;margin-left:0}
}
@media screen{.off{display:none}svg .off{display:none}.move.off{display:none}.pick[hidden]{display:none}}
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
 // Keep the same reading order in the document and keyboard navigation.
 document.querySelector('nav').setAttribute('aria-label',W.sections||'Book sections');
 all('.opening > h3:first-child',function(h){h.setAttribute('aria-level','2')});
 all('.scroll',function(b){b.tabIndex=0});
 all('a.cover[data-bg]',function(a){
  var title=a.parentNode.querySelector('h3');
  if(title){a.tabIndex=0;a.removeAttribute('aria-hidden');a.setAttribute('aria-label',title.textContent)}
 });
 all('img, a.portrait',function(i){
  var attr=i.tagName==='IMG'?'alt':'aria-label',name=(i.getAttribute(attr)||'').trim();
  if(!name||/[.](jpe?g|png|webp|gif|avif|tiff?|bmp|heic|svg|pdf)$/i.test(name))
   i.setAttribute(attr,W.picture||'Picture without a description');
  if(attr==='alt'&&!i.closest('a,button'))i.tabIndex=0;
 });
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
 function pauseMap(){
  if(clock===undefined)return;
  clearInterval(clock);clock=undefined;play.textContent=W.play||'Play'
 }
 if(mover){mover.closest('.tools').hidden=false;mover.onchange=moves;if(until){
  until.oninput=function(){pauseMap();moves()};
  play.onclick=function(){
   if(clock!==undefined){pauseMap();return}
   if(until.value===until.max)until.value=until.min;
   moves();play.textContent=W.pause||'Pause';
   clock=setInterval(function(){until.value=+until.value+1;moves();if(until.value===until.max)pauseMap()},90)
  }
 }}
 // A document opens over the page, so that the reader does not lose the place.
 var paper=byId('paper');paper.setAttribute('aria-label',W.document||'Document');
 function open(id,from){var a=document.querySelector('article[data-doc="'+CSS.escape(id)+'"]');if(!a||!paper.showModal)return false;
  var c=a.cloneNode(true),s=paper.querySelector('.sheet'),li=from&&from.closest('li[data-claim]');all('[id]',function(e){e.removeAttribute('id')},c);s.textContent='';s.appendChild(c);
  paper.querySelector('.asked').textContent=li?li.dataset.claim:'';if(!paper.open)paper.showModal();paper.scrollTop=0;return true}
 document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href]');if(e.target===paper)paper.close();if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return;
  var h=a.getAttribute('href');if(h.indexOf('#d-')===0){if(open(decodeURIComponent(h.slice(3)),a))e.preventDefault()}else if(h.charAt(0)==='#'){if(paper.open)paper.close();if(h===location.hash)show()}});
 function show(){var id='';try{id=decodeURIComponent(location.hash.slice(1))}catch(e){}
  if(paper.open)paper.close();var t=id&&byId(id),s=t&&t.closest('section')||byId('contents');
  if(s.id!=='map')pauseMap();
  document.body.classList.toggle('inside',s.id!=='contents');all('section',function(x){x.classList.toggle('on',x===s)});
  // Some tabs lead to a heading inside a page. Document links lead deeper.
  var current=s.id;
  all('nav a',function(a){if(a.getAttribute('href')==='#'+id)current=id});
  all('nav a',function(a){
   var active=a.getAttribute('href')==='#'+current;
   a.classList.toggle('on',active);
   if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')
  });
  // A wide drawing on a narrow screen opens at its middle, not at its empty edge.
  all('.scroll',function(b){if(!b.dataset.seen&&b.clientWidth&&b.scrollWidth>b.clientWidth){b.dataset.seen=1;b.scrollLeft=(b.scrollWidth-b.clientWidth)/2}});
  if(id){var target=t||s;if(target.tabIndex<0)target.tabIndex=-1;target.focus({preventScroll:true})}
  if(t&&t!==s)t.scrollIntoView();else if(id)scrollTo(0,0)}
 document.body.classList.add('paged');document.querySelector('.reader').hidden=false;who.onchange=gen.onchange=reader;window.onhashchange=show;show();reader()})();
"""
