"""Agent-supplied labels stay local to one edition."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from broots import book, book_labels, family

FAMILY = Path(__file__).resolve().parents[1] / "examples/ancona-rosario/family.md"


class BookLabelsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "edition.html"
        self.labels = Path(tmp.name) / "labels.json"
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(book.main(["--label-template"]), 0)
        self.data = json.loads(output.getvalue())

    def build(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return book.main(["--family", str(FAMILY), "--out", str(self.out), *args])

    def test_one_edition_then_default(self):
        self.data.update(lang="ar", dir="rtl")
        words = self.data["words"]
        words.update(title="My edition", tree="Our tree", born="Birth recorded", private="Keep at home")
        words["kinds"]["children"] = "Young readers"
        words["source_types"]["document"] = "Record sheet"
        words["source_types"]["photograph"] = "Family photograph"
        words["js"]["self"] = "Your page"
        self.labels.write_text(json.dumps(self.data), encoding="utf-8")
        self.assertEqual(self.build("--labels", str(self.labels), "--include-living"), 0)
        page = self.out.read_text(encoding="utf-8")
        for item in ('<html lang="ar" dir="rtl">', "My edition", 'aria-label="Our tree"',
                     "Birth recorded:", "Keep at home", "Young readers", "Your page", "Record sheet"):
            self.assertIn(item, page)
        self.assertEqual(self.build("--labels", str(self.labels)), 0)
        self.assertIn('data-broots-event="birth" data-claim="Birth recorded:', page)
        payload = page.split('id="data">', 1)[1].split("</script>", 1)[0]
        labels = json.loads(payload)["words"]
        self.assertEqual(labels["sections"], "My edition")
        self.assertEqual(labels["document"], "Record sheet")
        self.assertEqual(labels["picture"], "Family photograph")
        before = self.out.read_bytes()
        self.assertEqual(self.build(), 2)
        self.data.update(lang="fr", dir="ltr")
        self.labels.write_text(json.dumps(self.data), encoding="utf-8")
        self.assertEqual(self.build("--labels", str(self.labels)), 2)
        self.assertEqual(before, self.out.read_bytes())
        self.out = self.out.with_name("default.html")
        self.assertEqual(self.build(), 0)
        page = self.out.read_text(encoding="utf-8")
        self.assertIn('<html lang="en">', page)
        self.assertNotIn("My edition", page)

    def test_private_rebuild_requires_its_own_destination(self):
        self.data.update(lang="es-AR")
        self.labels.write_text(json.dumps(self.data), encoding="utf-8")
        for args in ([], ["--labels", str(self.labels)]):
            with self.subTest(args=args):
                self.out = self.out.with_name("translated.html" if args else "default.html")
                self.assertEqual(self.build(*args), 0)
                before = self.out.read_bytes()
                self.assertEqual(self.build(*args, "--include-living"), 2)
                self.assertEqual(self.out.read_bytes(), before)
                self.out = self.out.with_name("private-" + self.out.name)
                self.assertEqual(self.build(*args, "--include-living"), 0)
                self.assertEqual(self.build(*args, "--include-living"), 0)
                self.assertEqual(self.build(*args), 0)
                self.assertEqual(self.build(*args, "--include-living"), 2)

    def test_invalid_labels_leave_previous_book_alone(self):
        self.assertEqual(self.build(), 0)
        before = self.out.read_bytes()
        for changes in (dict(lang="bad tag"), dict(dir="sideways"), dict(words={}),
                        dict(words=dict(self.data["words"], private=" ")),
                        dict(words=dict(self.data["words"], km="{0.x}")),
                        dict(words=dict(self.data["words"], tree="<b>test</b>"))):
            self.labels.write_text(json.dumps(dict(self.data, **changes)), encoding="utf-8")
            self.assertEqual(self.build("--labels", str(self.labels)), 2)
            self.assertEqual(before, self.out.read_bytes())

    def test_source_kinds_and_notes(self):
        words = self.data["words"]
        labels = words["source_types"]
        self.assertEqual(set(labels) | set(book_labels.ALIASES), family.KINDS | {"not stated"})
        labels.update({"index": "Finding aid", "photograph": "Picture", "first-hand memory": "Witness",
                       "not stated": "Unknown kind"})
        for kind, expected in (("INDEX (card 2)", "Finding aid (card 2)"), ("photo", "Picture"),
                               ("first hand memory", "Witness"), ("not stated", "Unknown kind"),
                               ("Custom collection", "Custom collection")):
            self.assertEqual(book_labels.source_type(kind, words), expected)
            self.assertEqual(book_labels.source_type(kind, {}), kind)

    def test_older_translation_needs_only_the_source_types_it_shows(self):
        for key in ("index", "not stated"):
            del self.data["words"]["source_types"][key]
        self.labels.write_text(json.dumps(self.data), encoding="utf-8")
        words = book_labels.read(self.labels)["words"]
        self.assertEqual(book_labels.source_type("photo", words), "photograph")
        with self.assertRaisesRegex(ValueError, "source_types"):
            book_labels.source_type("index (card)", words)
