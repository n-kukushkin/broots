"""Draw docs/images/letter.png and continue.png from what the program really prints: python3 ci/pictures.py CHROME

The invented family of examples/ancona-rosario is copied, a letter goes through all its steps, and the answers of the program are set in a page that
Chrome photographs. Look at the pictures afterwards, then run ci/check.py --images. When the program says something else, draw them again.
"""
import html
import io
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from broots import brief, inquiry  # noqa: E402

LETTER = """Dear Sir or Madam,

I am looking for the marriage of Luigi Bellandi and Assunta Neri, probably in Montevago Alto between 1880 and 1888. A scan of the whole entry would be best.

Please tell me first what a search costs, and which documents you need from me."""
# In the picture stands only the translation. The program keeps both.
ITALIAN = "Gentile ufficio, cerco il matrimonio di Luigi Bellandi e Assunta Neri, celebrato probabilmente a Montevago Alto tra il 1880 e il 1888."
STYLE = """*{box-sizing:border-box}body{margin:0;background:#1f3a44;color:#23262c;font:19px/1.45 Georgia,serif;padding:44px 56px;width:1280px}
.row{display:flex;gap:28px;align-items:stretch}.card{background:#fffdf8;border-radius:16px;padding:26px 30px;flex:1}h2{font-size:22px;margin:0 0 12px}
.small{font:15px/1.45 system-ui,sans-serif;color:#5d6670}.said{background:#e9dfc8;border-radius:14px;padding:12px 18px;margin:0 0 12px;display:inline-block}
.step{border-left:4px solid #e8b04a;padding:2px 0 14px 18px;margin:0}.step b{display:block}pre{font:14.5px/1.5 ui-monospace,Menlo,monospace;white-space:pre-wrap;margin:0}
.head{color:#fbf3e2;font-size:30px;margin:0 0 22px}.note{color:#b9c8cd;font:15px system-ui,sans-serif;margin:20px 0 0}"""


def run(program, folder, *words):
    out = io.StringIO()
    with redirect_stdout(out):
        if program.main(["--case", str(folder), *words]):
            raise SystemExit(f"{words}: the program refused")
    return out.getvalue().strip()


def letter(folder):
    (folder / "it.txt").write_text(ITALIAN, encoding="utf-8")
    (folder / "en.txt").write_text(LETTER, encoding="utf-8")
    run(inquiry, folder, "propose", "--about", "P-4", "--record", "marriage", "--wanted", "marriage of Luigi Bellandi and Assunta Neri", "--place", "Montevago Alto", "--period", "between 1880 and 1888",
        "--question", "Who were the parents of Luigi?", "--office", "Town Hall of Montevago Alto", "--page", "https://montevago.example/", "--address", "https://montevago.example/records", "--language", "it")
    states = [run(inquiry, folder, "show", "Q-1")]
    run(inquiry, folder, "draft", "Q-1", "--text", str(folder / "it.txt"), "--translation", str(folder / "en.txt"))
    run(inquiry, folder, "note", "Q-1", "checked", "--page", "https://montevago.example/")
    states.append(run(inquiry, folder, "show", "Q-1"))
    run(inquiry, folder, "approve", "Q-1", "sending", "--letter", inquiry.requests(folder)["Q-1"]["letter"], "--words", "Yes, please send this one")
    states.append(run(inquiry, folder, "show", "Q-1"))
    run(inquiry, folder, "note", "Q-1", "submitted", "--how", "from her own mail")
    states.append(run(inquiry, folder, "show", "Q-1"))
    state = [re.search(r"^  state: (.+)$", one, re.M)[1].partition(". ") for one in states]
    said = ["", "", '<span class="small">You: &ldquo;Yes, please send this one&rdquo;</span>', '<span class="small">Sent by you, from your own mail</span>']
    steps = "".join(f'<div class="step"><b>{html.escape(name)}</b><span class="small">{html.escape(more)}</span> {extra}</div>' for (name, _, more), extra in zip(state, said))
    return f"""<p class="head">A record that is not online</p><div class="row"><div class="card"><h2>Your letter to the Town Hall of Montevago Alto</h2>
<p class="small">Goes out in Italian. This is the translation for you.</p><p>{html.escape(LETTER).replace(chr(10) * 2, '</p><p>')}</p></div>
<div class="card" style="flex:.85"><h2>What the program knows about it</h2>{steps}</div></div><p class="note">Invented family. The states are printed by &ldquo;broots request&rdquo;; it cannot send anything by itself.</p>"""


def going_on(folder):
    text = run(brief, folder)
    keep = [part for part in text.split("\n\n") if not part.startswith(("Searches", "Not here"))]
    return f"""<p class="head">&ldquo;Continue.&rdquo;</p><div class="card"><pre>{html.escape((chr(10) * 2).join(keep))}</pre></div>
<p class="note">Invented family. Printed by &ldquo;broots brief&rdquo; from the record, made anew every time.</p>"""


def main():
    with tempfile.TemporaryDirectory() as place:
        for name, make, height in (("continue", going_on, 850), ("letter", letter, 640)):
            folder = Path(place) / name
            shutil.copytree(ROOT / "examples" / "ancona-rosario", folder)
            page = Path(place) / f"{name}.html"
            page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><style>{STYLE}</style><body>{make(folder)}</body>', encoding="utf-8")
            subprocess.run([sys.argv[1], "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", f"--user-data-dir={place}/profile", f"--window-size=1280,{height}",
                            f"--screenshot={ROOT / 'docs/images' / (name + '.png')}", page.as_uri()], check=True, capture_output=True, timeout=90)


if __name__ == "__main__":
    main()
