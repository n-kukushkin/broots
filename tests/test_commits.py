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

from broots import commits, store, together, tree
from test_together_safe import FAMILY

TWO = {"stories/a.md": "A", "stories/b.md": "B"}


def dies(folder, moment, work):
    """Runs in a process of its own and ends like a computer that loses its power: after so many files were put in their place, or during the cleaning."""
    count, real, clean = [0], os.replace, commits.clean

    def counted(*args):
        real(*args)
        count[0] += 1
        if count[0] == moment:
            os._exit(7)
    os.replace = counted
    if moment == "clean":
        def cleaned(before):
            if (before / "0").exists() or before.exists() and not (before / "whole").exists():
                next(before.iterdir(), before / "none").unlink(missing_ok=True)
                os._exit(7)
            clean(before)
        commits.clean = cleaned
    if work == "commit":
        commits.commit(folder, TWO, together.revision(folder), "test", key="K")
    else:
        person("Mira Ash", folder)


def person(name, folder):
    place = Path(folder) / "tree"
    one = tree.Tree.load(place) if (place / "people.csv").exists() else tree.Tree(place)
    before = one.snapshot()
    one.new_person(name)
    return one.save("new", before)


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

    def people(self):
        with store.Store(self.folder) as one:
            return one.status()["people"]

    def test_stopped_at_every_moment(self):
        """The list is the first write, then two stories and the log. The first to read puts the old state back."""
        for moment, there in ((1, []), (2, []), (3, []), (4, []), ("clean", ["a.md", "b.md"])):
            with self.subTest(moment):
                self.stop(dies, moment, "commit")
                self.assertEqual([str(Path("stories") / name) for name in there], sorted(self.ask("a") + self.ask("b")))
                self.assertEqual(there, self.stories())
                done = commits.commit(self.folder, TWO, self.base, "test", key="K")
                self.assertEqual((bool(there), ["a.md", "b.md"]), (done["repeated"], self.stories()))
                shutil.rmtree(self.folder)
                self.folder.mkdir()

    def test_a_tree_stopped_at_every_moment(self):
        for first in (True, False):
            for moment in (*range(1, len(commits.TREE) + 2), "clean"):
                with self.subTest(first=first, moment=moment):
                    if not first:
                        person("Lina Elm", self.folder)
                    self.stop(dies, moment, "tree")
                    transient = together.revision(self.folder)
                    if moment in (2, 3):  # a writer who read between two tables is refused, and the reader is not
                        with self.assertRaisesRegex(ValueError, "has changed since"):
                            commits.commit(self.folder, TWO, transient, "test")
                    old = 0 if first else 1
                    self.assertEqual(old + (moment == "clean"), self.people())
                    journal = self.folder / "tree" / "journal.jsonl"
                    self.assertEqual(old + (moment == "clean"), journal.read_text(encoding="utf-8").count("\n") if journal.exists() else 0)
                    person("Vera Ash", self.folder)
                    self.assertEqual(old + (moment == "clean") + 1, self.people())
                    shutil.rmtree(self.folder)
                    self.folder.mkdir()

    def test_a_list_from_somewhere_else_moves_nothing(self):
        other = self.folder.parent / "other.md"
        other.write_text("original", encoding="utf-8")
        safe = self.folder / ".before"
        safe.mkdir()
        (safe / "0").write_text("replacement", encoding="utf-8")
        (safe / "1").symlink_to(other)
        (self.folder / "family.md").write_text("as it was", encoding="utf-8")
        for files in ('{"../other.md": "0"}', '{"stories/a.md": "../../other.md"}', '{"stories/a.md": "5"}', '{"family.md": 0}', '{"family.md": "1"}', '{"notes.txt": "0"}', "no list"):
            with self.subTest(files):
                (safe / "whole").write_text(f'{{"files": {files}}}', encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "nothing was changed"):
                    commits.commit(self.folder, TWO, self.base, "test")
                self.assertEqual(("original", "as it was", []), (other.read_text(encoding="utf-8"), (self.folder / "family.md").read_text(encoding="utf-8"), self.stories()))

    def test_links_lead_nowhere(self):
        other = self.folder.parent / "other"
        (other / "before").mkdir(parents=True)
        (other / "keep").write_text("original", encoding="utf-8")
        person("Lina Elm", self.folder)
        base = together.revision(self.folder)
        for name in (".before", "stories", "tree/.before", "family.md", "changes.jsonl"):
            with self.subTest(name):
                (self.folder / name).symlink_to(other if name != "stories" else ".")
                with self.assertRaises((ValueError, OSError)):
                    commits.commit(self.folder, {"stories/family.md": "A", "family.md": FAMILY}, base, "test")
                (self.folder / name).unlink()
        (self.folder / ".broots").symlink_to(other)
        with self.assertRaisesRegex(ValueError, "link to another place"):
            store.Store(self.folder)
        self.assertEqual(["before", "keep"], sorted(path.name for path in other.iterdir()))
        (self.folder / "tree" / "people.csv.new").symlink_to(other / "keep")
        person("Mira Ash", self.folder)
        self.assertEqual("original", (other / "keep").read_text(encoding="utf-8"))

    def test_a_folder_that_is_not_ours_keeps_its_files(self):
        (self.folder / ".before").mkdir()
        (self.folder / ".before" / "keep").write_text("mine", encoding="utf-8")
        commits.commit(self.folder, TWO, self.base, "test")
        self.assertEqual("mine", (self.folder / ".before" / "keep").read_text(encoding="utf-8"))

    def test_a_hidden_story_is_refused(self):
        with self.assertRaisesRegex(ValueError, "are changed here"):
            commits.commit(self.folder, {"stories/.draft.md": "A"}, self.base, "test")

    @unittest.skipUnless(hasattr(os, "fork"), "no fork here")
    def test_a_copy_of_the_process_does_not_have_the_lock(self):
        real, child = commits.tried, []

        def forked(*args):
            real(*args)
            if not child:
                child.append(os.fork())
                if not child[0]:
                    try:
                        commits.commit(self.folder, {"stories/a.md": "child"}, self.base, "child")
                    except ValueError:
                        os._exit(3)
                    os._exit(0)
        with mock.patch.object(commits, "tried", forked):
            commits.commit(self.folder, {"stories/a.md": "parent"}, self.base, "parent")
        self.assertEqual(3, os.waitpid(child[0], 0)[1] >> 8)
        self.assertEqual(["parent"], [one["why"] for one in commits.logged(self.folder)])

    def test_a_tree_of_an_older_version_that_was_stopped(self):
        person("Lina Elm", self.folder)
        place = self.folder / "tree"
        safe = place / ".before"
        safe.mkdir()
        for name in commits.TREE:
            shutil.copyfile(place / name, safe / name)
        (safe / "whole").touch()
        (place / "people.csv").write_text("half", encoding="utf-8")
        self.assertEqual(["Lina Elm"], [one["name"] for one in tree.Tree.load(place).people])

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

    def test_a_reader_never_sees_a_change_that_is_taken_back(self):
        person("Lina Elm", self.folder)
        real, once = commits.settle, []

        def settle(folder):
            real(folder)
            if not once:
                once.append(1)
                one = multiprocessing.get_context("spawn").Process(target=dies, args=(self.folder, 3, "tree"))
                one.start()
                one.join()
        with mock.patch.object(commits, "settle", settle):
            seen = tree.Tree.load(self.folder / "tree")
        self.assertEqual(["Lina Elm"], [row["name"] for row in seen.people])

    def test_a_save_of_0_11_that_was_only_not_cleaned_up_is_kept(self):
        place, safe = self.folder / "tree", self.folder / "tree" / ".before"
        for gone in (("people.csv",), ("journal.jsonl",), (), commits.TREE):
            shutil.rmtree(place, ignore_errors=True)
            person("Lina Elm", self.folder)
            old = {name: (place / name).read_bytes() for name in commits.TREE}
            person("Mira Ash", self.folder)
            safe.mkdir()
            for name in commits.TREE:
                if name not in gone:
                    (safe / name).write_bytes(old[name])
            (safe / "whole").touch()
            with self.subTest(gone):
                self.assertEqual(["Lina Elm", "Mira Ash"], [row["name"] for row in tree.Tree.load(place).people])
                self.assertFalse(safe.exists())

    def test_half_an_imported_file_is_written_again(self):
        one = tree.Tree(self.folder / "tree")
        name = one.keep(b"0 HEAD\n0 TRLR\n")
        (self.folder / "tree" / "imports" / name).write_bytes(b"0 HE")
        self.assertEqual(name, one.keep(b"0 HEAD\n0 TRLR\n"))
        self.assertEqual(b"0 HEAD\n0 TRLR\n", (self.folder / "tree" / "imports" / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
