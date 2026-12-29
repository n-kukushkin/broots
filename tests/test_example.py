import contextlib
import io
import re
import unittest
from pathlib import Path

from broots import impact

ROOT = Path(__file__).resolve().parent.parent


class ExampleTest(unittest.TestCase):
    def test_example_shows_the_open_link(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            impact.main(["--case-dir", str(ROOT / "examples" / "gavrilov"), "--root", "P-0001"])
        self.assertIn("R-0005", out.getvalue())

    def test_local_links_in_documents_exist(self):
        missing = []
        for path in ROOT.rglob("*.md"):
            for link in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", path.read_text(encoding="utf-8")):
                if not re.fullmatch(r"[PS]-\d+", link) and not (path.parent / link).exists():
                    missing.append(f"{path.relative_to(ROOT)}: {link}")
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
