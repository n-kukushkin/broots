"""Draw docs/images/letter.png, continue.png and demo.gif from what the program really prints: python3 ci/pictures.py CHROME [FFMPEG]

The invented family of examples/ancona-rosario is copied, a letter goes through all its steps, and the answers of the program are set in a page that
Chrome photographs. The words for people stand in SAY and in talk(); the facts between them come from the program. The film shows these two pictures, a
conversation from docs/SCENARIOS.md and the pictures of the book that lie in docs/images; it needs ffmpeg. Look at the pictures afterwards, then run ci/check.py --images. When the program says something else, draw them again.
"""
import html
import io
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import date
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
.head{color:#fbf3e2;font-size:30px;margin:0 0 22px}.you{background:#e9dfc8;border-radius:18px 18px 4px 18px;padding:14px 22px;margin:0 0 16px auto;max-width:760px;width:fit-content;font-size:22px}
.agent{max-width:900px;border-radius:18px 18px 18px 4px;padding:16px 28px;font-size:21px}.agent ul{margin:0;padding-left:26px}.agent p{margin:10px 0}
.shot{height:440px;overflow:hidden;border-radius:14px;background:#fffdf8;text-align:center}.shot img{height:100%;width:100%;object-position:top}
.note{color:#b9c8cd;font:15px system-ui,sans-serif;margin:20px 0 0}"""

# The states of a letter, said to a person.
SAY = {"proposed": ("Offered", "The agent saw that the record probably exists."), "drafted": ("Written, not sent", "You read the address, the text and the price, if it is known."),
       "approved": ("You said yes", "It counts for this very text. Papers and payment are asked about separately."), "submitted": ("Sent by you, from your own mail", "If you come back after {again}, the agent asks whether they answered.")}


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
    names = [re.search(r"^  state: (\w+)", one, re.M)[1] for one in states]
    again = re.search(r"look again on (\S+?)\.?$", states[-1], re.M)[1]
    day = date.fromisoformat(again)
    again = f"{day.day} {day:%B %Y}"
    steps = "".join(f'<div class="step"><b>{SAY[name][0]}</b><span class="small">{SAY[name][1].format(again=again)}</span></div>' for name in names)
    return f"""<p class="head">When a record is not online</p><div class="row"><div class="card"><h2>Your letter to the Town Hall of Montevago Alto</h2>
<p class="small">It goes out in Italian. This is the translation for you.</p><p>{html.escape(LETTER).replace(chr(10) * 2, '</p><p>')}</p></div>
<div class="card" style="flex:.85"><h2>Nothing leaves without your yes</h2>{steps}</div></div><p class="note">Invented family. The steps are those that broots keeps; it cannot send anything by itself.</p>"""


def going_on(folder):
    parts = {part.split("\n", 1)[0]: [html.escape(line.removeprefix("- ")) for line in part.split("\n")[1:]] for part in run(brief, folder).split("\n\n") if "\n" in part}
    ancestors = next(name for name in parts if name.startswith("ANCESTORS"))
    everybody = " ".join(parts[ancestors])
    maybe = everybody.count("(open)")
    found = len(re.findall(r"P-\d+", everybody)) - maybe
    against = "".join(f"For one of them, {html.escape(name)}, a source speaks against the link. " for name in re.findall(r"P-\d+ ([^;(:]+?) \(disputed\)", everybody))
    asks = "".join(f"<li>{line}</li>" for line in parts["OPEN QUESTIONS"])
    return f"""<p class="head">A year later</p>{you("Continue.")}<div class="card agent"><p>You wanted to know: <b>{parts["QUESTION"][0].split("? ")[0].rstrip("?")}?</b></p>
<p>We have {found} ancestors of {html.escape(ancestors.split(" ", 3)[3])}. {against}{maybe} more is only possible. Still open:</p><ul>{asks}</ul><p>Next I would look for this: <b>{parts["NEXT STEP"][0]}</b> Shall I?</p></div>
<p class="note">Invented family. The facts are from the page that broots makes for an agent that comes back; the conversation is an example.</p>"""


def you(text):
    return f'<p class="you">{text}</p>'


def talk(folder):
    return f"""<p class="head">Start with anything. Even just a name.</p>{you("I want to know the history of my great-grandfather. I know only his name and roughly where he lived.")}
<div class="card agent"><p>Was he the father of your grandfather or of your grandmother? What was the name of his child? Where did he live, and when?</p>
<p>&ldquo;I don&rsquo;t know&rdquo; is fine. Look at home for the birth certificate of that grandparent: it usually names both parents.</p></div>
<p class="note">From a trial with an invented family, shortened.</p>"""


def shown(title, picture, fit="contain"):
    return lambda folder: f"""<p class="head">{title}</p><div class="shot"><img src="{(ROOT / "docs/images" / picture).as_uri()}" style="object-fit:{fit}"></div><p class="note">Invented family. A page of the book that broots made.</p>"""


def photograph(place, name, body, width, height, target):
    page = Path(place) / f"{name}.html"
    page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><style>{STYLE}</style><body>{body}</body>', encoding="utf-8")
    subprocess.run([sys.argv[1], "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", f"--user-data-dir={place}/profile", f"--window-size={width},{height}",
                    f"--screenshot={target}", page.as_uri()], check=True, capture_output=True, timeout=90)


def main():
    images = ROOT / "docs/images"
    film = [("talk", talk), ("disagree", shown("Two papers disagree. Both stay visible.", "disagree.png")), ("letter", letter), ("continue", going_on),
            ("tree", shown("The family, seen from the reader", "tree.png")), ("story", shown("And a book of stories", "story.png", "cover"))]
    with tempfile.TemporaryDirectory() as place:
        frames = []
        for name, make in film:
            folder = Path(place) / name
            shutil.copytree(ROOT / "examples" / "ancona-rosario", folder)
            frames.append(Path(place) / f"{name}.png")
            photograph(place, name, make(folder), 1280, 640, frames[-1])
            if name in ("letter", "continue"):
                shutil.copy(frames[-1], images / f"{name}.png")
        if len(sys.argv) > 2:
            order = Path(place) / "order.txt"
            order.write_text("".join(f"file '{one}'\nduration 4\n" for one in frames) + f"file '{frames[-1]}'\n", encoding="utf-8")
            subprocess.run([sys.argv[2], "-y", "-f", "concat", "-safe", "0", "-i", str(order), "-vf", "fps=1,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none",
                            str(images / "demo.gif")], check=True, capture_output=True, timeout=120)


if __name__ == "__main__":
    main()
