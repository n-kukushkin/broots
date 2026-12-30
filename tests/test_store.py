"""The index of a family: made from the files, never ahead of them, safe with many hands."""
import json
import multiprocessing
import os
import shutil
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from broots import commits, store, together, tree
from test_together_safe import FAMILY, GED

ROOT = Path(__file__).resolve().parent.parent


def ask(folder, gate, answers):
    gate.wait()
    try:
        with store.Store(folder) as one:
            one.refresh()
            answers.put(len(one.find("oak")))
    except Exception as error:
        answers.put(repr(error))


def write(folder, number, base, gate, answers):
    gate.wait()
    try:
        answers.put(commits.commit(folder, {f"stories/{number}.md": f"Story {number}"}, base, "a story", f"agent {number}")["change"])
    except ValueError as error:
        answers.put(str(error))


class StoreTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name).resolve()
        self.record = self.folder / "family.md"
        self.record.write_text(FAMILY, encoding="utf-8")

    def open(self, **more):
        one = store.Store(self.folder, **more)
        self.addCleanup(one.close)
        one.refresh()
        return one

    def grow(self):
        """All places at once: a tree, registers, a request, a story."""
        (self.folder / "one.ged").write_text(GED, encoding="utf-8")
        self.assertEqual(0, tree.main(["--tree", str(self.folder / "tree"), "import", str(self.folder / "one.ged")]))
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-1,Ada Oak,deceased\nP-2,Leon Oak,deceased\n", encoding="utf-8")
        (self.folder / "claims-register.csv").write_text("claim_id,claim_text,subject_person_ids,claim_type,artifact_ids,contradicting_artifact_ids,status\nC-1,Keeper of the lighthouse,P-2,fact,S-1,S-9,single-source\n", encoding="utf-8")
        (self.folder / "artifact-register.csv").write_text("artifact_id,source_title,archival_reference,person_ids\nS-1,Harbour list,fond 496 inventory 47 file 2,P-2\n", encoding="utf-8")
        (self.folder / "search-log.csv").write_text("search_id,timestamp,target_person_ids,query,source_or_domain,result_status\nL-1,2026-01-01,P-2,1860,Births of Elmford,nothing\n", encoding="utf-8")
        (self.folder / "requests.jsonl").write_text("".join(json.dumps(one) + "\n" for one in (
            {"request": "Q-1", "event": "drafted", "time": "2026-01-02", "institution": "town-hall", "wanted": "birth of Leon Oak"}, {"request": "Q-1", "event": "answered", "time": "2026-02-02", "text": "not in the volume of 1860"})), encoding="utf-8")
        (self.folder / "stories").mkdir()
        (self.folder / "stories" / "sea.md").write_text("Leon lit the lamp every evening.", encoding="utf-8")

    def test_everything_is_there_and_hangs_together(self):
        self.grow()
        one = self.open()
        self.assertEqual("the tree", one.status()["leading"])
        card = one.person("P-2")
        self.assertEqual({"family.md", "the tree", "the registers"}, {row["place"] for row in card["cards"]})
        self.assertEqual([("Harbour list", "nothing")], [(source["title"], search["outcome"]) for source in card["sources"] for search in card["searches"] if source["place"] == "the registers"])
        self.assertEqual([("for", "S-1", "Harbour list"), ("against", "S-9", None)], [(row["side"], row["source"], row["title"]) for row in one.rows("SELECT * FROM claim_evidence WHERE claim = 'C-1' AND place = 'the registers' ORDER BY side DESC")])
        self.assertEqual([("claim", "C-1", "S-9")], [(row["what"], row["id"], row["missing"]) for row in one.rows("SELECT * FROM dangling")])
        self.assertEqual([("answered", "town-hall")], [(row["status"], row["institution"]) for row in one.rows("SELECT * FROM request")])
        for words, kind, number in (("lighthouse", "claim", "C-1"), ("\"496 inventory 47 file 2\"", "source", "S-1"), ("lamp evening", "text", os.path.join("stories", "sea.md")), ("volume 1860", "request", "Q-1"), ("LEON", "person", "P-2")):
            with self.subTest(words):
                self.assertIn((kind, number), [(row["kind"], row["id"]) for row in one.search(words)])
        self.assertTrue(one.rows("SELECT * FROM directory WHERE kind = 'holder' AND country = 'italy'"))
        self.assertEqual([{"actor": "", "why": "import one.ged"}], one.rows("SELECT DISTINCT actor, why FROM change WHERE key = 'P-2'"))

    def test_without_the_search_in_all_words(self):
        with mock.patch.object(store.Store, "can_search", lambda self: False):
            self.grow()
            one = self.open()
        self.assertIn(("claim", "C-1"), [(row["kind"], row["id"]) for row in one.search("LIGHTHOUSE keeper")])

    def test_a_call_number_among_many_numbers(self):
        (self.folder / "texts").mkdir(exist_ok=True)
        (self.folder / "texts" / "long.md").write_text("".join(f"{n} 3{n} 158{n}\n" for n in range(1, 40000)) + "The entry stands in 158-3-2757, page 9.\n", encoding="utf-8")
        (self.folder / "texts" / "other.md").write_text("158 and 3000 and 2757\n", encoding="utf-8")
        one = self.open()
        begin = time.monotonic()
        found = one.search("158 3 2757", kinds=["text"])
        self.assertLess(time.monotonic() - begin, 5)
        self.assertEqual(["long"], [Path(row["id"]).stem for row in found])
        self.assertIn("[158]-[3]-[2757]", found[0]["words"])
        def passage(text, *tokens):
            return next(store.excerpts([text], tokens))
        pad = "pad " * 400
        self.assertEqual("[Andr\u00e9] of the [Harbour]", passage("Andr\u00e9 of the Harbour", "andre", "harb"))
        for tail, words, shown in (("north_gate", ["gate"], "north_[gate]"), ("cafe\u0301teria", ["cafeteria"], "[cafe\u0301teria]"), ("red\u0305gate", ["gate"], "[gate]"), ("north gate", ["north gate"], "[north gate]")):
            self.assertIn(shown, passage(pad + tail, *words))
            self.assertIn(shown, passage(pad + tail + " pad" * 400, *words))
        self.assertNotIn("[3]000", passage("oak" + " " * 171 + "3000 3", "oak", "3"))
        self.assertTrue(passage("x" * 5000, "nothing"))
        for before in ("aaa," * 149 + "xx,3000,", "aaa," * 149 + "xx,3\ue000000,", "a," * 99 + "x" * 201 + "\u0e01\u0e31" * 100 + "3000,"):
            self.assertIn("real,[3],end", passage(before + "b," * 250 + "real,3,end," + "b," * 400, "3"))
        for before in ("pad\u00a0" * 150, "pad\u3002" * 150, "x" * 590 + " "):
            self.assertIn("[oak gate]", passage(before + "oak gate " + "pad " * 400, "oak gate"))
        for empty in " \u00a0\u3000._-\u2026":
            rows = "".join((f"{n:04}   " + ("Reed" if n == 1 else "Hill").ljust(224) + ("Anna" if n == 1 else "John")).ljust(383) + "\n" for n in range(10))
            self.assertIn("Reed", passage(rows.replace(" ", empty), "reed anna"), empty)
            self.assertIn("Anna]", passage(rows.replace(" ", empty), "reed anna"), empty)
        rows = "".join(f"{n:04} " + ("Reed" if n == 3 else "Hill") + " " + "\u2014".ljust(20) * 12 + ("1902" if n == 3 else "1899") + "\n" for n in range(12))
        self.assertIn("[Reed", passage(rows, "reed 1902"))
        self.assertIn("[" + "oak " * 24 + "gate]", passage("pad " * 400 + "oak " * 24 + "gate " + "pad " * 400, "oak " * 24 + "gate"))
        self.assertLess(len(passage("\u7530\u4e2d\u3001" * 900 + "\u6797\u3002" + "\u7530\u4e2d\u3001" * 900, "\u6797")), 90)
        self.assertIn("d'[Or | Reed]", passage("| Hill | 1902 " * 9 + "| d'Or | Reed " + "| Hill | 1902 " * 9, "or reed"))
        self.assertIn("[1] January [1902] John Hill", passage("Marriage register 1902\nParish of Saint Andrew in the county of Kent\nEntries for the month of January\n1 January 1902 John Hill and Mary Reed\n", "1", "1902"))
        names = "Ana Maria Ruiz Diaz Jose Luis Ruiz Soto Rosa Diaz"
        rows = "".join("".join(word.ljust(25) for word in [str(n), *(names if n == 5 else "Juan \u2014 Perez Gil Jose Luis Perez Sol Ana Gil").split(), "1902"]) + "\n" for n in range(15))
        self.assertIn(f"5 [{names}] 1902", passage(rows, names.lower()))
        near = "Juan Perez Gil Jose Luis Perez Sol Ana Gil 1902\n"
        self.assertIn(f"[{names}]", passage(near + names + " 1902\n" + near, names.lower()))
        self.assertEqual("[Anna] Reed,,,,,1902", passage("Anna Reed,,,,,1902", "anna"))  # an empty column stays one
        text = "word, " * 50 + "x" * 3000 + " " + "word-word " * 500
        cut = list(store.pieces(text))
        self.assertTrue(all(piece in text for _, piece in cut) and cut[-1][1].endswith("word ") and len(cut) > 5)
        self.assertEqual(set(text.replace(",", " ").replace("-", " ").split()), {word for _, piece in cut for word in piece.replace(",", " ").replace("-", " ").split()})

    def test_an_underscore_without_the_search_in_all_words(self):
        (self.folder / "texts").mkdir()
        (self.folder / "texts" / "a.md").write_text("north_gate", encoding="utf-8")
        with mock.patch.object(store.Store, "can_search", return_value=False):
            self.assertEqual(1, len(self.open().search("north_gate", kinds=["text"])))

    def test_the_index_follows_the_files_and_reads_only_what_changed(self):
        self.grow()
        one = self.open()
        self.assertEqual([], one.refresh())
        os.utime(self.record, (1, 1))
        self.assertEqual([], one.refresh())  # only the time changed
        self.record.write_text(FAMILY.replace("Leon", "Leonard"), encoding="utf-8")
        self.assertEqual(["family.md"], one.refresh())
        self.assertEqual([], [row for row in one.find("Leon Oak") if row["place"] == "family.md" and row["name"] == "Leon Oak"])
        (self.folder / "stories" / "sea.md").write_text("Nobody lit it.", encoding="utf-8")
        self.assertEqual(["texts"], one.refresh())
        self.assertEqual([], one.search("lamp"))
        (self.folder / "stories" / "sea.md").unlink()
        self.assertEqual(["texts"], one.refresh())
        self.assertEqual([], one.search("nobody"))
        for path in self.folder.glob("*.csv"):
            path.unlink()
        self.assertEqual(["the registers"], one.refresh())
        self.assertEqual([], one.rows("SELECT * FROM person WHERE place = 'the registers'"))
        self.assertEqual(together.revision(self.folder), one.status()["revision"])

    def test_deleted_or_damaged_it_is_built_again(self):
        self.grow()
        whole = lambda: [self.rows_of(table) for table in ("person", "link", "event", "claim", "source", "fact", "request", "directory")]
        first = whole()
        shutil.rmtree(self.folder / ".broots")
        self.assertEqual(first, whole())
        (self.folder / ".broots" / "index.sqlite").write_bytes(b"this is no database at all, only words " * 200)
        self.assertEqual(first, whole())
        self.assertTrue(list((self.folder / ".broots").glob("aside-*.sqlite")))

    def rows_of(self, table):
        with store.Store(self.folder) as one:
            one.refresh()
            return sorted(map(str, one.rows(f"SELECT * FROM {table}")))

    def test_a_database_of_somebody_else_is_left_alone(self):
        (self.folder / ".broots").mkdir()
        path = self.folder / ".broots" / "index.sqlite"
        with sqlite3.connect(path) as other:
            other.execute("CREATE TABLE mine(x)")
        other.close()
        before = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "another program"):
            store.Store(self.folder)
        self.assertEqual(before, path.read_bytes())

    def test_a_database_with_nothing_but_the_mark_of_somebody_else(self):
        (self.folder / ".broots").mkdir()
        path = self.folder / ".broots" / "index.sqlite"
        other = sqlite3.connect(path)
        other.execute("PRAGMA application_id = 12345")
        other.close()
        before = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "another program"):
            store.Store(self.folder)
        self.assertEqual(before, path.read_bytes())

    def test_a_file_with_mistakes_changes_nothing(self):
        one = self.open()
        self.record.write_text(FAMILY.replace("[S-1]", "[S-7]"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "needs corrections"):
            one.refresh()
        self.assertEqual(2, len(one.rows("SELECT * FROM person")))
        self.record.write_text(FAMILY, encoding="utf-8")
        one.refresh()

    def test_sql_only_asks(self):
        one = self.open()
        self.assertEqual([{"n": 2}], one.sql("SELECT count(*) AS n FROM people"))
        for query in ("DELETE FROM person", "UPDATE person SET name = ''", "ATTACH 'x.sqlite' AS x", "PRAGMA journal_mode = DELETE", "SELECT load_extension('x')", "DROP TABLE person", "CREATE TABLE x(y)"):
            with self.subTest(query), self.assertRaises(ValueError):
                one.sql(query)
        with self.assertRaisesRegex(ValueError, "too long"):
            one.sql("WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT count(*) FROM n")
        self.assertEqual([{"n": 2}], one.sql("SELECT count(*) AS n FROM people"))
        self.record.write_text(FAMILY.replace("Leon", "Leonard"), encoding="utf-8")
        self.assertEqual(["family.md"], one.refresh())  # and it can write again afterwards

    def test_a_rejected_parent_is_no_ancestor(self):
        self.grow()
        one = self.open()
        self.assertEqual([("P-2", 1)], [(row["person"], row["generation"]) for row in one.ancestors("P-1")])
        tree.main(["--tree", str(self.folder / "tree"), "set", "P-2 P-1", "--status", "contradicted", "--why", "two namesakes"])
        one.refresh()
        self.assertEqual([], one.ancestors("P-1"))
        self.assertEqual(["refuted"], [row["standing"] for row in one.person("P-1")["parents"] if row["place"] == "the tree"])

    def test_an_earlier_version_comes_back(self):
        one, was = self.open(), self.record.read_bytes()  # byte for byte: Windows ends its lines in another way
        self.record.write_text(FAMILY.replace("Leon", "Leonard"), encoding="utf-8")
        one.refresh()
        first = one.versions("family.md")[-1]["version"]
        self.assertEqual(was, one.earlier("family.md", first))
        self.assertEqual(0, store.main(["--case", str(self.folder), "restore", "family.md", first, str(self.folder / "old.md")]))
        self.assertEqual(2, store.main(["--case", str(self.folder), "restore", "family.md", first, str(self.record)]))
        self.assertIn("Leonard", self.record.read_text(encoding="utf-8"))

    def test_an_index_that_is_just_being_made_is_not_taken_for_a_strange_one(self):
        path, real, once = self.folder / ".broots" / "index.sqlite", sqlite3.connect, []

        class Slow(sqlite3.Connection):
            def execute(self, text, *more):
                if text == "PRAGMA user_version" and not once:
                    once.append(1)
                    with mock.patch.object(sqlite3, "connect", lambda *a, **k: real(*a, **{**k, "timeout": 0.2})):
                        try:
                            store.Store(folder).close()  # the other program, between two questions
                        except (ValueError, sqlite3.OperationalError):
                            pass  # it has to wait, and that is right
                return super().execute(text, *more)
        folder = self.folder
        shutil.rmtree(path.parent, ignore_errors=True)
        with mock.patch.object(sqlite3, "connect", lambda *a, **k: real(*a, **k) if once else real(*a, factory=Slow, **k)):
            with store.Store(folder) as one:
                self.assertEqual(1, len(one.find("Ada")))

    def test_who_cannot_open_the_index_lets_go_of_it(self):
        path, closed = self.folder / ".broots" / "index.sqlite", []
        shutil.rmtree(path.parent, ignore_errors=True)
        path.parent.mkdir()
        with sqlite3.connect(path) as strange:
            strange.execute("CREATE TABLE mine(x)")
        strange.close()
        real = store.Store.close
        with mock.patch.object(store.Store, "close", lambda one: (real(one), closed.append(one.db))):
            with self.assertRaisesRegex(ValueError, "another program"):
                store.Store(self.folder)
        self.assertEqual(None, closed[-1])

    def test_many_ask_at_once(self):
        self.grow()
        self.crowd(ask, [(str(self.folder),)] * 4, [6] * 4)

    def crowd(self, work, calls, wanted=None):
        context = multiprocessing.get_context("spawn")
        gate, answers = context.Barrier(len(calls)), context.Queue()
        people = [context.Process(target=work, args=(*call, gate, answers)) for call in calls]
        for one in people:
            one.start()
        said = [answers.get(timeout=60) for _ in people]
        for one in people:
            one.join()
        if wanted:
            self.assertEqual(wanted, said)
        return said

    def test_of_many_writers_one_is_first(self):
        base = together.revision(self.folder)
        said = self.crowd(write, [(str(self.folder), number, base) for number in range(4)])
        self.assertEqual(1, said.count(1), said)
        self.assertEqual(3, sum("the family has changed since" in str(one) for one in said), said)
        self.assertEqual(1, len(list((self.folder / "stories").glob("*.md"))))

    def test_commit_writes_all_or_nothing(self):
        base, new = together.revision(self.folder), FAMILY.replace("Leon", "Leonard")
        done = commits.commit(self.folder, {"family.md": new, "stories/a.md": "A"}, base, "spelling", "agent 1", "k1")
        self.assertEqual((1, False, together.revision(self.folder)), (done["change"], done["repeated"], done["revision"]))
        again = commits.commit(self.folder, {"family.md": new, "stories/a.md": "A"}, base, "spelling", "agent 1", "k1")
        self.assertEqual((1, True), (again["change"], again["repeated"]))
        base = done["revision"]
        for files, why in (({"family.md": FAMILY}, "k1"), ({"family.md": FAMILY.replace("[S-1]", "[S-8]")}, "mistakes"), ({"../x.md": ""}, "only family.md"), ({"stories/../../x.md": ""}, "only family.md"), ({"tree/people.csv": ""}, "own commands")):
            with self.subTest(why), self.assertRaisesRegex(ValueError, why):
                commits.commit(self.folder, files, base, "x", key="k1" if why == "k1" else "")
        real, calls = os.replace, []

        def broken(*args):
            calls.append(args)
            if str(args[1]).endswith("b.md"):
                raise OSError("the disk is full")
            return real(*args)
        with mock.patch("os.replace", broken), self.assertRaises(OSError):
            commits.commit(self.folder, {"family.md": FAMILY, "stories/b.md": "B"}, base, "x")
        self.assertEqual(base, together.revision(self.folder))
        self.assertEqual(new, self.record.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
