import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from broots import inventory
from letters import cyr

TREE = """0 HEAD
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Ada /Sample/
1 BIRT
2 SOUR @S1@
0 @I2@ INDI
1 NAME Boris /Sample/
0 @F1@ FAM
0 @S1@ SOUR
1 TITL Invented register
0 TRLR
"""


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / "archive"
        self.root.mkdir()

    def put(self, name, data=b"x"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
        return path

    def report(self):
        return inventory.inventory(str(self.root))

    def test_call_numbers_and_years(self):
        for name in (cyr("~f~. 12 ~op~. 3 ~d~. 45.jpg"), cyr("~f~12_~op~3_~d~45.jpg"), cyr("~fond~ 12 ~opis^~ 3 ~delo~ 45.pdf"),
                     cyr("~GATO~-900-7-31_leaf.png"), cyr("~DAOO~ 901-8-4.djvu"), "fond 12 opis 3.jpg", "RGADA 902-3-7.tif"):
            self.assertIn("call number", inventory.references(name), name)
        for name in ("birth 1868.jpg", "1868_register.jpg"):
            self.assertEqual(inventory.references(name), ("year",), name)
        for name in ("IMG_20240315_1200.jpg", "holiday 12-3-4.jpg", "scan 218687.jpg", cyr("~graf~ 12 ~op~ 3.jpg")):
            self.assertEqual(inventory.references(name), (), name)

    def test_vague_names(self):
        for name in ("IMG_1234.jpg", "scan (2).pdf", cyr("~Bez imeni~.txt"), "20240315.jpg", cyr("~Skan~_001.png")):
            self.assertTrue(inventory.vague(name), name)
        for name in ("grandmother at school.jpg", "1868.jpg", "scan of birth record.pdf"):
            self.assertFalse(inventory.vague(name), name)

    def test_identical_files_need_identical_content(self):
        big = b"a" * (inventory.HEAD + 10)
        self.put("a.bin", big)
        self.put("copy/b.bin", big)
        self.put("same_size.bin", b"a" * (inventory.HEAD + 9) + b"b")
        groups = self.report()["identical"]
        self.assertEqual([sorted(g["files"]) for g in groups], [["a.bin", os.path.join("copy", "b.bin")]])

    def test_files_of_unique_size_are_not_read(self):
        self.put("one.bin", b"1")
        self.put("two.bin", b"22")
        read = []
        original = inventory.digest
        inventory.digest = lambda path, limit=None: read.append(path) or original(path, limit)
        self.addCleanup(setattr, inventory, "digest", original)
        self.report()
        self.assertEqual(read, [])

    def test_tree_counts(self):
        self.put("family.ged", TREE)
        tree = self.report()["trees"][0]
        self.assertEqual((tree["people"], tree["families"], tree["source records"], tree["people with a source"]),
                         (2, 1, 1, 1))

    def test_tree_in_old_encodings(self):
        self.put("utf16.ged", TREE.replace("Ada", cyr("~Anna~")).encode("utf-16"))
        self.put("cp1251.ged", TREE.replace("Ada", cyr("~Anna~")).encode("cp1251"))
        self.assertEqual([t["people"] for t in self.report()["trees"]], [2, 2])

    def test_broken_tree_and_empty_file_are_reported(self):
        self.put("broken.ged", "not a tree\n")
        self.put("empty.txt", b"")
        report = self.report()
        self.assertEqual([p for p, _ in report["unreadable"]], ["broken.ged"])
        self.assertEqual(report["empty"], ["empty.txt"])

    def test_every_empty_file_is_counted_and_named(self):
        names = [f"page_{n}.jpg" for n in range(1, 8)]
        for name in names:
            self.put(name, b"")
        self.put("letter.txt", "x")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(inventory.main([str(self.root)]), 0)
        text = out.getvalue()
        self.assertIn("Empty files: 7\n" + "".join(f"  {name}\n" for name in names), text)
        self.assertIn("may be damaged copies", text)

    def test_no_advice_about_empty_files_without_them(self):
        self.put("letter.txt", "x")
        self.assertNotIn("damaged copies", inventory.render(self.report()))

    def test_links_are_not_followed(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("x", encoding="utf-8")
        try:
            os.symlink(str(outside), str(self.root / "link"))
        except (OSError, NotImplementedError):
            self.skipTest("no symlinks here")
        report = self.report()
        self.assertEqual(report["files"], 0)
        self.assertEqual(report["skipped"], {"links": 1})

    def test_program_environments_are_not_the_archive(self):
        self.put("tools/env/pyvenv.cfg", "home = x")
        self.put("tools/env/lib/thing.py", "x")
        self.put("letter.txt", "x")
        report = self.report()
        self.assertEqual(report["files"], 1)
        self.assertEqual(report["skipped"], {"program environments": 1})

    def test_changes_nothing(self):
        self.put("family.ged", TREE)
        self.put("scans/IMG_0001.jpg", b"same")
        self.put("scans/IMG_0002.jpg", b"same")

        def state():
            return sorted((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in self.root.rglob("*"))

        before = state()
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(inventory.main([str(self.root)]), 0)
        self.assertEqual(state(), before)
        self.assertIn("Nothing was changed", out.getvalue())
        self.assertIn("Where to start", out.getvalue())

    def test_json(self):
        self.put("notes.txt", "x")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(inventory.main([str(self.root), "--json"]), 0)
        data = json.loads(out.getvalue())
        self.assertEqual(data["kinds"]["text"]["files"], 1)
        self.assertTrue(data["advice"])

    def test_missing_folder(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(inventory.main([str(self.root / "nowhere")]), 2)


if __name__ == "__main__":
    unittest.main()
