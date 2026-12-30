"""A program that stops in the wrong moment, and two that write at once: the family is in one state or the other, never between."""
import json
import multiprocessing
import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from broots import commits, store, textio, together, tree

TWO = {"stories/a.md": "A", "stories/b.md": "B"}


def dies(folder, moment, base):
    """Runs in a process of its own and ends like a computer that loses its power."""
    count, real, clean = [0], textio.replace, shutil.rmtree

    def counted(path, text):
        real(path, text)
        count[0] += 1
        if moment == f"write {count[0]}":
            os._exit(7)

    def cleaned(*args, **more):
        if moment == "clean" and (Path(folder) / "changes.jsonl").exists():
            os._exit(7)
        clean(*args, **more)
    textio.replace, shutil.rmtree = counted, cleaned
    commits.commit(folder, TWO, base, "test", key="K")


def tree_dies(folder, times):
    count, real = [0], os.replace

    def counted(*args):
        real(*args)
        count[0] += 1
        if count[0] == times:
            os._exit(7)
    os.replace = counted
    one = tree.Tree(Path(folder) / "tree")
    before = one.snapshot()
    one.new_person("Lina Elm")
    one.save("new", before)


def plant(folder, answers):
    one = tree.Tree(Path(folder) / "tree")
    before = one.snapshot()
    one.new_person("Lina Elm")
    try:
        answers.put(f"saved {one.save('new', before)}")
    except ValueError as error:
        answers.put(str(error))


class CommitTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name).resolve() / "family"
        self.folder.mkdir()
        self.base = together.revision(self.folder)

    def stop(self, work, *args):
        one = multiprocessing.get_context("spawn").Process(target=work, args=(str(self.folder), *args))
        one.start()
        one.join()
        self.assertEqual(7, one.exitcode)

    def stories(self):
        return sorted(path.name for path in (self.folder / "stories").glob("*.md"))

    def ask(self, words):
        with store.Store(self.folder) as one:
            return [row["id"] for row in one.search(words, kinds=["text"])]

    def test_stopped_at_every_moment(self):
        """The list is the first write, then the two stories; "clean" is after the line in the log."""
        for moment, there in (("write 1", []), ("write 2", []), ("write 3", []), ("clean", ["a.md", "b.md"])):
            with self.subTest(moment):
                self.stop(dies, moment, self.base)
                self.assertEqual([str(Path("stories") / name) for name in there], sorted(self.ask("a") + self.ask("b")))  # the first reader puts it right
                self.assertEqual(there, self.stories())
                done = commits.commit(self.folder, TWO, self.base, "test", key="K")
                self.assertEqual((bool(there), ["a.md", "b.md"]), (done["repeated"], self.stories()))
                shutil.rmtree(self.folder)
                self.folder.mkdir()

    def test_a_list_from_somewhere_else_moves_nothing(self):
        other = self.folder.parent / "other.md"
        other.write_text("original", encoding="utf-8")
        safe = self.folder / ".broots" / "before"
        safe.mkdir(parents=True)
        (safe / "0").write_text("replacement", encoding="utf-8")
        for text in ('{"../other.md": "0"}', '{"change": 1, "files": {"../other.md": "0"}}', '{"change": 1, "files": {"stories/a.md": "../../../other.md"}}', '{"change": 1, "files": {"stories/a.md": "5"}}', "no list"):
            with self.subTest(text):
                (safe / "whole").write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "nothing was changed"):
                    commits.commit(self.folder, TWO, self.base, "test")
                self.assertEqual(("original", []), (other.read_text(encoding="utf-8"), self.stories()))

    def test_a_tree_is_not_saved_in_the_middle_of_a_commit(self):
        context, real = multiprocessing.get_context("spawn"), commits.tried
        answers = context.Queue()
        other = context.Process(target=plant, args=(str(self.folder), answers))

        def slow(*args):
            real(*args)
            other.start()
            other.join(1.5)
            self.assertTrue(other.is_alive())  # it waits
        with mock.patch.object(commits, "tried", slow):
            done = commits.commit(self.folder, TWO, self.base, "test")
        self.assertEqual("saved 1", answers.get(timeout=30))
        other.join()
        self.assertNotEqual(done["revision"], together.revision(self.folder))

    def test_the_first_save_of_a_tree_that_stops(self):
        for times in (1, 2, len(tree.COLUMNS)):
            with self.subTest(times):
                self.stop(tree_dies, times)
                with self.assertRaisesRegex(ValueError, "Begin with: tree import"):
                    tree.Tree.load(self.folder / "tree")
                self.assertEqual([], list((self.folder / "tree").glob("*.csv")))
                one = tree.Tree(self.folder / "tree")
                before = one.snapshot()
                one.new_person("Lina Elm")
                self.assertEqual(1, one.save("new", before))
                shutil.rmtree(self.folder / "tree")

    def test_a_reason_with_a_strange_line_break(self):
        first = commits.commit(self.folder, TWO, self.base, "first\u2028second", key="K")
        self.assertEqual({**first, "repeated": True}, commits.commit(self.folder, TWO, self.base, "first\u2028second", key="K"))

    def test_the_index_gives_no_revision_of_what_it_has_not_read(self):
        path = self.folder / "stories" / "x.md"
        path.parent.mkdir()
        path.write_text("lighthouse", encoding="utf-8")
        real = store.Store.read_revision

        def late(one):
            path.write_text("orchard", encoding="utf-8")  # after the last look at the files
            return real(one)
        with store.Store(self.folder) as one, mock.patch.object(store.Store, "stale", autospec=True, side_effect=store.Store.stale) as stale:
            with mock.patch.object(store.Store, "read_revision", late):
                one.follow()
            seen = one.meta("revision")
            self.assertTrue(stale.called)
            with self.assertRaisesRegex(ValueError, "has changed since"):
                commits.commit(self.folder, {"stories/x.md": "tower"}, seen, "edit")
            self.assertEqual((1, 0), (len(one.search("orchard")), len(one.search("lighthouse"))))

    def test_an_open_index_does_not_tell_what_was_deleted(self):
        path = self.folder / "stories" / "x.md"
        path.parent.mkdir()
        path.write_text("lighthouse", encoding="utf-8")
        with store.Store(self.folder) as one:
            self.assertEqual(1, len(one.search("lighthouse")))
            path.unlink()
            self.assertEqual([], one.search("lighthouse"))

    def test_a_table_that_is_gone(self):
        with store.Store(self.folder) as one:
            one.refresh()
        for name in ("person", "file", "text_texts"):
            with self.subTest(name):
                other = sqlite3.connect(self.folder / ".broots" / "index.sqlite")
                other.execute(f"DROP TABLE {name}")
                other.commit()
                other.close()
                with store.Store(self.folder) as one:
                    self.assertEqual(0, one.status()["people"])

    def test_the_log_says_who_and_why(self):
        commits.commit(self.folder, TWO, self.base, "two stories", "agent 7")
        entry = json.loads((self.folder / "changes.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(("agent 7", "two stories", self.base, sorted(TWO)), (entry["actor"], entry["why"], entry["base"], entry["files"]))


if __name__ == "__main__":
    unittest.main()
