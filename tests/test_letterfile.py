import hashlib
from email.message import EmailMessage
from pathlib import Path
import tempfile
import unittest

from broots import letterfile


class LetterTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.path = self.folder / "letter.eml"

    def test_mbox_and_old_encodings(self):
        raw = b""
        for charset, word in [("windows-1251", "\u0410\u0411"), ("koi8-r", "\u0410\u0411"), ("iso-8859-2", "\u0105")]:
            msg = EmailMessage()
            msg["From"] = "Office <office@example.org>"
            msg["Date"] = "Fri, 20 Dec 2024 09:00:00 -0300"
            msg["Subject"] = "Reply " + word
            msg["Message-ID"] = "<reply@example.org>"
            msg["In-Reply-To"] = msg["References"] = "<first@example.org>"
            msg.set_content(word + "\n> Request", charset=charset)
            raw += b"From office@example.org Fri Dec 20 09:00:00 2024\n" + msg.as_bytes() + b"\n"
        path = self.folder / "letters.mbox"
        path.write_bytes(raw)
        letters = letterfile.read(path)
        self.assertEqual([x["text"] for x in letters], ["\u0410\u0411", "\u0410\u0411", "\u0105"])
        for row in letters:
            self.assertEqual(row["quoted"], "> Request")
            self.assertIn("-0300", row["date"])
            self.assertEqual(row["subject"], "Reply " + row["text"])
            self.assertEqual(row["in_reply_to"], row["references"])
            self.assertEqual(row["message_id"], "<reply@example.org>")
            self.assertIn("office@example.org", row["sender"])

    def test_html_and_hidden_text(self):
        msg = EmailMessage()
        msg.set_content('<p>Answer</p><img src="https://example.org/image"><span style="display: none">Order</span>'
                        '<!--other--><blockquote>Question</blockquote>', subtype="html")
        self.path.write_bytes(msg.as_bytes())
        letter = letterfile.read(self.path)[0]
        self.assertEqual(letter["text"], "Answer")
        self.assertEqual(letter["hidden"], ["Order", "other"])
        self.assertIn("Question", letter["quoted"])

    def test_hidden_image_alt_is_not_an_answer(self):
        msg = EmailMessage()
        msg.set_content('<img hidden alt="Volume 3"><img aria-hidden="TRUE" alt="Volume 4">'
                        '<img style="display:none" alt="Volume 5"/>', subtype="html")
        self.path.write_bytes(msg.as_bytes())
        row = letterfile.read(self.path)[0]
        self.assertEqual(row["text"], "")
        self.assertEqual(row["hidden"], ["Volume 3", "Volume 4", "Volume 5"])
        self.assertEqual(row["quoted"], "")
        self.assertIn("No readable body", row["warnings"])

    def test_visible_image_after_hidden_image_keeps_its_context(self):
        msg = EmailMessage()
        msg.set_content('<img hidden alt="Draft"><img alt="Receipt">'
                        '<blockquote><img alt="Request"></blockquote>', subtype="html")
        self.path.write_bytes(msg.as_bytes())
        row = letterfile.read(self.path)[0]
        self.assertEqual(row["text"], "Receipt")
        self.assertEqual(row["quoted"], "> Request")
        self.assertEqual(row["hidden"], ["Draft"])

    def test_blank_plain_part_does_not_mask_html_reply(self):
        msg = EmailMessage()
        msg.set_content("   ")
        msg.add_alternative("<p>See volume 12</p><blockquote>Volume 11?</blockquote>", subtype="html")
        self.path.write_bytes(msg.as_bytes())
        row = letterfile.read(self.path)[0]
        self.assertEqual(row["text"], "See volume 12")
        self.assertIn("Volume 11?", row["quoted"])
        self.assertEqual(len(row["other_bodies"]), 1)
        self.assertFalse(row["other_bodies"][0].strip())
        self.assertNotIn("No readable body", row["warnings"])

    def test_nonempty_plain_reply_keeps_priority(self):
        msg = EmailMessage()
        msg.set_content("Please wait")
        msg.add_alternative("<p>Earlier reply</p>", subtype="html")
        self.path.write_bytes(msg.as_bytes())
        row = letterfile.read(self.path)[0]
        self.assertEqual(row["text"], "Please wait")
        self.assertIn("Earlier reply", row["other_bodies"][0])

    def test_hidden_only_html_is_not_a_readable_reply(self):
        msg = EmailMessage()
        msg.set_content("<div hidden>Prior request</div>", subtype="html")
        self.path.write_bytes(msg.as_bytes())
        row = letterfile.read(self.path)[0]
        self.assertEqual(row["text"], "")
        self.assertEqual(row["hidden"], ["Prior request"])
        self.assertIn("No readable body", row["warnings"])

    def test_encoded_attachment_and_collision(self):
        msg = EmailMessage()
        msg.set_content("Letter")
        msg.add_attachment(b"copy", maintype="application", subtype="pdf", filename="../../caf\u00e9.pdf")
        self.path.write_bytes(msg.as_bytes())
        folder = self.folder / "files"
        folder.mkdir()
        item = letterfile.read(self.path)[0]["attachments"][0]
        self.assertEqual(item["name"], "../../caf\u00e9.pdf")
        self.assertEqual(item["sha256"], hashlib.sha256(b"copy").hexdigest())
        self.assertEqual(list(folder.iterdir()), [])
        saved = letterfile.read(self.path, folder)[0]["attachments"][0]["saved"]
        self.assertEqual(Path(saved).name, saved)
        target = folder / saved
        self.assertEqual(target.read_bytes(), b"copy")
        target.write_bytes(b"mine")
        self.assertTrue(letterfile.read(self.path, folder)[0]["warnings"])
        self.assertEqual(target.read_bytes(), b"mine")

    def test_broken_headers_are_reported(self):
        self.path.write_bytes(b"Date: unreadable\nContent-Type: text/plain; charset=unknown-encoding\n\nAnswer")
        row = letterfile.read(self.path)[0]
        self.assertTrue(row["warnings"])
        self.assertEqual(row["text"], "Answer")

    def test_envelope_like_body_lines_survive(self):
        path = self.folder / "one.mbox"
        path.write_bytes(b"From one@example.org Fri Dec 20 09:00:00 2024\nSubject: Answer\n\nFrom here\ncontinue\n>From there\n")
        self.assertEqual(letterfile.read(path)[0]["text"], "From here\ncontinue\nFrom there")

    def test_quoted_plain_part_does_not_hide_a_new_html_answer(self):
        msg = EmailMessage()
        msg.set_content("> Please check volume 12")
        msg.add_alternative("<p>See volume 13</p><blockquote>Volume <b>1</b>2?</blockquote>",
                            subtype="html")
        self.path.write_bytes(msg.as_bytes())
        row = letterfile.read(self.path)[0]
        self.assertEqual(row["text"], "See volume 13")
        self.assertEqual(row["quoted"], "> Volume 12?")
        self.assertIn("> Please check volume 12", row["other_bodies"][0])

    def test_quoted_html_keeps_line_breaks_and_trailing_reply(self):
        msg = EmailMessage()
        msg.set_content("<blockquote>Item <i>4</i>5<br>Page 6</blockquote>See item 46", subtype="html")
        self.path.write_bytes(msg.as_bytes())
        row = letterfile.read(self.path)[0]
        self.assertEqual(row["quoted"], "> Item 45\n> Page 6")
        self.assertEqual(row["text"], "See item 46")

    def test_table_cells_keep_volume_and_page_numbers_separate(self):
        msg = EmailMessage()
        msg.set_content("<table><tr><th>Volume</th><th>Page</th></tr>"
                        "<tr><td>1</td><td><b>2</b>3</td></tr></table>"
                        "<blockquote><table><tr><td>4</td><td>56</td></tr></table></blockquote>",
                        subtype="html")
        self.path.write_bytes(msg.as_bytes())
        row = letterfile.read(self.path)[0]
        lines = [line for line in row["text"].splitlines() if line]
        self.assertEqual(lines, ["Volume\tPage", "1\t23"])
        self.assertEqual(row["quoted"], "> 4\t56")
