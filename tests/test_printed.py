from pathlib import Path
import unittest
from unittest.mock import patch

from broots import printed


class PrintedTest(unittest.TestCase):
    def test_no_engine(self):
        with patch.object(printed.shutil, "which", return_value=None):
            self.assertFalse(printed.engines()["available"])
            with self.assertRaisesRegex(ValueError, "Install Tesseract"):
                printed.read(__file__, ["eng"])

    def test_local_reader(self):
        data = """level page_num block_num par_num line_num word_num left top width height conf text
1 1 0 0 0 0 0 0 100 200 -1 -
4 1 1 1 1 0 10 20 70 10 -1 -
5 1 1 1 1 1 10 20 25 10 91 The
5 1 1 1 1 2 40 20 40 10 85 gate
4 1 2 1 1 0 10 80 70 10 -1 -
5 1 2 1 1 1 10 80 25 10 90 End""".replace(" ", "\t")
        with patch.object(printed.sys, "platform", "linux"), patch.object(printed.shutil, "which", return_value="yes"), \
                patch.object(printed, "_run", side_effect=["Test 1", "Languages:\neng", data]) as run:
            result = printed.read(__file__, ["eng"])
            self.assertIn(str(Path(__file__).resolve()), run.call_args.args[0])
        self.assertEqual(result["version"], "Test 1")
        self.assertEqual(result["lines"][0]["box"], [0.1, 0.1, 0.7, 0.05])
        self.assertEqual([line["text"] for line in result["lines"]], ["The gate", "End"])
        self.assertTrue(result["machine_reading"])
        self.assertEqual(result["lines"][0]["word_confidence"], [0.91, 0.85])
        with self.assertRaisesRegex(ValueError, "one page"):
            printed._tsv(data.replace("1\t1\t0", "1\t2\t0", 1))

    def test_blank_page_requires_a_valid_page_record(self):
        header = "level page_num block_num par_num line_num word_num left top width height conf text".replace(" ", "\t") + "\n"
        page = "1 1 0 0 0 0 0 0 100 200 -1 ".replace(" ", "\t") + "\n"
        line = "4 1 1 1 1 0 10 20 70 10 -1 ".replace(" ", "\t") + "\n"
        word = "5 1 1 1 1 1 10 20 25 10 91 Read".replace(" ", "\t")
        self.assertEqual(printed._tsv(header + page), [])
        for data in ("", header, header + line, header + page.replace("100", "0"),
                     header + page + word, header + page + line + word[:-5], header + page + page):
            with self.subTest(data=data), self.assertRaises(ValueError):
                printed._tsv(data)

    def test_vision_and_unknown_languages(self):
        info = dict(available={"vision": dict(version="Test", languages=["en-US"])})
        with patch.object(printed, "engines", return_value=info), patch.object(printed, "_vision", return_value=[]) as read:
            with self.assertRaisesRegex(ValueError, "en-US"):
                printed.read(__file__, ["unknown"])
            read.assert_not_called()
            self.assertEqual(printed.read(__file__, ["en-US"])["engine"], "vision")
