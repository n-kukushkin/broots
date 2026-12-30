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
