import contextlib
import io
import json
import unittest
import urllib.error
from unittest import mock

from broots import tasks

ISSUE = {"number": 7, "title": "Country guide: Italy\x1b[2J", "html_url": "https://github.com/n-kukushkin/broots/issues/7", "assignees": [],
         "labels": [{"name": "ready"}, {"name": "country support"}], "comments": 1, "updated_at": "2026-12-29T10:00:00Z",
         "body": "### Goal\r\n\r\nA guide.\r\n\r\n### Done when\r\n\r\nOne search was carried out."}


class TasksTest(unittest.TestCase):
    def run_main(self, *args, answer=None, error=None):
        with mock.patch.object(tasks, "fetch", return_value=answer, side_effect=error) as fetch, \
                mock.patch.object(tasks, "ask", return_value=[]), contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            return tasks.main(list(args)), out.getvalue(), err.getvalue(), fetch

    def test_fields_for_a_program(self):
        code, out, _, fetch = self.run_main("--json", "--label", "country support", answer=[ISSUE, {**ISSUE, "pull_request": {}}])
        self.assertEqual(code, 0)
        fetch.assert_called_with("ready,country support")
        found = json.loads(out)["tasks"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["fields"], {"goal": "A guide.", "done when": "One search was carried out."})
        self.assertEqual(found[0]["labels"], ["country support"])

    def test_text_without_control_characters(self):
        _, out, _, _ = self.run_main(answer=[ISSUE])
        self.assertIn("#7 Country guide: Italy", out)
        self.assertNotIn("\x1b", out)

    def test_an_issue_without_a_form(self):
        self.assertEqual(tasks.task({**ISSUE, "body": None})["fields"], {"text": ""})

    def test_no_access(self):
        error = urllib.error.HTTPError("x", 404, "Not Found", {}, io.BytesIO())
        self.addCleanup(error.close)
        code, _, err, _ = self.run_main(error=error)
        self.assertEqual(code, 2)
        self.assertIn("not public", err)


if __name__ == "__main__":
    unittest.main()
