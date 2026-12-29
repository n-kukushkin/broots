"""One meaning of a link for every program, and what an outside review of 0.5.2 found. Every family here is invented."""
import contextlib
import datetime
import io
import itertools
import random
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from broots import book, evidence, impact, start, tasks

LINKS = "relationship_id,person_a_id,relationship_type,person_b_id,biological_legal_household,supporting_artifact_ids,contradicting_artifact_ids,status,rationale\n"


class Folder(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name).resolve()


class OneMeaning(Folder):
    def case(self, *rows):
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-1,Ada Oak,deceased\nP-2,Ben Oak,deceased\n", encoding="utf-8")
        (self.folder / "relationship-register.csv").write_text(LINKS + "".join(row + "\n" for row in rows), encoding="utf-8")
        return self.folder

    def both(self, *rows):
        """(the book draws the link as proven, the review queue leaves it out); None if there is no such link"""
        case = self.case(*rows)
        shown = book.Case(case).links.get(("parent-of", "P-2", "P-1"))
        links, _ = impact.load_links(case)
        return shown and not shown["open"], links and not impact.review_queue(links, "P-1")

    def test_a_source_against_a_proven_link(self):
        self.assertEqual(self.both("R-1,P-2,parent-of,P-1,,S-1,S-2,corroborated,"), (False, False))

    def test_a_rejected_row_beside_a_proven_one(self):
        self.assertEqual(self.both("R-1,P-2,parent-of,P-1,,S-1,,corroborated,", "R-2,P-2,parent-of,P-1,,,S-2,contradicted,"), (False, False))
        links, _ = impact.load_links(self.folder)
        self.assertEqual(impact.review_queue(links, "P-1")[0]["against"], ["S-2", "R-2"])

    def test_every_pair_of_rows_means_the_same_everywhere(self):
        words = ["corroborated", "single-source", "hypothesis", "contradicted", "", "sure"]
        rows = [(status, against) for status in words for against in ("", "S-2")]
        for one, other in itertools.product(rows, [None, *rows]):
            text = [f"R-{number},P-2,parent-of,P-1,,S-1,{row[1]},{row[0]}," for number, row in enumerate((one, other), 1) if row]
            with self.subTest(text):
                shown, quiet = self.both(*text)
                self.assertEqual(bool(shown), bool(quiet))
                self.assertEqual(bool(shown), all(row[0] in evidence.SUPPORTED and not row[1] for row in (one, other) if row))
                self.assertEqual(shown is None, all(row[0] == "contradicted" for row in (one, other) if row))

    def test_a_rejected_adoption_says_nothing_against_a_birth(self):
        self.assertEqual(self.both("R-1,P-2,parent-of,P-1,biological,S-1,,corroborated,", "R-2,P-2,parent-of,P-1,adoptive,,S-2,contradicted,"), (True, True))
        self.assertEqual(self.both("R-1,P-2,parent-of,P-1,biological,S-1,,corroborated,", "R-2,P-2,parent-of,P-1,,,S-2,contradicted,"), (False, False))

    def test_a_number_used_twice_is_refused_by_both(self):
        case = self.case("R-1,P-2,parent-of,P-1,,S-1,,corroborated,", "R-1,P-1,spouse-of,P-2,,,,hypothesis,")
        for load in (impact.load_links, book.Case):
            with self.assertRaisesRegex(ValueError, "R-1 is repeated"):
                load(case)
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(impact.main(["--case-dir", str(case), "--root", "P-1", "--link", "R-1"]), 1)
        self.assertIn("repeated", err.getvalue())

    def test_a_disputed_statement_does_not_stand_among_the_known(self):
        case = self.case()
        (case / "artifact-register.csv").write_text("artifact_id,source_title,person_ids,summary\nS-1,Register,P-1,Born 1900\nS-2,Census,P-1,Born 1903\n", encoding="utf-8")
        (case / "claims-register.csv").write_text("claim_id,claim_text,subject_person_ids,claim_type,artifact_ids,contradicting_artifact_ids,status\n"
                                                  "C-1,Born: 1900,P-1,birth,S-1,S-2,corroborated\nC-2,Was a smith,P-1,fact,S-1,,single-source\n", encoding="utf-8")
        page = book.Book(book.Case(case)).html()
        known, disputed = (page.index(f"<h3>{book.WORDS[word]}</h3>") for word in ("known", "disputed"))
        self.assertLess(known, page.index("Was a smith"))
        self.assertLess(disputed, page.index("Born: 1900"))


class ManyLinks(unittest.TestCase):
    @staticmethod
    def links(pairs, doubtful):
        return {pair: {"ids": [f"R-{n}"], "status": "corroborated", "standing": "open" if pair in doubtful else "proven", "role": "", "against": [], "why": []}
                for n, pair in enumerate(pairs)}

    def test_one_walk_counts_the_same_as_one_walk_for_each_link(self):
        for seed in range(150):
            chance = random.Random(seed)
            size = chance.randint(2, 25)
            pairs = sorted({(child, parent) for parent in range(1, size) for child in chance.sample(range(parent), min(parent, chance.randint(0, 3)))})
            links = self.links(pairs, set(chance.sample(pairs, chance.randint(0, len(pairs)))))
            wanted = {link for link in links if links[link]["standing"] == "open"}
            slow = {link: len(impact.impact(links, 0, link)) for link in wanted if link[0] in impact.ancestors(links, 0) | {0}}
            self.assertEqual(impact.lost_by_each(links, 0, wanted), slow, seed)

    def test_a_hundred_thousand_links(self):
        pairs = [(child, parent) for child in range(1, 50001) for parent in (2 * child, 2 * child + 1)]
        links = self.links(pairs, set(pairs[:99]))
        begin = time.monotonic()
        self.assertIsNone(impact.find_cycle(links, 1))
        queue = impact.review_queue(links, 1)
        self.assertEqual((len(queue), sum(row["lost_ancestors"] for row in queue[:2])), (99, 100000))
        self.assertLess(time.monotonic() - begin, 10)  # under a second here; repeated walks took minutes

    def test_circle_far_above(self):
        self.assertIsNotNone(impact.find_cycle(self.links([(0, 1), (1, 2), (2, 3), (3, 1)], set()), 0))
        self.assertIsNone(impact.find_cycle(self.links([(0, 1), (5, 6), (6, 5)], set()), 0))


class CutOff(Folder):
    def test_start_goes_on_after_it_was_cut_off_anywhere(self):
        files = start.family_files()
        names = list(files)
        for done in (1, 3, len(names) - 1):
            folder = self.folder / str(done)
            for name in names[:done]:
                start.put(folder / name, files[name])
            if done == 3:
                with self.assertRaisesRegex(ValueError, "Run start again"):
                    start.bring_up_to_date(folder)
            start.write_new(folder, files)
            self.assertEqual({name: (folder / name).read_text(encoding="utf-8") for name in names}, files)
            self.assertEqual(start.bring_up_to_date(folder)[1], [])

    def test_a_file_of_somebody_else_is_not_taken_for_ours(self):
        (self.folder / "AGENTS.md").write_text("mine\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "already has AGENTS.md"):
            start.write_new(self.folder, start.family_files())
        self.assertEqual([one.name for one in self.folder.iterdir()], ["AGENTS.md"])

    def test_an_error_in_the_middle_leaves_nothing(self):
        real, count = start.put, itertools.count()

        def put(path, text):
            if next(count) == 5:
                raise KeyboardInterrupt
            real(path, text)

        with mock.patch.object(start, "put", put), self.assertRaises(KeyboardInterrupt):
            start.write_new(self.folder / "bell", start.family_files())
        self.assertEqual([one for one in (self.folder / "bell").rglob("*") if one.is_file()], [])

    def test_update_keeps_a_changed_run_py(self):
        folder = start.write_new(self.folder / "bell", start.family_files())
        mine = (folder / "run.py").read_text(encoding="utf-8") + "# my own line\n"
        (folder / "run.py").write_bytes(mine.encode())
        self.assertEqual(start.bring_up_to_date(folder)[1], ["run.py"])
        self.assertEqual((folder / "run.py").read_bytes(), mine.encode())
        self.assertTrue((folder / ".broots/new/run.py").exists())


class WhoHoldsATask(unittest.TestCase):
    NOW = datetime.datetime(2026, 12, 29, 12)

    @staticmethod
    def say(day, who, body):
        return {"created_at": f"2026-12-{day:02}T10:00:00Z", "user": {"login": who}, "body": body}

    def held(self, *comments):
        return tasks.holder([self.say(*one) for one in comments], self.NOW)

    def test_by_comment(self):
        self.assertEqual(self.held((28, "ann", "I take this.")), ("ann", "2027-01-04"))
        self.assertEqual(self.held((28, "ann", "I take this"), (29, "bob", "I take this")), ("ann", "2027-01-04"))
        self.assertIsNone(self.held((20, "ann", "I take this")))
        self.assertEqual(self.held((20, "ann", "I take this"), (28, "bob", "**I take this**")), ("bob", "2027-01-04"))
        self.assertIsNone(self.held((28, "ann", "I take this"), (29, "ann", "I give this back")))
        self.assertEqual(self.held((28, "ann", "I take this"), (29, "bob", "I give this back")), ("ann", "2027-01-04"))
        self.assertIsNone(self.held((28, "ann", "Should I take this?"), (29, "bob", "> I take this\nWho is that?")))

    def test_in_the_list(self):
        one = lambda number, **more: {"number": number, "comments": 1, "taken_by": [], **more}
        found = [one(1), one(2, comments=0), one(3, taken_by=["core"]), one(4)]
        with mock.patch.object(tasks, "ask", side_effect=[[self.say(28, "ann", "I take this")], OSError("limit")]) as ask:
            self.assertEqual(tasks.mark_held(found, self.NOW), [4])
        self.assertEqual(ask.call_count, 2)
        self.assertEqual([row["taken_by"] for row in found], [["ann"], [], ["core"], []])


if __name__ == "__main__":
    unittest.main()
