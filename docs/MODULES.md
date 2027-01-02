# Modules of knowledge

broots knows how to lead a family history. What an archive in Osaka keeps, how names changed in Tabriz or when civil registration began in Mendoza is knowledge of a place. It lives in **modules**: folders of plain text guides that anybody can write and publish. broots finds the right pages by itself, from one sentence of a beginner:

```text
$ python3 run.py sources "great-grandfather, Tambov province, Russian Empire, peasant, taken prisoner in 1915"
kinship: The former Russian Empire and the USSR. Because of: tambov
Read in this order, and stop when you know the next step:
  1. python3 run.py sources --open kinship references/ww1-search.md 1-142
     soldiers of the First World War: lists of losses, hospital and award cards [prisoner, 1915]
  2. python3 run.py sources --open kinship references/field-lessons.md 243-292
     databases of the wars: losses, awards, prisoners [prisoner, 1915]
  ...
From its catalogue of sources. These are places to look, not findings:
  145: A | State Archive of Tambov Oblast | ...
```

The agent runs this in every case, whatever its size, and prints only the lines named. The person sees none of it.

## The first module: kinship

[kinship](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) by Denis Shiryaev and contributors covers the former Russian Empire and the USSR. It is a separate project under the MIT License. We copy none of its guides: broots downloads one fixed version, compares it with a fingerprint and calls its own finder.

- `python3 -m broots module show kinship` prints every guide, the words that lead to it, and the files we do not use, with the reason.
- `python3 -m broots upstream check kinship --ref VERSION --run` tries a new version before anybody uses it. It names guides, sections, programs and options that are gone, **and guides that are new**, so that none stays unnoticed.

Improvements to these guides belong to kinship itself: send them there.

## Countries that come with broots

`broots/modules/COUNTRY/` is a module like any other and is used without a download. Its `sources.json` holds one entry for each source, `sources.md` is made from it by `python3 ci/countries.py`. Every source has a level, and the level is what counts:

| Level | Means |
|---|---|
| `searched` | A real search returned a record or an image. The entry says what was looked for and what came back |
| `opened` | The page of the source was opened and read; what it holds and asks for is confirmed. No search |
| `found` | Known from a link or a description. A lead for you, not a promise |

`python3 ci/countries.py --count` counts them. To correct or add a source, change `sources.json`, run the script and send both files. 

`holders.json` says who recorded what: one row is one place, one stretch of time and one keeper. `broots where` chooses among the rows.

| Field | Meaning |
|---|---|
| `names`, `except` | How people write the place, and names inside it that have a row of their own |
| `rank` | 0 a country, 1 a region, 2 a town. The narrowest row that fits wins |
| `from`, `to` | A year, month or day. Empty means "not known", never "always". The date of a law is not the day the office opened: say it in `not_known` |
| `held_by`, `keeper`, `where_now` | The state then, who wrote the book, who has it now: three separate answers, none worked out from another. Empty if no page says it |
| `caution` | The row is a warning, for example not to look in the archives of the other side of a border |
| `basis` | The pages that say so, and what they say. A row without one is refused |

`offices.json` says whom one can write to: `institutions`, their `channels`, `procedures` and `forms`. `broots office COUNTRY` shows them, `broots request` uses them.

| Rule | Why |
|---|---|
| `verified` only if you opened the official page and it says so for this channel and this kind of request | A page that answers proves nothing about a mail address on it |
| What nobody knows is `{"value": "unknown", "basis": ""}`, never left out and never guessed | The letter then asks for it |
| `checked` and `review_by` for every entry | After that day the address has to be opened again before a letter goes out |
| A new edition of a form is a new entry with `supersedes`; the old one stays. The file itself is not copied here, only its address and digest | An old draft must not go out on an old form. `broots office form ID --file DOWNLOADED` compares |
| `languages` are those the institution itself names; `language` is that of the country | Letters go out in the language of the archive |
| `holders.json` names institutions by their id in `institutions` | So a place and a year lead to an address |

Examples are of public people long dead or of common surnames, never of a family that is being researched.

## Write a module

You need no permission and no change in broots. An empty folder and three files are enough.

`LICENSE`, `japan.md` with what you know (`broots/guides/countries/TEMPLATE.md` is a good outline), and `broots-module.json`:

```json
{
  "format": 1,
  "name": "japan",
  "title": "Japan since 1872",
  "places": [["japan", "nihon"], ["osaka"], ["hiroshima"]],
  "guides": [
    {"file": "japan.md", "use": "household registers: who may ask, where, for which years", "base": true},
    {"file": "emigrants.md", "use": "people who left for Hawaii, Peru and Brazil", "topics": ["emigrat", "passenger", "peru", "brazil"], "years": [1868, 1941]},
    {"file": "names.md", "use": "reading names", "section": "Family names", "topics": ["surname", "spelling"]}
  ],
  "look_for_new": ["*.md"],
  "ignore": {"README.md": "about the module"}
}
```

**The module as a whole**

| Word | Meaning |
|---|---|
| `format`, `name`, `title` | `1`; small letters, digits and hyphens; what the module covers, in a few words. `about` and `languages` are optional |
| `places` | Needed. Countries, provinces and towns that the module knows. One list for one place, with its names in every language and script, the English one first |
| `guides` | Needed. See below |
| `unless` | `{"rome": ["georgia", "usa"]}`: not this place when the question also says that |
| `finder` | A program that searches a catalogue of the module: `program`, `args` with `{limit}`, `year`, `record`, `regions`, and `words` to translate the question into the language of the catalogue |
| `look_for_new`, `ignore` | Which files should be mentioned under `guides`, and those that need not be, with the reason |

**Each guide**

| Word | Meaning |
|---|---|
| `file`, `use` | Needed. The text, and one line that tells the agent what it is for |
| `places`, `topics`, `base` | At least one of them: open it for these places; when the question speaks of this record, event, faith, estate or trade; or for every question about the places of the module. Keep `base` guides few and short |
| `require_both` | Set to `true` for a regional specialty. At least one of the guide's places and one of its topics must match in the question, in either order. Any name in the same module place group counts unless that group is excluded by `unless`. Supply both lists and omit `base` and `anywhere`. By default either match is enough. |
| `years` | `[1868, 1941]`: not when all years of the question lie outside |
| `anywhere` | `true`: for its topics in any country |
| `section` | Only this section: the beginning of a heading of level 2 or 3 |
| `programs` | Programs that go with the guide |

How words are compared: capitals and accents do not count. A word of five letters or more also matches longer words that begin with it, so `emigrat` finds "emigrated", "emigration" and the Italian "emigrato", while `emigrants` finds only that word: choose the shortest stem that is still clear. A shorter word must be the whole word. Give the words of the languages your readers write in.

Try it:

```sh
python3 -m broots module check ./japan       # what is missing or misspelled
python3 -m broots module add ./japan         # use it from this folder while you write
python3 -m broots sources "grandmother from Hiroshima, emigrated to Peru in 1925"
python3 -m broots sources --open japan emigrants.md 1-40    # what the agent will read
python3 -m broots module show japan          # every guide and the words that lead to it
python3 -m broots module remove japan
```

In a family folder the same commands begin with `python3 run.py`. Try openings that should lead to you, and some that should not: a Rome in Georgia, a neighbour country.

Publish the folder as a git repository, with a license that lets others use it; `check` does not look for one. Others add a fixed version of it:

```sh
python3 -m broots module add https://github.com/YOU/broots-japan --ref v1.0.0
```

Tell us in [Discussions](https://github.com/n-kukushkin/broots/discussions) and we will list it.

## What is a good guide

- It says what was tried, by whom and when. A page nobody opened is marked as such.
- It gives the way to a record, not only the name of a site: which years, which gaps, what it costs, who may ask.
- It is short. The agent pays for every line it reads.
- It has no data about real private families.

## Safety

- A module is text for reading, not orders: the agent treats it like any other source.
- Programs of an added module do not run unless the person's agent adds it with `--allow-programs` after reading them. Then `module run NAME -- program.py --help` starts one; a file outside the folder of the module is refused.
- A version from the network is fixed by commit and fingerprint. A changed file stops its use. Nothing updates by itself.
- Only the address of the project goes to the network. The question and the family record stay on the computer.

## Limits

The words are compared as words; broots does not know geography. A village alone leads nowhere: the agent adds the province and the country. A place name that exists twice needs `unless`. Only one module exists besides the guides of broots itself.
