"""One page instead of the whole record: short, and never silent about what matters."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from broots import brief, inquiry, together
from test_inquiry import FAMILY

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "ancona-rosario"


class BriefTest(unittest.TestCase):
    def test_it_is_a_small_part_of_the_record_and_has_what_is_needed_to_go_on(self):
        text = brief.shown(brief.brief(EXAMPLE))
        self.assertLess(len(text), len((EXAMPLE / "family.md").read_text(encoding="utf-8")) / 5)
        for words in ("Where did the three who crossed", "Was Pietro the father of Luigi?", "P-4 Luigi Bellandi (disputed)", "The marriage of Luigi and Assunta", "3 empty ones that prove little"):
            self.assertIn(words, text)

    def test_letters_and_contradictions_come_up_by_themselves(self):
        with tempfile.TemporaryDirectory() as place:
            folder = Path(place)
            (folder / "family.md").write_text(FAMILY + "## Decisions of the person\n" + "Do not write to cousin Lina. " * 40, encoding="utf-8")
            inquiry.add(folder, "", "proposed", people=["P-2"], wanted="birth of Stepan Orlov", record="birth", institution="x", institution_name="X")
            (folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-2,Stepan Orlov,living\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(0, brief.main(["--case", place]))
            for words in ("Q-1 birth of Stepan Orlov: Offered", "MUST BE SETTLED FIRST", "P-2 Stepan Orlov is dead in family.md and living in the registers", "(goes on in family.md)"):
                self.assertIn(words, out.getvalue())
            (folder / "person-register.csv").unlink()
            (folder / "family.md").write_text(FAMILY.replace("[S-1]", "[S-9]"), encoding="utf-8")
            with contextlib.redirect_stderr(out):
                self.assertEqual(2, brief.main(["--case", place]))

    def test_repeated_open_questions_survive_a_later_empty_heading(self):
        with tempfile.TemporaryDirectory() as place:
            path = Path(place) / "family.md"
            text = FAMILY + """
## Open questions
Where was the marriage?
## Other notes
Keep these notes out of the summary.
## OPEN QUESTIONS
Who was the witness?
## Open questions
"""
            path.write_text(text, encoding="utf-8")
            data = brief.brief(place)
            self.assertEqual("Where was the marriage?\n\nWho was the witness?", data["words"]["Open questions"])
            self.assertIn("Who was the witness?", brief.shown(data))
            self.assertEqual(text, path.read_text(encoding="utf-8"))

    def test_last_three_corrections_across_sections_and_list_markers(self):
        with tempfile.TemporaryDirectory() as place:
            rows = [f"Old{i} -> New{i} | Register" for i in range(4)]
            text = FAMILY + f"\n## Corrections\n- {rows[0]}\n* {rows[1]}\n## Other notes\n- skip\n## corrections\n- {rows[2]}\n* {rows[3]}\n"
            (Path(place) / "family.md").write_text(text, encoding="utf-8")
            self.assertEqual(rows[1:], brief.brief(place)["last_corrections"])

    def test_single_hash_and_fenced_headings_stay_in_questions(self):
        with tempfile.TemporaryDirectory() as place:
            body = """- Who was the witness?
# 5 in the list of 1897
- Which parish?
```text
# note
## Next step
```
~~~~
~~~
## Corrections
- Example
~~~~
- Which year?"""
            text = f"## Open questions\n{body}\n  ## Other notes\nOutside"
            (Path(place) / "family.md").write_text(text, encoding="utf-8")
            self.assertEqual(({"Open questions": body}, []), brief.sections(place))

    def test_repeated_words_keep_history_and_last_nonempty_next_step(self):
        with tempfile.TemporaryDirectory() as place:
            text = "".join(f"## {name}\nFirst\n## {name}\nSecond\n## {name}\n" for name in brief.SECTIONS)
            (Path(place) / "family.md").write_text(text, encoding="utf-8")
            words, _ = brief.sections(place)
            for name in ("Question", "Open questions", "Decisions of the person"):
                self.assertEqual("First\n\nSecond", words[name])
            self.assertEqual("Second", words["Next step"])

    def test_unclosed_fence_in_notes_does_not_hide_later_sections(self):
        with tempfile.TemporaryDirectory() as place:
            for marker in ("```", "~~~", "````"):
                text = f"## Notes\n{marker}\nsome table\n\n## Open questions\n- Who?\n\n## Corrections\n- A -> B\n"
                (Path(place) / "family.md").write_text(text, encoding="utf-8")
                self.assertEqual(({"Open questions": "- Who?"}, ["A -> B"]), brief.sections(place))

    def test_inline_backticks_do_not_open_a_fence_even_with_a_later_closer(self):
        with tempfile.TemporaryDirectory() as place:
            questions = "- Who?\n```M-1-2``` is the number\n- Which?"
            text = f"## Open questions\n{questions}\n## Next step\nGo\n## Corrections\n- A -> B\n"
            for extra in ("", "## Notes\n```\nsample\n```\n"):
                (Path(place) / "family.md").write_text(text + extra, encoding="utf-8")
                words, corrections = brief.sections(place)
                self.assertEqual({"Open questions": questions, "Next step": "Go"}, words)
                self.assertEqual(["A -> B"], corrections)

    def test_indented_heading_ends_corrections(self):
        with tempfile.TemporaryDirectory() as place:
            text = "## Corrections\n  * Old -> New   \n-    \n  ## Other notes\n- skip\n"
            (Path(place) / "family.md").write_text(text, encoding="utf-8")
            self.assertEqual(["Old -> New"], brief.sections(place)[1])

    def test_long_questions_remain_short_on_screen_and_complete_in_data(self):
        with tempfile.TemporaryDirectory() as place:
            text = FAMILY + "\n## Open questions\n" + "Which parish? " * 60 + "\n## Open questions\nWhich year?"
            (Path(place) / "family.md").write_text(text, encoding="utf-8")
            data = brief.brief(place)
            self.assertTrue(data["words"]["Open questions"].endswith("Which year?"))
            self.assertIn("(goes on in family.md)", brief.shown(data))

    def test_everything_on_the_page_is_of_one_moment(self):
        with tempfile.TemporaryDirectory() as place:
            path, real, once = Path(place) / "family.md", together.view, []
            path.write_text(FAMILY, encoding="utf-8")

            def view(folder):
                seen = real(folder)
                if not once:
                    once.append(1)
                    path.write_text(FAMILY.replace("Stepan", "Matvey"), encoding="utf-8")
                return seen
            with mock.patch.object(together, "view", view):
                data = brief.brief(place)
        self.assertIn("Matvey", data["words"]["Question"])
        self.assertEqual(2, data["people"])
        self.assertNotIn("Stepan", str(data))


if __name__ == "__main__":
    unittest.main()
