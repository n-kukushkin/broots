# Writing the family book

For an AI agent that has a record of a family and is asked for a story, a chapter or a book. Examples are from an invented family; the whole book made of them is at https://n-kukushkin.github.io/broots/demo/. How to write a chapter for the program is in section 15.

A chapter is a text that stands on its own and may be about any number of people, papers and places. A page about a person says what is known. A chapter makes somebody read on. Not every person needs a chapter.

## Book language

Use the language of the conversation unless the person names another language for the reader.
Do not infer it from a surname, archive, operating system or the language of this guide.
Write the title, chapter headings, captions, explanations and prose in that language.
Keep original names and quotations intact. Give a translation beside each quotation when needed.
For an existing book in another language, work on a separate edition. Never overwrite the family record.

For a non-English edition, run `python3 run.py book --label-template` yourself.
Use the result to make a local UTF-8 file such as `labels-fr.json`. Set `lang` to the language
tag and `dir` to `ltr` or `rtl`. Translate every value under `words`, including nested lists,
chapter kinds, warnings, accessibility labels and relationship phrases. Keep keys, empty braces
and trailing spaces before names or counts. Use plain text without double quotes, angle brackets
or ampersands. Do not put family data in labels. Reuse a checked file for the same language.
Give each private edition its own file, for example `--include-living --out private-fr.html`.
A private build can replace only a book already marked private by this version or later.
For older private books, choose a new filename on the first rebuild.

Build with `python3 run.py book --labels labels-fr.json --out book-fr.html` using the actual language.
Pass the same labels on every rebuild, including the examples below. Use a different output
file for each language. The program refuses to replace a book in another language.
If a label is missing, repair it from the current template. Never silently switch to English.
Check the rendered contents, a person, a source, a chart and the privacy warnings in the reader's language.
The program formats the text you supply. It cannot translate the record for you.

## 1. Before you write

Read the papers themselves, not only the record. Copy out word for word whatever catches you: an odd word, an object, a crossed-out line, a repetition, two papers that disagree, the entry above and the entry below.

Then write a plan of one page and show it if the person wants to choose.

| Line of the plan | Question |
|---|---|
| Movement | What is different at the end, and through what? One sentence. |
| Leading detail | Which thing or word appears early, returns, and means more the second time? |
| Hero | Whose question is it? Not always the ancestor: it may be the one who searched, or the one who was forgotten. |
| Opening | A line, a thing, a place or a question that a stranger understands. |
| Turns | Each with its source. |
| Ending | A thing, a gesture or a word the reader has already seen. |
| Left out | True, but not needed. |
| Not known | And who or what could tell. |
| Unlike its neighbours | How is this chapter built differently from the ones before and after it? |

No movement means no story. Then it is a page about a person, a caption or a research note, and that is an honest result. Say so.

**Finding the move.** Look for a wrong belief that the family held for years; two lives that run side by side; a paper that answers another question than the one it was asked; a thing that changed hands; a decision with a date; an absence with a shape. "She was born, she married, she died" is not a move.

**Test it against collapse.** If one unproven link broke tomorrow, would the story still stand? If not, tell it as an investigation, or wait.

## 2. The opening and the end

Begin inside something: "There was a ship in the family, and she was called the Katarin." Do not begin with a birth, an era, a method or "our family has a long history". Use at most one name in the first two sentences.

End on something the reader can see. After it, explain nothing. Do not add a moral, a legacy or thanks to the ancestors. If the last paragraph can be cut without loss, cut it, and look at the one before.

A strong ending is usually prepared in the first third.

## 3. A document inside a scene

- Quote short and exactly. Three words of a clerk are better than ten lines. Leave the whole paper to its own page.
- Say who wrote it and what for. A clerk of a ship counted passengers, a priest wanted to know whom he was marrying. That explains what they left out.
- Look at the neighbours on the page. A dash in a column can be a scene.
- Put the link on the words that rest on the paper: `[since 1908](S-8)`. Do not bend the sentence to make room for it.
- Give the call number to the source page, not to the story.
- Print a word as it is written. If a line is crossed out, say so; the reason is usually unknown, and that is also said.
- A photograph has three dates: when it was taken, what the caption claims, and the time your story is about. Check the caption against ages and places. Never write that people who face each other in a layout knew each other.

## 4. What you must not invent

Feelings, thoughts, talk, weather, gestures, motives, looks, the route between two known points, the reason for a gap. Also these, which are easier to miss:

- **Hints by order.** Two true sentences side by side can state a false cause.
- **Only, always, never, first, nobody.** Each is a claim about every paper in the world.
- **The general as the personal.** "People in this county grew wheat" does not mean that he did.
- **A blank as an act.** An empty column does not mean he refused to answer.
- **A made-up face.** No invented portraits of real people, no colour or movement added to old photographs without a plain label.

You may describe what is in a picture or a paper. You may ask. You may put two facts next to each other when you would defend the connection aloud.

Historical background needs a page you opened. Three sentences are enough, and only if a word or an act cannot be understood without them. Prefer a box: `::: history`.

## 5. Gaps and uncertainty

| What you have | How it sounds |
|---|---|
| A paper, person identified | Said plainly, without "according to" |
| First-hand memory | Said plainly, with the teller's name when the voice matters |
| A family tale about people the teller never met | "The son told it like this" |
| A conclusion from several papers | One sentence on what it follows from |
| A guess | Both possibilities, and what would decide |
| Nothing | "We do not know", once |

Say a doubt once, where it matters. Keep a gap in the story only if it works there. Test: remove the sentence. If the story is poorer, put it back. If not, move it to the block "What we are still looking for" at the end. Never hide in a note that a scene stands on a guess: rebuild the scene.

**The solution of a mystery must not be surer than the note that explains it.** Let a person of the story be certain ("It was never a ship", Nora wrote) and let the book say how certain it is ("We write *possibly*"). The reader gets the moment and the truth. Look at every sentence after the discovery: each plain "it was" needs the same proof as a fact, and the record must not carry the solution as a proven line.

A mistake in a paper is not an event in a life. A wrong day or a misspelt name belongs to the source page, unless it changed what happened to the person, or is what the story is about.

## 6. Voices and contradictions

- When two people remember differently, print both, each with a name and a year. Do not appoint a winner.
- When a tale and a paper differ, keep the tale as a tale. Ask what each could know.
- When two copies of one paper differ, open the image. Do not vote.
- Ask a relative the question first and show the paper afterwards. Otherwise you get the paper back.
- A correction from the family is a source. Record who said it and when.
- Do not judge those who left, gave away, informed or kept silent. Say what the paper says and whose word it is. A person suspected by the family is not guilty on that account.
- Coincidences in time have three degrees: *in the same years in the same place*, *could have met*, *met*. The last needs a witness.

## 7. The version for children

Write it again; do not shorten. The facts and the outcome stay. The centre may move to a thing, an animal, a journey, a riddle. Choose one age, and 200 to 500 words. Two or three names. Explain kinship from the child's side. Say hard things simply and truly: "Soldiers took the house." Leave out what a child should hear from a parent first, and tell the parent that you left it out. End with something to do or to ask. Head it `- version of: SLUG`.

## 8. Other kinds of chapter

**A thing.** Follow it from hand to hand. Its story is in what was not done with it, too. Give every owner one trait and one date. Say where the chain is broken.

**A photograph.** Describe before you name. Who stands apart, who holds what, what is on the back? Then who, when, where, and how we know. One unknown face is a good question to end on.

**A place.** Not a history of the town. One year, one street or yard, those of the family who were there, and what stands there now if you know it.

**A couple.** Two lives with their own weight before they meet. Do not let one be the background of the other.

**A journey.** What each paper knows about it and what it does not. Include the one who travelled without a paper.

**A theme.** One question put to several generations. Drop those who do not answer.

**Generations.** The same age, trade or decision in parent, child and grandchild. Three points are not yet a family trait.

**A day in history.** Where each of the family was on that day, by a paper. Leave out those for whom there is none.

**An investigation.** Tell the thinking in its true order: the first idea, why it was attractive, what broke it, the dead end, what is left. An open end is allowed; say what would close it.

**Someone nearly forgotten.** All that remains may be a line. Then the chapter is half a page long. Do not pad it.

## 9. Thirty-six places to look for a story

Use this as a net for ideas and a test for gaps, never as a table of contents. Mark each: *told*, *partly told*, *told in another book*, *there is material*, *no document*. Several will stay empty, and that is a finding.

1. **Where from:** origins; surnames; first names; geography; places that vanished.
2. **Who they were:** nationalities; languages; religion; estates and classes; wealth and poverty.
3. **What they did:** trades; schooling; money; talents.
4. **At home:** childhood; love; marriages; the women of the family; children; the house; food; clothes.
5. **What came over them:** war; persecution; migration; turns of history; health; long lives.
6. **What was passed on:** family character; legends; secrets; heirlooms; inheritance.
7. **What nearly slipped away:** forgotten relatives; lives cut short or not lived; crossings of paths.

Secrets, health, adoption, crime and violence: ask the person who runs the project before you write, even about the dead.

For each field ask three things. Is there a paper with a person in it, not only an era? Does something change? Who alive could add a sentence? What only relatives can tell, put on the list of questions, and let the family choose the time.

## 10. The book

**What is in it.** An opening of a few sentences: whose book, what holds it together. Chapters. Pages of people and papers. Tree, fan, map, chronology and figures, which support the chapters and do not replace them. What is still open. Room to write, if older relatives will read it on paper.

**The order.** Begin with the strongest chapter, not the oldest ancestor. Follow a long one with a short one, a loss with something that has air. Do not put two investigations side by side. Each chapter must be readable first. If two tell the same event, tell it in one and link from the other.

**Links.** Two or three from each chapter, each with its reason: the same day elsewhere; what became of her children; the next line of the same page. "See also" is not a reason.

**Completeness.** Make the table from the real contents, not from memory. Count people, not lines. An empty section is worse than a missing one.

**A new edition.** Leave the finished book alone and collect finds for the next one, each with the chapter it touches. Correct at once only what is false or would hurt, for example a death since the book was made. Keep the old version.

## 11. A book for one reader

Ask one thing: who is it for? The rest is mostly in the record.

- What is this person to the people in the book, by the tree and not by guess? Which side is not their family?
- Whom did they know? Whom have they lost lately? Read every sentence about that person again: tense, dates, the invitation "ask him".
- Paper or telephone, eyesight, patience, language.
- What did they ask for? That comes first.
- What should they not learn from a book?

Choose chapters and their order anew; do not copy the texts. The words of kinship are the reader's. Put someone who matters to them on the cover. Say in one line what is missing and why. The owner of the project sees the book first and decides who gets it.

## 12. Checks

**The sentence.** How do we know? "It is more logical" and "it sounds better" mean that the sentence goes. Then: who is "he"? Could a clerk's word replace mine? Is an adjective doing the work of a fact?

**The chapter.** Compare every name, date, age, number, quotation and kinship with its source, one by one, after the text is finished. Calculate ages. Check each "only" and "never". Then ask:
1. Would someone who does not know the family read to the end?
2. Can I say in one sentence what changed?
3. Is the best detail in a story or buried in a box?
4. Does it work printed, with nothing pressed?
5. Is a living person named, shown or recognisable?
6. Is it built like the chapter before it?

**The book.** Every link opens. Every picture has a caption that says what it shows and whether it shows the people of the story or only their time. A name is spelt one way in the text and as written in the quotations. Read it once aloud, all of it.

When you change a fact, look for every chapter that used it.

## 13. What to avoid

- One successful form applied to every chapter. A form that suited one story is a device, not a rule.
- Fate, roots, harsh times, "little did she know", "a testament to".
- Telling the reader what to feel, or explaining a strong line in the next.
- Three qualifications in one sentence. A story that argues with itself.
- The research told instead of the life, when the research changed nothing.
- More than three new names on a page; two people of one first name without a difference.
- A block because the program has it. Use `reveal` when the story has left a real question, `compare` when two papers say something only together, `map` when distance matters, `lives` when it matters who was alive.
- Filling. If there are 300 words, write 300.

## 14. Working with the family

Show one finished chapter before you write ten. Ask what is wrong, what is missing and what should not be there. Change the text, not the person's memory. Keep every edition they liked. When they say "why is this here?", the answer is usually to remove it.

## 15. How the program takes a chapter

Each chapter is one file in `stories/`. The file name (letters, digits, hyphens) is its address. `python3 run.py book --title "..."` builds `book.html` from `family.md` and everything in `stories/`; `python3 run.py check` names what a chapter points to and is not there.

```markdown
# The Ship Called Katarin
- kind: story
- part: Three who crossed
- order: 1
- people: P-10, P-11
- families: Halloran; Lindqvist
- places: Buenos Aires; Rosario
- sources: S-8, S-16
- chapters: last-residence (how three strangers came to the same port)
- years: 1908-2011
- lead: One sentence that makes somebody want to read on.
- picture: S-33
- event: 1915-09-11 | Patrick and Karin marry | Buenos Aires
---
There was a ship in the family ... [Patrick](P-10) ... [the marriage](S-8) ... [the search](chapter:with-a-son-luigi)

![What the picture shows](S-21)

> The words of a source.

::: history A heading of your own
What the reader needs to know about the time.
:::
```

- Only the title, `kind` and the line `---` are needed. Without `kind` the file stays out of the book: that is how you keep a draft.
- `kind`: story, biography, couple, generations, family line, event, place, investigation, forgotten, crossing paths, photograph, heirloom, theme, history, children, research note, open question, or a word of your own in the person's language.
- `part` and `order` arrange the contents; the first chapter stands large at the top. `event` puts a line into the timeline; use it once for each event.
- Everybody and everything that the text links to belongs to the chapter by itself. Their pages then lead back to it.
- `version of: FILE-NAME` joins the version for children to its story.
- `mistakes: Ancona` lets an investigation name an old mistake that `check` would report.
- Blocks: `history`, `research` (how we know), `question` (what we are still looking for), `reveal` (a question; the answer opens at a touch and is printed open). Drawn from the record, in one line and without an end: `::: compare S-2 S-4`, `::: map P-10 P-11`, `::: lives P-10 P-11`, `::: tree P-1 P-2 P-3`.
- A web page about a time or a trade is a source of the kind `background`; it needs no people. A saw or a ring is `object`. Neither proves a parent link.
- `stories/opening.md` is the first page, a few sentences without a head. `stories/P-2.md` is a short text on the page of that person.
- For one reader: `python3 run.py book --title "..." --for P-1 --as grandchild --chapters the-saw,the-road --out for-anna.html`. The chapters come in the order you name.
- A chapter that names or links a living person is left out as a whole, with its version for children. So is one with a line at the top that the program cannot read, or with a person number that is not in the book: read the notes that `book` prints. The program does not know a first name alone, a description or a face: read the book before anybody gets it.
