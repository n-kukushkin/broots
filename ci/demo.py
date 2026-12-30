"""Build the public demonstration in docs/demo from the invented family: python3 ci/demo.py [--pdf CHROME]

The page is what `broots book` makes, plus a line at the top that says what it is. GitHub Pages serves the folder docs.
With --pdf the installed Chrome prints the same book to docs/demo/family-book.pdf.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from broots import book  # noqa: E402

FAMILY = ROOT / "examples" / "ancona-rosario" / "family.md"
TITLE, SUBTITLE = "Three Harbours", "The Bellandi, Ferreyra, Halloran and Lindqvist families"
ABOUT = "A family book made by an AI agent with broots: tree, fan of ancestors, map, timeline, documents. The family is invented."
SITE, REPOSITORY = "https://n-kukushkin.github.io/broots/", "https://github.com/n-kukushkin/broots"
LINE = (f'<div class="demo screen"><b>Demonstration.</b> This family is invented; the book is what <a href="{REPOSITORY}">broots</a> makes. '
        '<a href="family-book.pdf">Download the PDF</a> <a href="https://github.com/n-kukushkin/broots#start">Make your own</a>: open an empty folder in Claude Code or Codex and send '
        '<span class="say"><span>Install broots from https://github.com/n-kukushkin/broots and help me discover my family history.</span> <button type="button" class="copy" aria-live="polite">Copy</button></span></div>')
COPY = """<script>for(const button of document.querySelectorAll(".copy"))button.onclick=async()=>{const line=button.previousElementSibling;let done=true;
try{await navigator.clipboard.writeText(line.textContent)}catch(error){getSelection().selectAllChildren(line);done=document.execCommand("copy")}
button.textContent=done?"Copied":"Select and copy";setTimeout(()=>button.textContent="Copy",2500)}</script>"""
STYLE = "<style>.demo{background:#e8b04a;color:#23262c;padding:.5rem 1rem;text-align:center;font-size:.92rem}.demo a{color:inherit;margin:0 .35rem}.say{display:inline-block;background:#fffdf8;border-radius:.4rem;padding:.2rem .3rem .2rem .7rem;margin:.3rem}.copy{font:600 .85rem system-ui,sans-serif;background:#1f3a44;color:#fbf3e2;border:0;border-radius:.4rem;padding:.35rem .8rem;margin-left:.4rem;cursor:pointer}@media print{.demo{display:none}}</style>"
HEAD = (f'<meta name="description" content="{ABOUT}"><meta property="og:title" content="{TITLE}: a family book made with broots">'
        f'<meta property="og:description" content="{ABOUT}"><meta property="og:type" content="website"><meta property="og:url" content="{SITE}demo/">'
        f'<meta property="og:image" content="{SITE}images/social.png"><meta name="twitter:card" content="summary_large_image">')


def plain():
    record = book.Record(FAMILY)
    with tempfile.TemporaryDirectory() as folder:
        record.write_case(folder)
        return book.Book(book.Case(folder), TITLE, SUBTITLE).html()


def page():
    text = plain().replace('<meta name="robots" content="noindex">', HEAD, 1)
    return text.replace("</head><body>", STYLE + "</head><body>" + LINE, 1).replace("</body>", COPY + "</body>", 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", metavar="CHROME", help="path of Chrome or Chromium")
    args = parser.parse_args()
    folder = ROOT / "docs" / "demo"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(page(), encoding="utf-8")
    if args.pdf:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "book.html"
            source.write_text(plain(), encoding="utf-8")
            subprocess.run([args.pdf, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={temporary}/profile", "--no-pdf-header-footer",
                            f"--print-to-pdf={folder / 'family-book.pdf'}", source.as_uri()], check=True, capture_output=True, timeout=120)
    print(folder)


if __name__ == "__main__":
    main()
