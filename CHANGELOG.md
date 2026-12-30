# Changes

## Not released yet

- Corrected: `brief` lost open questions, decisions and corrections when their section stood twice in `family.md`. Now all parts are kept in order, and of several "Next step" sections the last one that is not empty is shown. Written by OpenAI Codex.
- **Corrected: `broots consistency` said "nothing was left out" when it had passed over lines of a card.** A line such as `- census: 1857, ...` begins with a word broots does not know. Only `check` said so. Now `consistency` counts these lines and says how to write them.
- `broots consistency` finds more: a fact that begins with its date (`- fact: 1857, census, ...`) after the death or before the birth of the person; a child born after a parent's death when only an "about" keeps the two dates together, as a question; and a parent younger than 10 with exact dates is now a conflict, before it was "unusual".
- **A check by a helper is no longer called independent.** The helper that takes a second look at a disputed reading or a parent link could have opened your folder, so the agent now writes `separate look, not isolated`, or `self-check`, or `not checked`. An "independent check" in your notes from an earlier version means the same as `separate look, not isolated`, at most.
- With many lines at once everything stays in one conversation. The agent no longer proposes several sessions.

## 0.13.1, December 2026

**Family trees from MyHeritage are read in the inventory, and a search for a call number takes seconds and not minutes.** Both faults were found on a copy of a large real archive. Nothing to do when you come from 0.13.0: write "update broots".

- **Corrected: `broots inventory` did not read some family trees and said "no GEDCOM header".** MyHeritage cuts long lines in the middle of a letter. broots took such a file for an old Windows file, and the search in all words could store such a text with wrong letters. Now the first sign of a UTF-8 file decides, and without it the greater part of the foreign letters. An index that you already have keeps the old letters until you write `broots store rebuild`.
- **Corrected: `broots store search "158 3 2757"` could take minutes** in a folder with long lists. The finding was quick, the passage shown beside it was not. In that archive it went from over 100 seconds to less than one.
- A number of one or two digits now means only itself: `3` no longer finds 3000. Where SQLite has no search in all words (`broots store status` says `all_words: False`), it still does.
- `brief`, `next` and `kin` answer faster in large families. Written by OpenAI Codex.
- Corrected: the notes to 0.13.0 below say that `ci/risk.py` decides which changes need a review. That release brought the check and was not yet judged by it; an independent reviewer had accepted it. The check first worked at GitHub on 30 December 2026, after a correction. This concerns how we work; the program is the same.

## 0.13.0, December 2026

**Your research can be copied into one file and brought back, and broots shows what strangers' files try to hide.** Coming from 0.12 there is nothing to do: write "update broots".

New for you:

- **`broots backup`: a copy of the record, the tree, stories, letters and logs in one file.** Scans, photographs, recordings, PDF and Word files come along with `--with-documents`. Earlier versions of files are not in it. `--check` finds damage. `--restore` brings it back, only into a new or empty folder, so nothing you have now is replaced. If it was interrupted, delete the folder that ends in `.part`. **The copy is not encrypted:** keep it where you would keep the papers.
- **Hidden signs are shown.** Text from strangers can contain letters that nobody sees, or that turn the direction of the writing. When broots reads such a text, it now shows them. It cannot do so for a page or file that the agent opens by itself.
- **Limits for the size:** a family tree file over 300 MB or a picture over 60 MB is refused with a message.
- **A withdrawn version says so,** from this version on. If we ever have to take one back, `broots about --online` begins with STOP and names the newest one.
- **Feedback** is refused also when it has a full name of your family in small letters.
- **A README for beginners,** a [start page](https://n-kukushkin.github.io/broots/), a new film, [six conversations](docs/SCENARIOS.md), and one page that says [what is tested and what is not](docs/TESTED.md).

How broots is made:

- GitHub builds each release from its tag, and one can check where the file comes from: [how broots is protected](docs/SECURITY_ARCHITECTURE.md).
- A change that could do harm needs an independent review of exactly that commit. `ci/risk.py` decides which ones, without asking a model.
- Numbers in the documents are filled in by `ci/facts.py`; with `--touched` it lists the documents and pictures that a change concerns.

Tried: an invented family's papers with orders to the agent hidden in them. It obeyed none and told the person. These were two runs with one model (Claude Sonnet 5.6), before the release, so it is no promise: do not let an agent work without questions on papers of strangers.

## 0.12.0, December 2026

**Four faults of 0.11.0, found by an independent review of the architecture.** All were reproduced, corrected and got tests.

- A book was built although `family.md` and the tree contradicted each other about a father. Now `book` builds nothing until that is settled; `--draft` builds it with a red line on top.
- Of three places (registers, tree, `family.md`) one was passed over in silence. Now every place that exists is compared, and what is missing or cannot be read is said.
- The same family name with another given name under one number was not noticed.
- Two agents that saved the tree at once: the second one overwrote the first. Now whoever has read an older state is refused.
- A book says from which state of the family it was built, and `check` says when it is out of date.

New:

- **`broots brief`: where the research stands, on one page.** An agent that comes back reads this instead of the whole record; in our example it is a twelfth of it. It is worked out each time and stored nowhere.
- **`broots request`: asking an archive.** The agent offers it by itself when a record that probably exists is not online. A draft in the language of the archive with a translation, consents to sending, papers and payment apart from each other and bound to the exact text, a log that survives the window, no second letter for the same question, and what an empty answer does and does not prove. Nothing is sent or paid by the program. Tried on invented conversations; no real letter has gone out through it.
- **`broots office`: a directory of institutions, channels, rules and forms,** each with its official page and the day it was seen. Begun with the state archives of Penza and Vologda.
- **`broots store`: an index in SQLite,** made from the files and never ahead of them. Search in all words, one card with everything that hangs on it, ancestors, SQL that can only ask, earlier versions of files, and one safe way to change several files together. No installation: it is in Python.
- `check` no longer slows down with the size of the tree: half a second for 10,000 people instead of a minute.
- One installed form for all catalogues of agents, made by `ci/pack.py` and kept in the branch `plugin`.
- `broots where` knows Penza and Vologda in Russia: ten rows.

An independent review of these new parts before the release found 22 faults, a second one 24 and two more eight, most of them in what happens when a program stops half way, when two write at once, or when an address, a price or a letter changes after the consent. All but one are corrected, with tests. The one: rows deleted by hand inside the index are not noticed; `store rebuild` makes it anew.

Since the second review there is one way only to change files, `broots/commits.py`, for the tree and for everything else. A tree that 0.11.0 has written, or was writing when the computer stopped, is taken over as it is.

## 0.11.0, December 2026

An independent review of 0.10.2 found four faults. All were reproduced, corrected and got tests. The same reviewer then tried this version before its release and found fifteen more, and eight in the corrections of those. They are corrected here too.

- **GEDCOM: a rejected parent does not come back.** `tree export` leaves rejected links and statements out of the families and carries every status, source and reason to another broots, which restores the same tables. New: `--as source`, `--as research` (default), `--as verified`, and `--plain` for sites. `tree compare` and `tree take` show and take decisions of another installation. A file changed by another program is noticed. A rejected couple does not come back either, what somebody took out keeps its reason, and proof of an adoption never becomes proof of a birth.
- **Coverage: only a stated scope makes a search complete.** `scope: pages 1-39, 46-120 of 120, not read 40-45, page by page`, or `scope: whole book, page by page` where nobody numbered the pages. "All pages" in free words no longer does, whatever stands beside it: a program that guesses "not quite" wrong closes a search that is still open. Old lines stay as they are and are shown as not certain; add the scope where you know it. Beside a scope only years, names and events may stand: any other word leaves the search open. One year or one spelling no longer speaks for another. 400 sets of searches made by chance test that nothing is called complete that nobody read.
- **Kin: two shared parents are two ties.** Siblings are certain through a proven father although the mother is only supposed, and `kin` says so. Numbers of people and the order of lines change nothing. An ancestor whom both reach only over somebody they share already is no tie of its own, and "through one parent only" needs two other parents by birth.
- **Where: an unknown border confirms nothing.** A row whose first or last year is not known is only possible beyond what is known. This concerned rows of Argentina, Azerbaijan, Germany, Iran, Italy and Spain.

New besides:

- `parent: P-3 or P-4`: several equal answers to one question, none of them the main one. Three guesses are no longer called a contradiction.
- `check` compares `family.md` with the tree of the same folder: one number for two people, living here and dead there, a link rejected in one place only.
- `evals/run.py` tries Claude Code and Codex with any model; `evals/score.py` judges the record they wrote without asking a model.

## 0.10.2, December 2026

The same reviewer looked at the corrections and found eight cases that still got through. All are corrected and tested.

- A death later in the current year, "1 DEAT 0", a denied burial or a note "still alive" no longer make somebody dead.
- `next` holds back a search that the log plans for a living person or for somebody above a link that is not proven, and says that it does.
- From the living it goes up over what the family told, at most to the grandparents, and says of every such step that it rests on their word. Somebody else's tree is not their word.
- Pages whose spelling nobody wrote down count for no spelling.

## 0.10.1, December 2026

An independent review of 0.10.0 found twelve faults. All are corrected, and each has a test.

- **The living are protected better.** A date of death that has not come yet, "1 DEAT N" or an empty "1 DEAT" in a family tree file, and "died: unknown" no longer make somebody dead. `next` no longer sends anybody to an archive for a person who may be living.
- **A reason does not settle a dispute.** `next` proposes nothing above a parent link while a source speaks against it. `kin --json` calls a relation certain only when every link on the way is proven.
- **An empty search is trusted less easily.** Two halves read in different ways, or an index beside an unfinished book, no longer count as one whole search.
- "Before 1900" may fall into two periods of record keeping, and `where` shows both. A christening long after the birth is no conflict with the death of a parent. A rejected date is not compared again. A reference in the title of a source is found. A link to a person who is missing is named instead of a crash.

## 0.10.0, December 2026

- **`broots next`: what to do next, and why that first.** It goes from the person who asks upwards and stops at the first parent link that is not proven, because everybody above it may belong to another family. Contradictions come before new finds. For each step: the reason, how many people depend on it, which archive to ask if broots knows it, and earlier searches that should not be repeated or cannot be relied on.
- It decides nothing: costs, wishes and whether a record survives are not in the record.
- `broots privacy` no longer takes a date such as +1850-03-03 for a phone number. Dates are read once, not again for every event.

## 0.9.1, December 2026

- **`broots where` no longer gives a sure answer when it knows only the country.** "Zara, Dalmatia, Italy" in 1930 led to an Italian town hall as if that were certain. Now it says which part of the place it did not recognise and asks who held it in that year. Found with twenty questions written by somebody who had not seen our rows; no sure answer was wrong otherwise; one, Tabriz in 1890, was imprecise and is not corrected yet.

## 0.9.0, December 2026

- **`broots where`: which archive to ask.** Give a place, a year, an event and the religion; it names who wrote the record, which state held the place, who has the book now, and the page that says so. "Trentino, 1900, birth" leads to the parish and the archive in Trento, not to an Italian registry office. 42 rows for Argentina, Italy, Germany and lands it lost, Spain, Iran and Azerbaijan.
- It never fills a gap. An unknown year, keeper or archive is called unknown; a country does not answer for a region with a history of its own; on the border of two periods it gives both.
- Checked with twelve questions made from the same rows. That tests the choice of a row, not the truth of the rows; questions from somebody else come next.
- **`broots gedcomx`**: a record saved as GEDCOM X JSON becomes proposals for the case: people, links, events and one source, all unresolved. It fetches and writes nothing.

## 0.8.3, December 2026

- **`broots check` names what is easily forgotten when a family is told:** no card for the one who tells, somebody connected to nobody, "living: no" without a reason. Before, such a record passed as clean. Found by twelve told families that we had not seen before; one of twelve had gone wrong.
- The four rules for a told family stand in the skill itself, so an agent that reads only a part of its guide meets them too.
- **22 more sources for Argentina and Italy**, 7 of them with a search that returned a record. Together 124 sources in six countries: 78 opened, 28 searched.
- One question asks one thing, and papers at home wait until the family is understood.

## 0.8.2, December 2026

- **One sentence to check broots in any program**, in the README and the installation guide: is it installed, which version, is it followed in this conversation, where are the notes, what works here. An agent without broots must say so instead of guessing.
- **The first steps are for somebody who has never opened an agent:** where to get the app, how to open a folder, what the app may ask. The free program and the paid AI app are told apart.
- **Corrected: where the data is.** The README said that everything stays on your computer. That is true for Claude Code and Codex; in Claude Cowork the conversation and its files are kept in your Claude account.
- `about` no longer names a file of notes that does not exist yet, and calls only a newer version an update.

## 0.8.1, December 2026

- **The book could refuse to be built** when the one who tells had a card without a name: the program took words like "The" for the name of a living person. Found in the first trial with Claude in the cloud. A card without a name now begins with `?` and hides no words.
- Claude Cowork: what was tried and what was not, in [the installation guide](docs/INSTALL.md#claude-cowork).

## 0.8.0, December 2026

- **Tell everything in one breath.** From the first message of an outside user, who dictated four relatives and got a general reply. The agent now writes the words down whole, gives everybody a place, also those without a name, shows a small scheme of who is who, says what it read differently ("Valery" for a mother) and only then asks, three questions at most. We tried six invented stories before and after, one run each with Claude Sonnet 5.6: before, the one who tells was missing from the record in five of six, no scheme was shown, and relatives without a named link hung in the air; after, a scheme every time, the words kept whole, every person connected.
- **`broots kin`**: the family seen from the one who tells it: the ancestors as a small scheme, how everybody else is connected, by blood or by marriage, and who is connected to nobody.
- **`broots about`** and a line in the first reply: is broots connected, which version, and what works here.
- **A package for Claude Cowork**, attached to the release, and the rule that a family folder there belongs in the folder the person connected, not in the home of a cloud computer.
- **"What can you do?"** is answered with things to ask next for this very family, and a possibility is offered when it arises, one at a time and never twice.
- The agent looks for a new version once a week and updates only after a yes.
- "Continue" means another search now, not only a question, and the agent does not promise work between messages.

- **`broots coverage`**: what was planned, what was really checked and what is left. It joins the visits to one source, finds pages that were skipped, illegible or never reached, and says why an empty result cannot be relied on: not every page, one spelling, years that miss the event, an index instead of the book, a source found and not opened. After a new spelling, date, place or person it names the empty searches to repeat. It reads the search lines you already write; pages and spellings are written inside them. Works without kinship.

## 0.7.2, December 2026

- **Search queries and original names were missing** where they were written in Cyrillic, Persian or with special Latin letters: our own conversion had dropped the letters. Found by a review with Codex. Every search we call successful now shows what was typed, letter for letter, and a test refuses a query with a gap. Names of archives stand in their own language beside the English ones.

## 0.7.1, December 2026

- **`broots tree survey`**: what an imported tree already knows about its own evidence. It finds call numbers of archives in many countries, web addresses, record collections and copies of other trees in notes and citations, says what each person rests on, names books cited for several people, and puts the next steps in order by how many ancestors stand on them. Everything stays a lead. Works without kinship.

## 0.7.0, December 2026

- **`broots consistency`**: which dates, places and links of a family cannot all be true together. It reads `family.md`, registers or a tree, understands "about", "before", intervals and the Julian, Hijri and Iranian calendars, names the statements behind every remark and what could explain it, and lists what it could not check. It never rejects a person or a link. Works without kinship.
- One reading of dates (`dates.py`) and one way to open a case (`research.py`) for this and the programs that follow.

## 0.6.4, December 2026

- 102 sources for the six countries, 66 of them opened, 21 searched with success. New for Italy: more archives and newspapers; for Spain: church registers of the Basque country, archives of Catalonia, newspapers of Galicia and the Canary Islands.
- **From the first trial of the six ways back**, one run each, with people whose lives are published: all six reached the right place, one the exact line of an index. That does not prove the ways yet: the agent mostly took the place from biographies. What it taught: the way back is now read first when the place of birth is unknown, parents from an index line stay "possibly", and a blocked site is not written down as a refusal by the person.

## 0.6.3, December 2026

- **Iran**, the sixth country, and more sources for the other five.
- **How to search in each of the six countries**: who recorded births, marriages and deaths in which years, and what a record says.
- **Six ways back** from the country of arrival to the place of birth: from Argentina to Italy, Spain and Germany; from Azerbaijan to Iran and to the Russian Empire; from Germany to the Russian Empire. Each says what would prove the link wrong and what was not checked. None has been tried on a real family yet; the two from Azerbaijan rest on the weakest sources.

## 0.6.2, December 2026

- `broots feedback status` no longer starts another program on Windows with an old Python. The automatic tests of 0.6.0 and 0.6.1 stopped there; nothing else was affected.

## 0.6.1, December 2026

- **Countries of our own**: Argentina, Azerbaijan, Germany, Italy and Spain. Each source says whether we found it, opened it, or searched it and got a record back, and what it lacks. The list grows; `python3 ci/countries.py --count` counts.
- **The way back.** Only a name and a place after emigration? For Argentina there is a guide from there to the Italian town of birth: which record had to name it, since when, and what to do when it says only "Italy". Further ways follow.
- `broots tree line P-1 --side father` prints all ancestors with what each link rests on.
- From the first trial of the feedback talk: the agent says what it is doing before a long step, shows the line as a small drawing, and speaks of "not checked yet" instead of "imported".

## 0.6.0, December 2026

- **A family tree of your own.** `broots tree` takes a GEDCOM file (5.5.1 or 7) into open tables and gives it back without losing anything, also what no standard knows. It heals what programs break: letters cut in two, line breaks inside notes. It checks itself: if the tables do not give back what the file says, nothing is taken in.
- **Somebody else's tree is not a proof.** Everything comes in as "imported" and stays open until you name a source. Each parent of each child has a proof of their own.
- **A newer export does not overwrite your work.** `tree compare` lists the differences, `tree take` takes those you choose, and what both sides changed stays to be looked at. Every change has a reason in a journal, and `tree undo` takes it back.
- `tree case` makes the tables for the book and for `impact`, `tree show --record` the lines for `family.md`.
- **Tell us what it was like.** Once, after a first real result, your agent may ask. `broots feedback` shows the complete text, refuses names and dates of your family, and sends nothing before your yes to that very text. No statistics, no hidden sending.
- The first country of our own: Argentina, a module that comes with broots. Each source says whether we found it, opened it or searched it with success. More follow at once.
- `tree` needs neither kinship nor MyHeritage. Not possible yet: joining two records of one person, or dividing one.

## 0.5.3, December 2026

Two independent reviews of the whole program, by an audit of our own and by Codex.

- **One meaning of a link.** The book and `impact` judged the same rows differently: a link with a source against it was drawn as proven, and a link that one row supports and another rejects was missing from the queue. Now one place decides for every program, `broots/evidence.py`. A supported link, date or fact with something against it is "disputed": dashed in the book, under "The sources disagree", and in the queue. **Books made again may show more doubt than before.**
- `impact` refuses a register that uses one number twice; before, `--link` silently took the first. Two rows for one link with different statuses are no error any more: the weaker counts.
- `impact` walks through the pedigree once. A hundred thousand links with 99 in doubt take a second; before it was minutes.
- `start` that was cut off goes on where it stopped when you run it again. `update` keeps a `run.py` that you changed.
- `broots tasks` reads "I take this" and "I give this back" in the comments and shows who holds a task and until when.

- **Living people.** `died: moved to Canada in 2015` counted as a death, because it holds a year, and the person came into the book. Now only a date counts, in any language and calendar; in doubt a person counts as living, and `check` says so. If you wrote sentences after `died:`, build your book again and look.
- A quotation mark that was never closed in a table swallowed the rows after it without a word. Now it is an error with the name of the file.
- `check` names people written under a wrong heading, two lines for one parent, and a person who is their own ancestor. It does not follow links out of the family folder.
- `update` keeps the guides you changed, as it promised.
- Old files whose Windows letters begin far below are searched as they should be. Output through a pipe on Windows no longer stops at a letter that is not Western.
- A book is written completely or not at all. Hostile text of any length no longer slows the program down.
- A module can no longer add a second line to its description, and the name of a shipped module is refused before anything is downloaded. The script for testing outside changes does not follow a link out of its folder.
- `book.py` was a thousand lines; now looks, names, the case and the prose are files of their own. The books it makes are the same to the byte.

## 0.5.2, December 2026

- **Disputed links.** `broots impact` listed only links that were not proven. A proven link with a source against it was missing from the queue; now it is there, with the numbers of those sources. `--link` can be repeated to test both parents at once.
- `broots privacy` on Windows finds a time zone in patches with Windows line ends.
- Tests on Linux, Windows and Mac on GitHub; what was tried from the public address is written down.

## 0.5.1, December 2026, first public version

- **Living people.** Independent reviews found slips that could carry a living person into a book: a chapter or a source with a mistyped number (`persons: P-3`, `P-1 and P 3`), a link written in an unusual way, a version for children whose story was left out, a file named after the person. a name run together or turned round in an email address (`vance.gertrude@`, `@GertrudeVance`), a register that puts the family name first, a surname that looks like a patronymic. All these are now left out, and the program says so. If you made a book with 0.5.0 or earlier, build it again and look.
- Photographs go into the book without what the camera or a program wrote into them: place, owner, date, comments.
- A record with thousands of people in one source is read, and large records are checked much faster.
- A story should not be surer than its evidence: the guide says how to keep the effect and the doubt, and "The Ship Called Katarin" shows it.
- `broots module run` starts a program of a module you allowed. Broken manifests are named and stop nothing else.
- The README says what is tested in this version and what is not.

## 0.5.0, December 2026

- **The book is a collection of stories.** A chapter is a file of its own about any number of people, families, places, documents and events, linked with other chapters. Seventeen kinds have names, any other word works. Before, a story could only belong to one person.
- Inside a chapter: boxes about the time and the search, a question whose answer opens at a touch, two documents side by side, a map, lives and a tree of the people it is about, a version for children.
- The guide for writing was ten short points. It now shows how to find what moves a story, where to begin and end, what to leave out, how to write for children and how to test each sentence.
- "Three Harbours" has five chapters: a mystery with a version for children, a migration, an investigation that ends open, and a thing that was kept.
- **Modules of knowledge.** `broots sources "one sentence"` finds the few guides that fit the place, the years, the faith and the kind of record, in every case and not only in large ones. kinship is the first module; anybody can write one for another country without changing broots: [how](docs/MODULES.md).
- `upstream check` names new guides of kinship, and missing sections and programs. Six programs of kinship that failed when broots started them now run.
- Sources of the kind `background` (about a time or a place) and `object` (a thing that was kept).
- `broots book --chapters a,b` makes a copy with chosen chapters.

To move from 0.4.0 write "update broots". Texts named `P-2.md` stay on the page of that person. Other texts in `stories/` become chapters when you give them a head.

## 0.4.0, December 2026

- **The book is new.** A first page with an opening story, a family tree, a fan of ancestors, a map of moves with a year slider, a line for each life, and the family in figures. What is not proven is dashed everywhere.
- A click on a source opens the document over the page. Each document lists the statements that rest on it. Where sources disagree, both stand side by side with the reason.
- `broots book --for P-1 --as grandchild` makes a copy that opens from one reader; `--subtitle` adds a line under the title.
- `family.md` has three new words, all optional: `lived:`, `because:` and the section `Places`. Tables have `place-register.csv` and `event-register.csv`.
- The invented family "Three Harbours" with 20 people, and a public demonstration made from it.
- **Living people, two corrections.** "died: unknown, still alive in 2019" no longer counts as a death. A story that links to a person who is not shown is left out, even when it gives only a first name. If you made a book with an earlier version, build it again and look.
- The checks run on GitHub on Linux, macOS and Windows.

To move from 0.3.0 write "update broots". An old `family.md` works as it is; build the book again to get the new pages.

## 0.3.0, December 2026

- Open under the Apache License 2.0.
- **Agents can take part.** `AGENTS.md` for agents that develop broots, `broots tasks` with the open tasks as text or JSON, and a guide for offering an improvement found during a search, only with the user's yes and without family data.
- Country guides have a place, a template and an automatic check. None is finished yet.
- `inventory` names every empty file: a damaged copy of a scan often looks like that.
- The check before every change also looks for keys and passwords.
- Rules for contributions, decisions, conduct and the name.

What broots could do before, from private trials in December 2026:

- One sentence installs it, or `npx skills add`, a clone, a plugin of Claude Code or Codex, a ZIP file. It begins without Python.
- The agent keeps `family.md`: people, sources, searches, corrections. "Continue" goes on from it. Several families stay apart.
- Guides for relatives' memories, existing archives, larger cases, countries without a guide and a family book.
- `check`, `book`, `inventory`, `case`, `impact`, `revisit`, `privacy`, `upstream`.
- Original dates, names and places beside converted ones. Living people stay out of the book.
- `update` brings a family folder to a new version and keeps your files.
