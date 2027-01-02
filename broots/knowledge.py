"""Which guides, programs and catalogues can help with this question? One sentence is enough.

Knowledge of a country or an era lives in modules: folders of plain guides with a file broots-module.json that says
when each guide is useful. broots reads that file, opens only the guides that fit the question and never the whole library.
A module can be a separate project of somebody else. How to write one: docs/MODULES.md in the broots repository.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

from . import upstream
from .family import Record, every, first

HERE = Path(__file__).resolve().parent
SHIPPED = HERE / "modules"  # what broots knows about projects that have no broots-module.json of their own
MANIFEST = "broots-module.json"
MOST = 5  # guides for one question: the rest of the context belongs to the case
SAFE = re.compile(r"[\w][\w./-]*")  # these names are printed inside commands
MANIFEST_WORDS = {"format", "name", "title", "about", "languages", "places", "unless", "guides", "finder", "look_for_new", "ignore"}
GUIDE = {"require_both", "file", "use", "section", "places", "topics", "years", "programs", "base", "anywhere"}


def home():
    return Path(os.environ.get("BROOTS_HOME") or Path.home() / ".broots")


def fold(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return " ".join(re.findall(r"[^\W_]+(?:[.-][^\W_]+)*", "".join(c for c in text if not unicodedata.combining(c))))


def found(terms, text):
    """The terms that stand in the folded text. A term of up to four letters must be the whole word, a longer one its beginning."""
    hits = []
    for term in terms:
        word = fold(term)
        if word and re.search(rf"(?<![^\W_]){re.escape(word)}" + (r"(?![^\W_])" if len(word) < 5 else ""), text):
            hits.append(term)
    return hits


# ---- modules ----

class Module:
    def __init__(self, folder, manifest, source, programs=False):
        self.folder, self.source, self.programs = folder, source, programs  # folder is None until it is downloaded
        self.data = manifest
        self.name, self.title = manifest["name"], manifest.get("title", manifest["name"])
        self.guides, self.places = manifest.get("guides", []), manifest.get("places", [])

    def problems(self):
        """What the manifest promises and the folder does not have."""
        wrong = shape(self.data)
        if wrong or self.folder is None:
            return wrong
        for guide in self.guides:
            path = inside(self.folder, guide["file"])
            if path is None or not path.is_file():
                wrong.append(f"{guide['file']}: there is no such guide")
            elif guide.get("section") and not part(path, guide["section"]):
                wrong.append(f"{guide['file']}: there is no section that begins with \"{guide['section']}\"")
            wrong += [f"{one}: there is no such program" for one in guide.get("programs", []) if not (inside(self.folder, one) or Path("/nowhere")).is_file()]
        finder = self.data.get("finder")
        if finder and not (inside(self.folder, finder["program"]) or Path("/nowhere")).is_file():
            wrong.append(f"{finder['program']}: there is no such program")
        return wrong

    def unknown(self):
        """Files of the module that the manifest does not mention: a new version may bring a guide that nobody would be sent to."""
        if self.folder is None:
            return []
        known = {guide["file"] for guide in self.guides} | set(self.data.get("ignore", {}))
        there = {path.relative_to(self.folder).as_posix() for pattern in self.data.get("look_for_new", []) for path in self.folder.glob(pattern)}
        return sorted(there - known)


def load(folder):
    try:
        return json.loads((Path(folder) / MANIFEST).read_text(encoding="utf-8"))
    except RecursionError:
        raise ValueError(f"{MANIFEST} cannot be read") from None


def words_only(value):
    return isinstance(value, list) and all(isinstance(one, str) and one.strip() for one in value)


def shape(data):
    """Mistakes in the manifest itself."""
    if not isinstance(data, dict) or data.get("format") != 1 or not upstream.NAME.match(str(data.get("name", ""))):
        return ['the manifest needs "format": 1 and a "name" of small letters, digits and hyphens']
    wrong = [f"unknown words {sorted(set(data) - MANIFEST_WORDS)}"] if set(data) - MANIFEST_WORDS else []
    if not isinstance(data.get("title"), str):
        wrong.append("it needs a \"title\"")
    if not isinstance(data.get("places"), list) or not all(words_only(group) and group for group in data["places"]):
        wrong.append("\"places\" is a list of lists: [[\"japan\", \"nihon\"], [\"osaka\"]]")
    if not all(isinstance(data.get(key, {}), dict) for key in ("unless", "ignore")) or not all(map(words_only, data.get("unless", {}).values() if isinstance(data.get("unless", {}), dict) else ())):
        wrong.append("\"unless\" is {\"place\": [\"other word\"]}, \"ignore\" is {\"file\": \"reason\"}")
    if not words_only(data.get("look_for_new", [])) or any(not re.fullmatch(r"[\w*][\w*./-]*", one) or ".." in one for one in data.get("look_for_new", []) if isinstance(one, str)):
        wrong.append("\"look_for_new\" is a list of patterns inside the module")
    finder = data.get("finder")
    if finder is not None and not (isinstance(finder, dict) and isinstance(finder.get("program"), str) and SAFE.fullmatch(finder["program"]) and words_only(finder.get("args", []))
                                   and all(isinstance(finder.get(key, {}), dict) and all(map(words_only, finder.get(key, {}).values())) for key in ("record", "regions"))
                                   and isinstance(finder.get("words", []), list) and all(map(words_only, finder.get("words", []))) and isinstance(finder.get("year", ""), str)):
        wrong.append("\"finder\" needs a \"program\" and lists of words")
    if not isinstance(data.get("guides"), list):
        return wrong + ["\"guides\" is a list"]
    for number, guide in enumerate(data["guides"], 1):
        if not isinstance(guide, dict) or not guide.get("file") or not guide.get("use"):
            wrong.append(f"guide {number}: it needs \"file\" and \"use\"")
        elif not all(isinstance(one, str) and SAFE.fullmatch(one) for one in (guide["file"], *(guide.get("programs", []) if isinstance(guide.get("programs", []), list) else [None]))):
            wrong.append(f"guide {number}: names of files have letters, digits, dots, hyphens and / only")
        elif not all(words_only(guide.get(key, [])) for key in ("places", "topics")) or not all(isinstance(guide.get(key, ""), str) for key in ("use", "section")):
            wrong.append(f"{guide['file']}: \"places\" and \"topics\" are lists of words, \"use\" and \"section\" are text")
        elif any(re.search(r"[\x00-\x1f\x7f\u2028\u2029]", guide.get(key, "")) for key in ("use", "section")):
            wrong.append(f"{guide['file']}: \"use\" and \"section\" are one line each")
        elif set(guide) - GUIDE:
            wrong.append(f"{guide['file']}: unknown words {sorted(set(guide) - GUIDE)}")
        elif not isinstance(guide.get("require_both", False), bool):
            wrong.append(f"{guide['file']}: require_both must be true or false")
        elif guide.get("require_both") and (not guide.get("places") or not guide.get("topics")
                                           or guide.get("base") or guide.get("anywhere")):
            wrong.append(f"{guide['file']}: require_both needs places and topics without base or anywhere")
        elif not (guide.get("places") or guide.get("topics") or guide.get("base")):
            wrong.append(f"{guide['file']}: say when it helps: \"places\", \"topics\" or \"base\": true")
        elif guide.get("years") and not (isinstance(guide["years"], list) and len(guide["years"]) == 2 and all(isinstance(year, int) for year in guide["years"])):
            wrong.append(f"{guide['file']}: \"years\" are two numbers, the first and the last")
    if not data.get("guides"):
        wrong.append("there are no guides")
    if data.get("places") == []:
        wrong.append("\"places\" is empty: list the countries and provinces that this module knows")
    return wrong


def inside(folder, name):
    """The path of a file of the module, or None if the name leads out of it."""
    path = (Path(folder) / name).resolve()
    return path if Path(folder).resolve() in path.parents else None


def registry():
    try:
        return json.loads((home() / "modules.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def modules(download=False, notes=None):
    """Every module this computer knows: those shipped with broots and those somebody added."""
    notes, result = [] if notes is None else notes, []
    lock = upstream.read_lock()
    for path in sorted(SHIPPED.glob("*.json")):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        result.append((manifest, lock, manifest["name"], True))
    for path in sorted(SHIPPED.glob(f"*/{MANIFEST}")):  # countries that broots itself describes
        result.append((load(path.parent), None, path.parent, False))
    for name, entry in sorted(registry().items()):
        if "path" in entry:
            folder = Path(entry["path"])
            try:
                result.append((load(folder), None, folder, entry.get("programs", False)))
            except (OSError, ValueError) as error:
                notes.append(f"{name}: not used, {error}")
        else:
            result.append((entry["manifest"], {name: entry}, name, entry.get("programs", False)))
    ready = []
    for manifest, lock, where, programs in result:
        wrong = shape(manifest)
        if wrong:
            notes.append(f"{where}: not used, {wrong[0]}")
            continue
        if lock is None:
            module = Module(where, manifest, "comes with broots" if where.parent == SHIPPED else str(where), programs)
        else:
            entry = lock[where]
            folder = upstream.cache_dir() / where / entry["commit"]
            module = Module(folder if folder.is_dir() else None, manifest, f"{entry['url']} {entry['version']}", programs)
            module.lock = lock
        ready.append(module)
    return ready


def fetch(module):
    """Bring the pinned version to this computer. Only the address of the project leaves it, nothing about the family."""
    module.folder = upstream.install(module.name, module.lock)
    return module


# ---- choosing ----

def part(path, begins):
    """(first line, last line, heading) of the section whose heading begins with these words."""
    lines, start = path.read_text(encoding="utf-8", errors="replace").splitlines(), None
    for number, line in enumerate(lines, 1):
        heading = re.match(r"(#{2,3})\s+(.*)", line)
        if start and heading and len(heading[1]) <= level:
            return start, number - 1, title
        if not start and heading and heading[2].startswith(begins):
            start, level, title = number, len(heading[1]), heading[2]
    return (start, len(lines), title) if start else None


def years_of(text):
    return [int(year) for year in re.findall(r"(?<!\d)(1[4-9]\d\d|20[0-4]\d)(?!\d)", text)]


def choose(module, question, most=MOST):
    """[(score, guide, [why])] for one question, the best first; empty when the module does not know the place."""
    text, years = fold(question), years_of(question)
    unless = module.data.get("unless", {})
    home_ground = []
    for group in module.places:
        if found(group, text) and not found(unless.get(group[0], ()), text):
            home_ground.append(group)
    here = {word for group in home_ground for word in group}
    chosen = []
    for order, guide in enumerate(module.guides):
        places = [word for word in found(guide.get("places", ()), text) if word in here or not module.places]
        topics = found(guide.get("topics", ()), text)
        if guide.get("require_both"):
            if not topics:
                continue
            if not places:
                # Match the name used in the question, only within eligible place groups.
                names = set(guide["places"])
                places = [hit for group in home_ground if names.intersection(group) for hit in found(group, text)]
            if not places:
                continue
        span = guide.get("years")
        if span and years and not any(span[0] <= year <= span[1] for year in years):
            continue
        if not home_ground and not (guide.get("anywhere") and topics):
            continue
        if not places and not topics and not guide.get("base"):
            continue
        fits = bool(span and years)
        score = 4 * bool(places) + min(len(places), 2) + 3 * bool(topics) + min(len(topics), 3) + fits + (1 if guide.get("base") else 0)
        why = [*places[:2], *topics[:3], *([f"{min(years)}-{max(years)}" if len(set(years)) > 1 else str(years[0])] if fits else [])]
        chosen.append((score, -order, guide, why or ["for every question about these places"]))
    chosen.sort(key=lambda one: one[:2], reverse=True)
    best, base = [one for one in chosen if not one[2].get("base")], [one for one in chosen if one[2].get("base")]
    keep = max(most - len(base[:1]), 1)
    return [(score, guide, why) for score, _, guide, why in best[:keep] + base[:max(most - len(best[:keep]), 0)]], home_ground


def look_up(module, question, ground, limit=6):
    """Ask the module's own catalogue. Returns (what was run, its answer) or None."""
    finder = module.data.get("finder")
    if not finder or module.folder is None or not module.programs or not ground:
        return None
    program = inside(module.folder, finder["program"])  # the manifest of a folder may have changed since it was added
    if program is None or not program.is_file():
        return None
    text, years = fold(question), years_of(question)
    words = [word for group in ground for word in group if len(word) > 2]
    for group in finder.get("words", ()):
        if found(group, text):
            words += group
    args = [arg.replace("{limit}", str(limit)) for arg in finder.get("args", [])]
    for option, terms in finder.get("regions", {}).items():
        if found(terms, text):
            args += option.split()
    record = next((option for option, terms in finder.get("record", {}).items() if found(terms, text)), "")
    args += record.split() + ([finder["year"], str(years[0])] if finder.get("year") and years else [])
    command = [finder["program"], *args, *dict.fromkeys(words)]
    result = upstream.run_python(module.folder, *command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    return command, result.stdout.strip() if not result.returncode else f"it stopped: {result.stderr.strip()[-200:]}"


def from_record(path, person=None):
    """What family.md already knows and a module may need: places, dates, facts, the question. Nothing of it leaves this computer."""
    record = Record(path)
    if person and person not in record.people:
        raise ValueError(f"{path}: there is no person {person}")
    people = [record.people[person]] if person else list(record.people.values())
    words = [value for one in people for key in ("born", "died", "lived", "place", "fact") for value in every(one, key)]
    if not person:
        words += [first(one, "place") for one in record.sources.values()]
    return re.sub(r"\[[^\]]*\]", " ", " . ".join(filter(None, words)))


def countries(question):
    """Country guides that lie in broots itself."""
    text = fold(question)
    return [path for path in sorted((HERE / "guides" / "countries").glob("*.md")) if path.stem != "TEMPLATE" and found([path.stem.replace("-", " ")], text)]


def answer(question, limit=6, offline=False, notes=None):
    """Everything an agent should open for this question, as data."""
    notes = [] if notes is None else notes
    result = {"question": question, "country_guides": [str(path) for path in countries(question)], "modules": [], "notes": notes}
    for module in modules(notes=notes):
        picked, ground = choose(module, question)
        if not picked:
            continue
        one = {"name": module.name, "title": module.title, "source": module.source, "because": [group[0] for group in ground], "guides": [], "installed": True}
        result["modules"].append(one)
        if module.folder is None and not offline:
            try:
                fetch(module)
                notes.append(f"{module.name} was downloaded from {module.source}: public guides, checked against a fixed fingerprint. Nothing about the family was sent")
            except (upstream.UpstreamError, OSError) as error:
                notes.append(f"{module.name} could not be downloaded ({error}). Work by any-country.md and try again later")
        elif module.folder is not None and hasattr(module, "lock"):
            upstream.verify(module.name, module.lock)
        one["installed"] = module.folder is not None
        for _, guide, why in picked:
            line = {"file": guide["file"], "use": guide["use"], "because": why, "programs": guide.get("programs", []) if module.programs else []}
            if module.folder is not None:
                path = inside(module.folder, guide["file"])
                if path is None or not path.is_file():
                    notes.append(f"{module.name}: {guide['file']} is missing")
                    continue
                where = part(path, guide["section"]) if guide.get("section") else None
                line["path"], line["lines"] = str(path), list(where[:2]) if where else [1, len(path.read_text(encoding="utf-8", errors="replace").splitlines())]
            one["guides"].append(line)
        looked = look_up(module, question, ground, limit)
        if looked:
            one["catalogue"] = {"command": looked[0], "answer": looked[1]}
    return result


def read_guide(name, file, lines=""):
    """The text of a guide, or its headings if it is long and no lines are named."""
    module = next((one for one in modules() if one.name == name), None)
    if module is None or module.folder is None:
        raise ValueError(f"{name} is not on this computer; ask broots sources a question first")
    if hasattr(module, "lock"):
        upstream.verify(module.name, module.lock)
    path = inside(module.folder, file)
    if path is None or not path.is_file():
        raise ValueError(f"{name} has no file {file}")
    text = [re.sub(r"\\u([0-9a-f]{4})", lambda code: chr(int(code[1], 16)), line) for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    span = re.fullmatch(r"(\d+)-(\d+)", lines)
    if lines and not span:
        raise ValueError("write the lines as 12-80")
    if span:
        text = text[max(int(span[1]) - 1, 0):int(span[2])]
    elif sum(map(len, text)) > 30000:
        heads = [number for number, line in enumerate(text, 1) if re.match(r"##+ ", line)]
        ends = [number - 1 for number in heads[1:]] + [len(text)]
        text = ["This guide is long. Read one part:"] + [f"{first}-{last} {text[first - 1]}" for first, last in zip(heads, ends)]
    return "\n".join(text)


def show(result):
    out = []
    for path in result["country_guides"]:
        out.append(f"Country guide: {path}")
    for one in result["modules"]:
        out.append(f"\n{one['name']}: {one['title']} ({one['source']}). Because of: {', '.join(one['because']) or 'the task'}")
        out.append("Read in this order, and stop when you know the next step:")
        for number, guide in enumerate(one["guides"], 1):
            where = f"python3 run.py sources --open {one['name']} {guide['file']} {guide['lines'][0]}-{guide['lines'][1]}" if "path" in guide else f"{guide['file']} (not on this computer)"
            out.append(f"  {number}. {where}\n     {guide['use']} [{', '.join(guide['because'])}]")
            out += [f"     program: python3 run.py module run {one['name']} -- {program} --help" for program in guide["programs"]]
        if "catalogue" in one:
            out.append("From its catalogue of sources (line: grade | name | address). These are places to look, not findings:")
            out += ["  " + line for line in one["catalogue"]["answer"].splitlines()]
    if not result["modules"] and not result["country_guides"]:
        out.append("No module knows these places. Give the country and province as they were then and as they are now, in English, and the event and year.\n"
                   "If that is all in the question already, work by any-country.md: it leads to the archives of any country.")
    out += [f"note: {note}" for note in result["notes"]]
    return "\n".join(out).strip()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots sources", description=__doc__.splitlines()[0],
                                     epilog='Example: broots sources "great-grandfather, Tambov province, Russian Empire, peasant, taken prisoner in 1915"')
    parser.add_argument("question", nargs="*", help="one sentence in English: country and province then and now, year, faith, estate, trade, event, what is asked")
    parser.add_argument("--open", nargs="+", metavar="MODULE FILE LINES", help="print a guide that an answer named")
    parser.add_argument("--family", metavar="FILE", help="also use the places, dates and facts of this family.md")
    parser.add_argument("--person", metavar="ID", help="only those of this person")
    parser.add_argument("--limit", type=int, default=6, help="lines from a catalogue of sources (default: 6)")
    parser.add_argument("--offline", action="store_true", help="download nothing")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.open:
            if len(args.open) not in (2, 3):
                raise ValueError("--open needs a module, a file and, if the file is long, lines such as 12-80")
            print(read_guide(*args.open))
            return 0
        question = " ".join(args.question)
        if args.person and not args.family:
            args.family = "family.md"
        if args.family:
            question += " . " + from_record(args.family, args.person)
        if not question.strip(" ."):
            raise ValueError("write one sentence, or name a record with --family family.md")
        result = answer(question, max(args.limit, 1), args.offline)
    except (OSError, ValueError, KeyError, upstream.UpstreamError) as error:
        print(f"broots sources: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else show(result))
    return 0


# ---- adding modules ----

def save(entries):
    home().mkdir(parents=True, exist_ok=True)
    draft = home() / f"modules.json.{os.getpid()}.part"
    draft.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(draft, home() / "modules.json")


def not_shipped(name):
    if name in {path.stem for path in SHIPPED.glob("*.json")} | {path.parent.name for path in SHIPPED.glob(f"*/{MANIFEST}")}:
        raise ValueError(f"{name} is the name of a module that comes with broots")


def add(source, ref=None, programs=False, name=None):
    """Register a folder on this computer or a public git repository. The version is fixed by commit and fingerprint."""
    if re.match(r"https://", source):
        if not ref:
            raise ValueError("name a version with --ref: a tag or a commit. broots never follows a moving branch by itself")
        draft = name or re.sub(r"\.git$", "", source.rstrip("/").split("/")[-1]).casefold()
        if not upstream.NAME.match(draft):
            raise ValueError("give the module a name with --name: small letters, digits, hyphens")
        not_shipped(draft)
        commit = upstream.resolve(draft, source, ref)
        folder, digest = upstream.materialize(draft, commit)
        manifest = load(folder)
        manifest = {**manifest, "name": draft} if isinstance(manifest, dict) else {}
        licenses = sorted(path for path in folder.iterdir() if path.name.upper().startswith("LICENSE"))
        if not licenses:
            raise ValueError("the module has no LICENSE file: nobody may use it")
        entry = {"url": source, "version": ref, "commit": commit, "digest": digest, "license_file": licenses[0].name,
                 "license_sha256": hashlib.sha256(licenses[0].read_bytes()).hexdigest(), "manifest": manifest, "programs": programs}
    else:
        folder = Path(source).expanduser().resolve()
        manifest = load(folder)
        entry = {"path": str(folder), "programs": programs}
    wrong = shape(manifest)
    module = None if wrong else Module(folder, manifest, source)
    wrong = wrong or module.problems()
    if wrong:
        raise ValueError("the module needs corrections\n  " + "\n  ".join(wrong))
    not_shipped(module.name)
    entries = registry()
    entries[module.name] = entry
    save(entries)
    return module


def run(name, command):
    """Start a program of a module whose programs are allowed."""
    module = next((one for one in modules() if one.name == name), None)
    if module is None or not command:
        raise ValueError(f"no such module: {name}" if module is None else "name a program after --")
    if not module.programs:
        raise ValueError(f"the programs of {name} are not allowed. Read them first, then add the module again with --allow-programs")
    if hasattr(module, "lock"):
        module.folder = upstream.verify(name, module.lock)
    program = inside(module.folder, command[0])
    if program is None or not program.is_file():
        raise ValueError(f"{name} has no program {command[0]}")
    return upstream.run_python(module.folder, *command).returncode


def described(module):
    """Every guide of a module: what it is for and which words lead to it."""
    yield f"{module.name}: {module.title}. {module.source}"
    for guide in module.guides:
        when = ["every question about its places"] if guide.get("base") else []
        if guide.get("require_both"):
            when.append("both place and topic required")
        when += [f"places: {', '.join(guide['places'][:6])}" + (" ..." if len(guide["places"]) > 6 else "")] if guide.get("places") else []
        when += [f"words: {', '.join(guide['topics'][:6])}" + (" ..." if len(guide["topics"]) > 6 else "")] if guide.get("topics") else []
        when += [f"years {guide['years'][0]}-{guide['years'][1]}"] if guide.get("years") else []
        yield f"- {guide['file']}" + (f", section \"{guide['section']}\"" if guide.get("section") else "") + f": {guide['use']} | {'; '.join(when)}" + (
            f" | programs: {', '.join(guide['programs'])}" if guide.get("programs") else "")
    if module.data.get("finder"):
        yield f"- catalogue: {module.data['finder']['program']}"
    yield from (f"- not used: {name}: {why}" for name, why in module.data.get("ignore", {}).items())


def manage(argv=None):
    parser = argparse.ArgumentParser(prog="broots module", description="Add, check and list modules of knowledge about countries and eras.")
    parser.add_argument("action", choices=["list", "show", "check", "add", "remove", "run"])
    parser.add_argument("source", nargs="?", help="folder, https address of a git repository, or the name to remove")
    parser.add_argument("--ref", help="tag or commit of the repository")
    parser.add_argument("--name", help="another name for the module")
    parser.add_argument("--allow-programs", action="store_true", help="let broots run the programs of this module; read them first")
    argv = list(sys.argv[1:] if argv is None else argv)
    cut = argv.index("--") if "--" in argv else len(argv)  # everything after -- belongs to the program
    args = parser.parse_args(argv[:cut])
    try:
        if args.action == "run":
            return run(args.source, argv[cut + 1:])
        if args.action == "list":
            notes = []
            for one in modules(notes=notes):
                state = "on this computer" if one.folder else "downloaded when a question needs it"
                new = one.unknown()
                print(f"{one.name}: {one.title}. {len(one.guides)} guides, {'programs allowed' if one.programs else 'text only'}, {state}. {one.source}"
                      + (f"\n  not routed yet: {', '.join(new)}" if new else ""))
            for note in notes:
                print(f"note: {note}")
            return 0
        if not args.source:
            raise ValueError(f"{args.action} needs a folder, an address or a name")
        if args.action == "show":
            module = next((one for one in modules() if one.name == args.source), None)
            if module is None:
                raise ValueError(f"no such module: {args.source}")
            print("\n".join(described(module)))
        elif args.action == "remove":
            entries = registry()
            if args.source not in entries:
                raise ValueError(f"no such module was added: {args.source}")
            del entries[args.source]
            save(entries)
            print(f"{args.source} is no longer used. Its files were not touched.")
        elif args.action == "check":
            folder = Path(args.source).expanduser()
            data = load(folder)
            wrong = shape(data)
            if wrong:
                print("\n".join(f"must be corrected: {one}" for one in wrong))
                return 1
            module = Module(folder, data, str(folder))
            wrong = module.problems()
            print("\n".join([f"must be corrected: {one}" for one in wrong] + [f"note: {one} is not mentioned in {MANIFEST}" for one in module.unknown()]) or
                  f"{module.name}: {len(module.guides)} guides, nothing to correct.")
            return int(bool(wrong))
        else:
            module = add(args.source, args.ref, args.allow_programs, args.name)
            print(f"{module.name} is ready: {len(module.guides)} guides. broots sources will use it when a question fits.")
    except (OSError, ValueError, KeyError, upstream.UpstreamError) as error:
        print(f"broots module: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
