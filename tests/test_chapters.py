"""Chapters stand on their own: about many people, papers and places, linked with each other, and never about somebody who is hidden."""
import re
import tempfile
import unittest
from pathlib import Path

from broots import book, chapters
from broots.family import Record

FAMILY = """# F
## People
### P-1 Ada Quill
- living: no
- born: 1850, Kest [S-1]
- died: 1911, Amble
### P-2 Ben Quill
- living: no
- born: 1880, Amble [S-1]
- parent: P-1 [S-1]
### P-3 Lily Quill
- living: yes
- parent: P-2 [S-3]
## Places
- Kest | 50, 10
- Amble | 40, -70
## Sources
### S-1 Entry of Kest
- kind: document
- date: 1880
- people: P-1, P-2
- says: "Ada and her son"
- picture: entry.svg
### S-2 The other entry
- kind: document
- people: P-1
- says: "Ada alone"
### S-3 Lily's paper
- kind: document
- people: P-3
- says: private
"""
SAW = """# The saw
- kind: heirloom
- part: What they carried
- order: 1
- people: P-1
- places: Kest
- families: Quill
- years: 1880
- lead: A tool that crossed the sea.
- chapters: the-road (how it got there)
- picture: S-1
- event: 1880-05-01 | The boat leaves | Kest
---
It was heavy. [Ben](P-2) kept it, as [the entry](S-1) says, and [the road](chapter:the-road) was long.

![The entry itself](S-1)

> It is mine.

1. First
2. Then

::: history Saws of that time
Everybody had one.
:::

::: reveal Whose was it?
His mother's.
:::

::: compare S-1 S-2

::: map P-1 P-2

::: lives P-1 P-2

::: tree P-1 P-2

The end.
"""


class ChapterTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.dir = Path(temporary.name)
        (self.dir / "stories").mkdir()
        (self.dir / "family.md").write_text(FAMILY, encoding="utf-8")
        (self.dir / "entry.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>Ada</text></svg>', encoding="utf-8")
        self.write("the-saw", SAW)
        self.write("the-road", "# The road\n- kind: story\n- order: 2\n- people: P-2\n---\nLong.")

    def write(self, name, text):
        (self.dir / "stories" / f"{name}.md").write_text(text, encoding="utf-8")

    def case(self):
        record = Record(self.dir / "family.md")
        with tempfile.TemporaryDirectory() as folder:
            record.write_case(folder)
            return book.Case(folder)

    def page(self, name, text=None):
        text = text or book.Book(self.case()).html()
        return re.search(rf'<section id="c-{name}".*?</section>', text, re.S)[0]

    def test_a_chapter_has_its_own_page_with_everything_it_is_about(self):
        text = book.Book(self.case()).html()
        page = self.page("the-saw", text)
        for part in ("A thing that was kept", "What they carried", "A tool that crossed the sea.", 'href="#p-P-1"', 'href="#p-P-2"', 'href="#d-S-1"', 'href="#d-S-2"',
                     'href="#c-the-road">the road</a>', "how it got there", "<figcaption>The entry itself</figcaption>", "<blockquote><p>It is mine.</p></blockquote>",
                     "<ol><li>First</li><li>Then</li></ol>", '<aside class="box history"><h4>Saws of that time</h4><p>Everybody had one.</p></aside>',
                     "<summary>Whose was it?</summary>", 'class="two sides"', 'class="map"', 'class="lives"', 'class="tree"', "Kest", "Quill", "The end."):
            self.assertTrue(part in page, part)
        self.assertNotIn(":::", page)
        self.assertNotIn('id="until"', page)  # the tools belong to the large map

    def test_people_papers_and_time_lead_back_to_the_chapter(self):
        text = book.Book(self.case()).html()
        self.assertIn('href="#c-the-saw"', re.search(r'<section id="p-P-2".*?</section>', text, re.S)[0])
        self.assertIn('href="#c-the-saw"', re.search(r'<article data-doc="S-1".*?</article>', text, re.S)[0])
        self.assertIn("The boat leaves, Kest", re.search(r'<section id="timeline".*?</section>', text, re.S)[0])

    def test_the_book_opens_with_its_chapters_and_the_tree_stands_apart(self):
        text = book.Book(self.case()).html()
        start = re.search(r'<section id="contents">.*?</section>', text, re.S)[0]
        self.assertLess(start.index("The saw"), start.index("The road"))
        self.assertNotIn('class="tree"', start)
        self.assertIn('<section id="tree"', text)
        self.assertEqual(set(re.findall(r'href="#([^"]+)"', text)) - set(re.findall(r'\bid="([^"]+)"', text)), set())

    def test_a_version_for_children_belongs_to_its_story(self):
        self.write("the-saw-young", "# Grandmother's saw\n- kind: children\n- version of: the-saw\n---\nLook!")
        text = book.Book(self.case()).html()
        start = re.search(r'<section id="contents">.*?</section>', text, re.S)[0]
        self.assertEqual(start.count('<h3><a href="#c-the-saw'), 1)
        self.assertIn('class="also" href="#c-the-saw-young"', start)
        self.assertIn('href="#c-the-saw-young"', self.page("the-saw", text))
        self.assertIn('href="#c-the-saw">', self.page("the-saw-young", text))

    def test_a_chapter_that_touches_a_hidden_person_is_left_out_as_a_whole(self):
        for text in ("# T\n- kind: story\n- people: P-1, P-3\n---\nText.", "# T\n- kind: story\n---\n[Somebody](P-3) lives in Boston.",
                     "# T\n- kind: story\n- lead: For Lily Quill\n---\nText.", "# T\n- kind: story\n- event: 1990 | Lily Quill is born\n---\nText.",
                     "# T\n- kind: story\n- chapters: the-saw (told by Lily Quill)\n---\nText.", "# T\n- kind: story\n---\n::: history Lily Quill\nText.\n:::",
                     "# T\n- kind: story\n---\n::: tree P-1 P-3\n", "# T\n- kind: story\n- families: Lily Quill\n---\nText."):
            self.write("secret", text)
            case = self.case()
            self.assertNotIn("secret", case.chapters, text)
            self.assertIn("secret.md: left out", " ".join(case.notes))
            book.Book(case).html()

    def test_a_slip_in_the_head_does_not_publish_somebody_hidden(self):
        for head in ("people: P-1 P-3", "people: P-1 and P-3", "people: p-3", "people: P-3.", "people: P-3 (Lil)", "persons: P-3"):
            self.write("secret", f"# T\n- kind: story\n- {head}\n---\nLil was ill.")
            case = self.case()
            self.assertNotIn("secret", case.chapters, head)
            self.assertIn("secret.md: left out", " ".join(case.notes))
        self.write("secret", "# T\n- kind: story\n---\n[Lil](p-3) was ill.")
        self.assertNotIn("secret", self.case().chapters)
        self.write("lily-quill", "# T\n- kind: story\n---\nText.")
        self.assertNotIn("lily", book.Book(self.case()).html())

    def test_the_number_of_a_hidden_person_is_seen_in_any_dress(self):
        for link in ('(P-3 "our girl")', "(<P-3>)", "(#p-P-3)", "(person:P-3)", "(p_3)", "(&#80;-3)"):
            for name in ("P-1", "opening", "secret"):
                self.write(name, ("# T\n- kind: story\n---\n" if name == "secret" else "") + f"[Lil]{link} was born 4 May 2015.")
                self.assertNotIn("4 May 2015", book.Book(self.case()).html(), (link, name))
                (self.dir / "stories" / f"{name}.md").unlink()
        for name in ("LilyQuill", "lilyquill", "p-3", "P-3-school"):
            self.write(name, "# T\n- kind: story\n---\nBorn 4 May 2015.")
            text = book.Book(self.case()).html()
            self.assertNotIn("4 May 2015", text, name)
            self.assertNotIn(name, text)
            (self.dir / "stories" / f"{name}.md").unlink()

    def test_a_version_for_children_does_not_outlive_its_hidden_story(self):
        self.write("secret", "# T\n- kind: story\n- people: P-3\n---\nText.")
        self.write("secret-kids", "# K\n- kind: children\n- version of: secret\n---\nLil hid a key.")
        self.write("secret-kids-2", "# K\n- kind: children\n- version of: secret-kids\n---\nLil hid a key.")
        self.assertEqual(set(self.case().chapters), {"the-saw", "the-road"})

    def test_a_source_with_a_slip_in_its_people_stays_out(self):
        for kind in ("background", "document", "object"):
            for line in ("- people: p-3", "- people: P-1, p-3", "- people: P-1 and P 3", "- people: P-1 and P3", "- people: P-1 and P\u20133",
                         "- people: P-1\n- person: P-3", "- people: P-1\n- about: P 3", "- people: P-1\n**people** = P-3", "- people: P-1\n- persons: P-3"):
                self.source(kind, line)
                self.assertNotIn("S-9", self.case().artifacts, (kind, line))
            for line in ("- people: Lil", "- people: P-1, Lil", "- people: P-1 and Lil"):  # nobody can know who is meant
                self.source(kind, line)
                with self.assertRaises(ValueError):
                    self.case()
        for line in ("- persons: Lil", "- person: P-3", "about Lil", "people = P-3", "**people:** P-3"):
            self.source("background", line)
            self.assertNotIn("S-9", self.case().artifacts, line)
        for line in ("- people: P-1", "- people: P-1 (the mother), P-2", "- people: P-1 Ada Quill and P-2", "- people: P-1\n- page: p. 3"):
            self.source("document", line)
            self.assertIn("S-9", self.case().artifacts, line)

    def source(self, kind, lines):
        (self.dir / "family.md").write_text(FAMILY + f"### S-9 X\n- kind: {kind}\n{lines}\n- says: Lil was ill\n", encoding="utf-8")

    def test_a_draft_or_a_note_does_not_slip_into_the_book(self):
        self.write("notes", "remember to ask Vera")
        self.write("P-3", "# Lily")
        case = self.case()
        self.assertEqual(set(case.chapters), {"the-saw", "the-road"})
        self.assertIn("A chapter begins with", " ".join(case.notes))

    def test_what_is_missing_is_named_and_does_not_break_the_page(self):
        self.write("odd", "# Odd\n- kind: dream\n- people: P-1\n- chapters: nowhere\n---\n[x](S-9) [y](chapter:nowhere)\n\n::: compare S-9\n\n::: music\nLa\n:::\n\n::: history\nnever closed")
        said = " ".join(Record(self.dir / "family.md").chapter_problems())
        for part in ("no source S-9", "no chapter nowhere", 'unknown block "::: music"', "not closed"):
            self.assertIn(part, said)
        page = self.page("odd")
        self.assertIn("Dream", page)
        self.assertNotIn("S-9", page)

    def test_a_page_about_the_time_and_a_kept_thing_are_sources_of_their_own_kind(self):
        with (self.dir / "family.md").open("a", encoding="utf-8") as record:
            record.write("### S-4 Saws and sawyers\n- kind: background\n- says: Saws were dear.\n### S-5 The saw\n- kind: object\n- people: P-1\n"
                         "### S-6 A street of Lily Quill\n- kind: background\n### S-7 A paper about nobody\n- kind: document\n")
        self.write("trade", "# Trade\n- kind: history\n---\nDear [saws](S-4), [this one](S-5).")
        case = self.case()
        self.assertEqual({"S-4", "S-5", "S-6", "S-7"} & set(case.artifacts), {"S-4", "S-5"})
        text = book.Book(case).html()
        around = re.search(r'<section id="background".*?</section>', text, re.S)[0]
        self.assertIn('data-doc="S-4"', around)
        self.assertNotIn('data-doc="S-5"', around)
        self.assertIn('href="#d-S-4"', self.page("trade", text))

    def test_neither_a_background_page_nor_a_thing_proves_a_parent(self):
        text = FAMILY.replace("- kind: document\n- date: 1880", "- kind: background\n- date: 1880")
        (self.dir / "family.md").write_text(text, encoding="utf-8")
        self.assertIn("possibly", self.page_of("P-2"))

    def page_of(self, person):
        return re.search(rf'<section id="p-{person}".*?</section>', book.Book(self.case()).html(), re.S)[0]

    def test_an_investigation_may_name_the_old_mistake(self):
        with (self.dir / "family.md").open("a", encoding="utf-8") as record:
            record.write("## Corrections\n- Oldtown -> Kest | read wrongly [S-1]\n")
        self.write("search", "# Search\n- kind: investigation\n---\nWe went to Oldtown first.")
        self.assertEqual([one[0] for one in Record(self.dir / "family.md").repeated()], ["stories/search.md"])
        self.write("search", "# Search\n- kind: investigation\n- mistakes: Oldtown\n---\nWe went to Oldtown first.")
        self.assertEqual(Record(self.dir / "family.md").repeated(), [])

    def test_a_copy_with_chosen_chapters_in_a_chosen_order(self):
        out = self.dir / "one.html"
        book.main(["--family", str(self.dir / "family.md"), "--out", str(out), "--chapters", "the-road"])
        text = out.read_text(encoding="utf-8")
        self.write("a-third", "# Third\n- kind: story\n- part: What they carried\n---\nText.")
        book.main(["--family", str(self.dir / "family.md"), "--out", str(self.dir / "three.html"), "--chapters", "the-saw,the-road,a-third"])
        start = re.search(r'<section id="contents">.*?</section>', (self.dir / "three.html").read_text(encoding="utf-8"), re.S)[0]
        self.assertLess(start.index("The saw"), start.index("The road"))
        self.assertLess(start.index("The road"), start.index("Third"))
        self.assertIn('id="c-the-road"', text)
        self.assertNotIn('c-the-saw', text)
        self.assertEqual(book.main(["--family", str(self.dir / "family.md"), "--out", str(self.dir / "two.html"), "--chapters", "no-such"]), 2)
        self.assertFalse((self.dir / "two.html").exists())

    def test_text_cannot_become_code(self):
        self.write("evil", '# <script>x</script>\n- kind: <b>k\n- lead: <img src=x onerror=y>\n- places: "><script>\n---\n::: reveal <script>\n<script>z</script>\n:::\n![<i>](S-1)')
        page = self.page("evil")
        for part in ("<script", "<img src", "<b>", "<i>"):
            self.assertNotIn(part, page)

    def test_every_word_of_the_list_has_a_label(self):
        self.assertGreaterEqual(len(chapters.KINDS), 17)


if __name__ == "__main__":
    unittest.main()
