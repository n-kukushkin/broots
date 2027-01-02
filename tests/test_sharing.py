import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from broots import privacy, sharing


class SharingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.terms = self.folder / "terms"
        self.terms.write_text("Sampleton", encoding="utf-8")

    def run_check(self, *files):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = privacy.main(["--sharing", "--terms", str(self.terms), *map(str, files)])
        report = output.getvalue()
        for private in ("Sampleton", "Imaginary", "2015", "0187", str(self.folder)):
            self.assertNotIn(private, report)
        return code, report

    def test_text_and_filename(self):
        path = self.folder / "Sampleton.txt"
        path.write_text("2015-02-03\n42 Imaginary Road\n+1 202 555 0187", encoding="utf-8")
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        for label in ("check the file name", "line 1: possible recent full date",
                      "line 2: possible street address", "line 3: phone number"):
            self.assertIn(label, report)

    def test_private_book_even_without_matching_names(self):
        path = self.folder / "edition.html"
        generator = '<meta name="generator" content="broots book">'
        flag = '<meta content="yes" name="broots-include-living">'
        warning = '<p class="warn">Private copy</p>'
        for page in (generator + warning, flag, generator + flag + warning):
            path.write_text(page, encoding="utf-8")
            code, report = self.run_check(path)
            self.assertEqual(code, 1)
            self.assertEqual(report.count("private book"), 1)
        for page in (generator, warning, generator + '<p>Ordinary edition</p>'):
            path.write_text(page, encoding="utf-8")
            self.assertEqual(self.run_check(path)[0], 0)

    def test_exports_without_the_usual_extension(self):
        book = self.folder / "edition"
        book.write_text('\ufeff<!DOCTYPE html>\n<html><meta name="generator" content="broots book">'
                        '<p class="warn">Private copy</p></html>', encoding="utf-8")
        tree = self.folder / "tree.txt"
        tree.write_bytes(b"0 HEAD\r\n1 CHAR UTF-8\r\n0 @I1@ INDI\r\n1 NOTE Sample\r\n2 CONC ton\r\n0 TRLR\r\n")
        code, report = self.run_check(book, tree)
        self.assertEqual(code, 1)
        self.assertIn("item 1: private book", report)
        self.assertIn("item 2: GEDCOM field: private term", report)
        tree.write_text("Example of a tree\n0 HEAD\n1 NOTE Sample\n2 CONC ton", encoding="utf-8")
        self.assertEqual(self.run_check(tree)[0], 0)

    def test_translated_birth_claim(self):
        path = self.folder / "edition.html"
        path.write_text('<li data-claim="Label: 2015" data-broots-event="birth"></li>\n'
                        '<li data-claim="Label: 1815" data-broots-event="birth"></li>\n'
                        '<li data-claim="Label: 2015" data-broots-event="death"></li>\n'
                        '<li data-claim="Label: 120150" data-broots-event="birth"></li>\n'
                        '<li data-claim="Label: &#x6F2;&#x6F0;&#x6F1;&#x6F5;" data-broots-event="birth"></li>',
                        encoding="utf-8")
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertIn("line 1: possible recent birth", report)
        self.assertIn("line 5: possible recent birth", report)
        self.assertEqual(report.count("possible recent birth"), 2)

    def test_html_including_attributes(self):
        path = self.folder / "book.html"
        path.write_text('<p>Sam<b>ple</b>ton born\n<i>2015</i></p>\n'
                        '<img alt="42 Imaginary R&#111;ad">', encoding="utf-8")
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertIn("line 1: private term", report)
        self.assertIn("line 1: possible recent birth", report)
        self.assertIn("line 3: possible street address", report)

    def test_wrapped_html_attributes_are_checked_separately(self):
        path = self.folder / "chart.html"
        self.terms.write_text("Private Phrase", encoding="utf-8")
        path.write_text('<svg aria-label="Born\n  in 2015"></svg>\n'
                        '<img alt="42 Imaginary&#10;Road">\n'
                        '<a title="Private\n  Phrase">Open</a>', encoding="utf-8")
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertIn("line 1: possible recent birth", report)
        self.assertIn("line 3: possible street address", report)
        self.assertIn("line 4: private term", report)
        self.assertNotIn("Phrase", report)
        path.write_text('<img alt="Born" title="2015">', encoding="utf-8")
        self.assertEqual(self.run_check(path)[0], 0)

    def test_literal_phrases_in_spaced_text_and_accessible_labels(self):
        self.terms.write_text("Sampleton  Lodge\n", encoding="utf-8")
        for name, body in (("reading.txt", "Sampleton\t Lodge"),
                           ("notes.txt", "Sampleton\u202fLodge"),
                           ("map.html", '<img alt="Sampleton&nbsp;Lodge">')):
            path = self.folder / name
            path.write_text(body, encoding="utf-8")
            code, report = self.run_check(path)
            self.assertEqual(code, 1, name)
            self.assertIn("line 1: private term", report)
            self.assertNotIn("Lodge", report)
            self.assertFalse(list(privacy.scan_text(body, privacy.load_terms(self.terms))))
        self.terms.write_text("re:Sampleton  Lodge\n", encoding="utf-8")
        path.write_text("Sampleton Lodge", encoding="utf-8")
        self.assertEqual(self.run_check(path)[0], 0)

    def test_literal_phrase_across_a_wrapped_letter(self):
        path = self.folder / "reply.txt"
        self.terms.write_text("Sampleton Lodge\nWest West", encoding="utf-8")
        path.write_bytes(b"Reply\r\nAt Sampleton  \r\n  Lodge on file\nWest West\nWest")
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertIn("line 2: private term", report)
        self.assertIn("line 4: private term", report)
        self.assertNotIn("Lodge", report)
        self.assertNotIn("line 3:", report)
        path.write_bytes(b"Sampleton\n  \nLodge\nNotSampleton\nLodge")
        self.assertEqual(self.run_check(path)[0], 0)
        self.terms.write_text(r"re:Sampleton\s+Lodge", encoding="utf-8")
        path.write_bytes(b"Sampleton\nLodge")
        self.assertEqual(self.run_check(path)[0], 0)

    def test_private_words_hyphenated_in_machine_text(self):
        (self.folder / "people.csv").write_text("name\nWestmere\n", encoding="utf-8")
        names = sharing.FamilyNames(self.folder)
        path = self.folder / "reading.txt"
        for hyphen in ("-", "\u2010", "\u00ad"):
            body = f"Register\nAda West{hyphen}  \r\n  mere, departed\nWest-\n\nmere\nWest--\nmere"
            path.write_bytes(body.encode())
            self.assertEqual(list(sharing.review(path, [names])), ["line 2: private term"])
            self.assertEqual(path.read_bytes(), body.encode())
        path.write_bytes(b"Sam-\npleton")
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertIn("line 1: private term", report)

    def test_private_word_across_html_line_breaks(self):
        path = self.folder / "reply.html"
        for gap in ("-<br>", "-<br>\n  ", "&#8208;<br/>", "&shy;\n  ", "-\n"):
            path.write_text(f"<p>Sa<b>m{gap}</b>pleton</p>", encoding="utf-8")
            code, report = self.run_check(path)
            self.assertEqual(code, 1, gap)
            self.assertIn("line 1: private term", report)
        for gap in ("-</p><p>", "-<br><br>", "-</td><td>", "<br>"):
            path.write_text(f"Sam{gap}pleton", encoding="utf-8")
            self.assertEqual(self.run_check(path)[0], 0, gap)

    def test_dates(self):
        for value in ("2 March 1916", "03/02/2015", "DOB: 2026", "born in 2000"):
            self.assertTrue(list(sharing.signals(value, [], 2026)), value)
        for value in ("2 March 1915", "born 1850", "2027-01-01", "Box 2015"):
            self.assertFalse(list(sharing.signals(value, [], 2026)), value)

    def test_localized_dates_and_machine_timestamps(self):
        for value in ("2 de Mar de 1916", "2 DE MAR DEL 2015", "2015-03-02T12:34:00Z"):
            self.assertEqual(list(sharing.signals(value, [], 2026)), [(1, "possible recent full date")])
            self.assertFalse(list(privacy.scan_text(value, [])))
        for value in ("2 de Mar de 1915", "2027-03-02T12:34:00Z", "Box 2015-03-02Test"):
            self.assertFalse(list(sharing.signals(value, [], 2026)), value)
        page = self.folder / "story.html"
        page.write_text('<time datetime="2015-03-02T12:34:00Z">Archive</time>\n'
                        '<p>2&nbsp;de <b>Mar</b> de 2015</p>', encoding="utf-8")
        code, report = self.run_check(page)
        self.assertEqual(code, 1)
        for number in (1, 2):
            self.assertIn(f"line {number}: possible recent full date", report)

    def test_no_repository_fallback_or_path_leak(self):
        for args in ([], [self.terms], [self.folder / "Sampleton"]):
            self.assertEqual(self.run_check(*args)[0], 2)

    def test_files_are_numbered_in_argument_order(self):
        first = self.folder / "story.txt"
        first.write_text("Born in 1850", encoding="utf-8")
        self.assertEqual(self.run_check(first)[0], 0)
        second = self.folder / "book.pdf"
        second.write_bytes(b"%PDF-1.7")
        code, report = self.run_check(first, second)
        self.assertEqual(code, 1)
        self.assertIn("item 2: empty or unsupported file", report)
        self.assertEqual(self.run_check(self.folder)[0], 1)

    def test_repository_rules_unchanged(self):
        self.assertFalse(list(privacy.scan_text("2015-02-03, 42 Imaginary Road", [])))

    def test_names_are_local_to_one_family_and_follow_changes(self):
        record = self.folder / "family.md"
        story = self.folder / "story.html"
        story.write_text("<p>Sam<b>ple</b>ton</p>\n<p>Westmere</p>", encoding="utf-8")
        args = ["--sharing", "--family", str(self.folder), str(story)]

        def check(expected):
            log = io.StringIO()
            with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                self.assertEqual(privacy.main(args), expected, log.getvalue())
            self.assertNotIn("Sampleton", log.getvalue())
            self.assertNotIn("Westmere", log.getvalue())
            return log.getvalue()

        check(2)
        record.write_text("## People\n### P-1 Ada Sampleton\n- written as: Ada Westmere\n", encoding="utf-8")
        before = {p: p.read_bytes() for p in self.folder.iterdir()}
        result = check(1)
        for line in (1, 2):
            self.assertIn(f"line {line}: private term", result)
        self.assertEqual(before, {p: p.read_bytes() for p in self.folder.iterdir()})
        record.write_text("## People\n### P-1 Ava Stone\n", encoding="utf-8")
        check(0)
        record.write_text("## People\n", encoding="utf-8")
        check(2)

    def test_family_never_triggers_git_scan(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(privacy.main(["--family", str(self.folder)]), 2)

    def test_unfinished_write_is_not_recovered_by_a_scan(self):
        marker = self.folder / ".before/whole"
        marker.parent.mkdir()
        marker.write_bytes(b"unfinished")
        record = self.folder / "family.md"
        record.write_bytes(b"## People\n### P-1 Ada Sampleton\n")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(privacy.main(["--sharing", "--family", str(self.folder), str(record)]), 2)
        self.assertEqual(marker.read_bytes(), b"unfinished")

    def test_tree_without_record_and_separate_register(self):
        tree = self.folder / "tree"
        tree.mkdir()
        (tree / "people.csv").write_text("person_id,name\nP-1,Ada Sampleton\n", encoding="utf-8")
        (tree / "facts.csv").write_text("kind,value\nNAME,Ada /Westmere/\nNOTE,Unrelated\n", encoding="utf-8")
        names = sharing.FamilyNames(self.folder)
        self.assertTrue(names.search("sampleton"))
        self.assertTrue(names.search("Westmere"))
        self.assertFalse(names.search("Unrelated"))
        case = self.folder / "case"
        case.mkdir()
        (case / "person-register.csv").write_text(
            "person_id,preferred_label,normalized_name_variants\nP-2,May North,Northe\n", encoding="utf-8-sig")
        self.assertTrue(sharing.FamilyNames(self.folder).search("Northe"))
        self.assertTrue(sharing.FamilyNames(case).search("North"))
        self.assertFalse(sharing.FamilyNames(case).search("Westmere"))

    def test_bad_table_cannot_be_hidden_by_a_good_record(self):
        (self.folder / "family.md").write_bytes(b"## People\n### P-1 Ava Stone\n")
        table = self.folder / "people.csv"
        for data in (b"name,name\nA,B", b"person_id,name\nP1", b'name\n"unfinished', b"unknown\nX"):
            table.write_bytes(data)
            with self.assertRaises(ValueError):
                sharing.FamilyNames(self.folder)

    def test_name_details_include_aliases_but_not_notes(self):
        import csv
        import json
        table = self.folder / "facts.csv"
        with table.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["kind", "value", "details"])
            writer.writerow(["NAME", "Anne", json.dumps([
                ["NICK", "Nancy", []], ["ROMN", "Westmere", [["SURN", "Westmoore", []]]],
                ["NOTE", "Unrelated", []]])])
        names = sharing.FamilyNames(self.folder)
        for name in ("Nancy", "Westmere", "Westmoore"):
            self.assertTrue(names.search(name))
        self.assertFalse(names.search("Unrelated"))
        table.write_bytes(b"kind,value,details\nNAME,Anne,[[]]\n")
        with self.assertRaises(ValueError):
            sharing.FamilyNames(self.folder)

    def test_imported_name_translations_are_private_but_place_translations_are_not_names(self):
        from broots import tree
        path = self.folder / "example.ged"
        path.write_bytes(b"0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @I1@ INDI\n"
                         b"1 NAME Alex /Sampleton/\n2 TRAN Alex /Westmere/\n3 LANG en\n"
                         b"3 SPFX Over\n3 SURN Northmere\n2 NOTE Unrelated\n"
                         b"1 BIRT\n2 PLAC Hill\n3 TRAN Hillside\n4 LANG en\n0 TRLR\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(tree.main(["--tree", str(self.folder / "tree"), "import", str(path)]), 0)
        path.unlink()
        names = sharing.FamilyNames(self.folder)
        for word in ("Sampleton", "Westmere", "Over", "Northmere"):
            self.assertTrue(names.search(word), word)
        for word in ("Hillside", "Unrelated", "en"):
            self.assertFalse(names.search(word), word)

    def test_notebook_coverage_or_closed_failure(self):
        import json
        from importlib.util import find_spec
        (self.folder / "family.md").write_bytes(b"## People\n### P-1 Ava Stone\n")
        path = self.folder / "notebook.json"
        path.write_text(json.dumps({
            "format": "broots.notebook/1", "adapters": {}, "dependencies": [],
            "records": [
                dict(kind="person", id="P1", fields=dict(label="May Sampleton", variants="Westmere")),
                dict(kind="identity", id="I1", fields=dict(person="P1", state="open", name="Northe")),
                dict(kind="question", id="Q1", fields=dict(state="open", text="Unrelated"))]
        }), encoding="utf-8")
        if find_spec("broots.notebook") is None:
            with self.assertRaisesRegex(ValueError, "unavailable"):
                sharing.FamilyNames(self.folder)
        else:
            names = sharing.FamilyNames(self.folder)
            for word in ("Sampleton", "Westmere", "Northe", "Stone"):
                self.assertTrue(names.search(word))
            self.assertFalse(names.search("Unrelated"))
        path.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            sharing.FamilyNames(self.folder)

    def test_family_review_catches_missing_and_added_latin_accents(self):
        table = self.folder / "people.csv"
        table.write_text("name\nCard\u00e9nova\nWestmere\n", encoding="utf-8")
        page = self.folder / "story.html"
        page.write_text("<p>CARDENOVA</p>\n<p>Westm&eacute;re</p>\n<p>Cardenovas</p>", encoding="utf-8")
        log = io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            self.assertEqual(privacy.main(["--sharing", "--family", str(self.folder), str(page)]), 1)
        report = log.getvalue()
        self.assertIn("line 1: private term", report)
        self.assertIn("line 2: private term", report)
        self.assertNotIn("line 3:", report)
        self.assertNotIn("card", report.casefold())
        self.assertEqual(table.read_text(encoding="utf-8"), "name\nCard\u00e9nova\nWestmere\n")

    def test_optional_marks_do_not_split_names_into_fragments(self):
        table = self.folder / "people.csv"
        story = self.folder / "story.html"
        for plain, marked in (("\u0646\u0648\u0631", "\u0646\u064f\u0640\u0648\u0631"),
                              ("\u05e9\u05dc\u05d5\u05dd", "\u05e9\u05b8\u05c1\u05dc\u05d5\u05b9\u05dd")):
            for source, printed in ((plain, marked), (marked, plain)):
                with self.subTest(source=source):
                    table.write_text("name\n" + source + "\n", encoding="utf-8")
                    story.write_text(f"<p>{printed}</p>\n<p>{plain[0]}</p>\n<p>{plain * 2}</p>", encoding="utf-8")
                    names = sharing.FamilyNames(self.folder)
                    self.assertEqual(list(sharing.review(story, [names])), ["line 1: private term"])
                    self.assertEqual(names.names, {plain})

    def test_gedcom_writer_can_split_a_private_word(self):
        from broots import gedcom
        path = self.folder / "tree.GED"
        note = gedcom.Node("NOTE", "x" * 195 + " Sampleton")
        data = gedcom.write([gedcom.Node("HEAD"), gedcom.Node("INDI", kids=[note]), gedcom.Node("TRLR")])
        self.assertIn(b"Samp\n2 CONC leton", data)
        path.write_bytes(data)
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertIn("GEDCOM field: private term", report)
        self.assertEqual(path.read_bytes(), data)

    def test_gedcom_fields_stay_separate(self):
        path = self.folder / "tree.gedcom"
        header = b"0 HEAD\r0 @I1@ INDI\r1 NOTE Sam"
        for gap in (b"2 CONT ", b"1 NOTE Other\r2 CONC "):
            path.write_bytes(header + b"\r" + gap + b"pleton\r0 TRLR")
            self.assertEqual(self.run_check(path)[0], 0)
        path.write_bytes(header + b"\r2 CONC ple\r2 CONC ton\r0 TRLR")
        self.assertIn("GEDCOM field: private term", self.run_check(path)[1])
        path.write_bytes(b"1 NOTE Sam\n2 CONC pleton")
        self.assertIn("incomplete GEDCOM scan", self.run_check(path)[1])
