from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from broots import upstream


class ComponentWatch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.lock = root / "lock.json"
        self.path = root / "decisions.json"
        project = "https://github.com/example/fictional"
        self.lock.write_text(json.dumps({"demo": dict(url=project, version="v1")}))
        self.row = dict(project=project, revision="a" * 40, component="guide",
                        need="find books", decision="defer", reason="local note",
                        test="two editions", reopen="new index")
        self.tags = [dict(name="v2", commit=dict(sha="a" * 40))]
        self.pulls = [dict(number=4, title="Update guide", created_at="2000-01-01",
                           head=dict(sha="b" * 40))]

    def run_watch(self, decisions=True):
        args = ["watch", "demo", "--lock", str(self.lock)]
        if decisions:
            args.extend(["--decisions", str(self.path)])
        out = io.StringIO()
        replies = [io.BytesIO(json.dumps(x).encode()) for x in (self.tags, self.pulls)]
        with patch("urllib.request.urlopen", side_effect=replies) as get, redirect_stdout(out):
            self.assertEqual(upstream.main(args), 0)
            self.assertEqual(get.call_count, 2)
            if not decisions:
                self.assertIn("sort=created", get.call_args.args[0].full_url)
            for call in get.call_args_list:
                self.assertIn("/repos/example/fictional/", call.args[0].full_url)
                self.assertNotIn("local", call.args[0].full_url)
        self.assertNotIn("local note", out.getvalue())
        return json.loads(out.getvalue())

    def test_exact_project_revision_and_latest_row_per_component(self):
        rows = [self.row, dict(self.row, component="table", decision="reject"),
                dict(self.row, decision="adapter"), dict(self.row, project="other")]
        self.path.write_text(json.dumps(rows))
        original = self.lock.read_bytes(), self.path.read_bytes()
        report = self.run_watch()
        self.assertEqual(report["tag_reviews"][0]["decision_rows"], [2, 3])
        self.assertEqual(report["open_pull_requests"][0]["decision_rows"], [])
        self.tags[0]["commit"]["sha"] = "c" * 40
        self.pulls[0]["head"]["sha"] = "a" * 40
        report = self.run_watch()
        self.assertEqual(report["tag_reviews"][0]["decision_rows"], [])
        self.assertEqual(report["open_pull_requests"][0]["decision_rows"], [2, 3])
        self.assertEqual(original, (self.lock.read_bytes(), self.path.read_bytes()))

    def test_default_output_stays_unchanged(self):
        self.assertEqual(self.run_watch(False), dict(pinned="v1", latest_tags=["v2"],
                         open_pull_requests=[dict(number=4, title="Update guide", created="2000-01-01")]))

    def test_invalid_history_stops_before_network(self):
        for raw in ('{}', '[{"revision":"a","revision":"b"}]',
                    json.dumps([dict(self.row, reason=" ")]), json.dumps([dict(self.row, revision="a")])):
            self.path.write_text(raw)
            with patch("urllib.request.urlopen") as get, redirect_stderr(io.StringIO()):
                self.assertEqual(upstream.main(["watch", "demo", "--lock", str(self.lock),
                                                "--decisions", str(self.path)]), 1)
                get.assert_not_called()

    def test_missing_head_is_not_an_empty_review(self):
        self.path.write_text("[]")
        self.pulls[0]["head"] = None
        with self.assertRaises(upstream.UpstreamError), patch("urllib.request.urlopen", side_effect=[
                io.BytesIO(json.dumps(x).encode()) for x in (self.tags, self.pulls)]):
            upstream.watch("demo", upstream.read_lock(self.lock)["demo"], decisions=self.path)

    def test_review_checks_recent_activity_and_reports_unread_pages(self):
        self.path.write_text("[]")
        for tags_more, pulls_more in ((True, False), (False, True), (True, True), (False, False)):
            with self.subTest(tags=tags_more, pulls=pulls_more):
                replies = []
                for rows, more in ((self.tags, tags_more), (self.pulls, pulls_more)):
                    response = io.BytesIO(json.dumps(rows).encode())
                    link = '<https://example.org/last>; rel="last"'
                    if more:
                        link += ', <https://example.org/next>; rel="next"'
                    response.headers = {"Link": link}
                    replies.append(response)
                with patch("urllib.request.urlopen", side_effect=replies) as get:
                    result = upstream.watch("demo", {"url": self.row["project"], "version": "v1"},
                                            limit=1, decisions=self.path)
                self.assertEqual(get.call_count, 2)
                self.assertIn("sort=updated&direction=desc&per_page=1", get.call_args.args[0].full_url)
                self.assertEqual(result["more_pages"], {"tags": tags_more, "open_pull_requests": pulls_more})
