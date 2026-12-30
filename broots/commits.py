"""The one way in which files of a family are changed: all of them or none, by one program at a time.

swap() puts the old files into .before with a list "whole", replaces them one by one, and ends by taking the list away. While the list is there the
change has not happened: whoever reads or writes next puts the old files back. The tree is saved this way, and so is commit(), which besides
refuses a writer who has read an older state and writes down who and why.
"""
import contextlib
import datetime
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from . import textio

LOG = "changes.jsonl"
TREE = ("people.csv", "facts.csv", "links.csv", "records.csv", "journal.jsonl")
STORY = re.compile(r"stories/[^/\\\x00-\x1f:.][^/\\\x00-\x1f:]*\.md")


def inside(folder, name):
    """The path of a file, if no link leads somewhere else on the way."""
    path = Path(folder)
    for part in Path(name).parts:
        path = path / part
        if part == ".." or path.is_symlink():
            raise ValueError(f"{name}: it leads out of the family folder, or through a link; nothing was changed")
    return path


def ours(name):
    from .research import REGISTERS
    return name in ("family.md", LOG, *REGISTERS, *TREE) or bool(STORY.fullmatch(name))


@contextlib.contextmanager
def alone(folder):
    """The family first and then its tree, always in this order."""
    folder = Path(folder)
    with textio.alone(folder.parent if folder.name == "tree" else folder), textio.alone(folder):
        yield


def settle(folder):
    """What a stopped program has left behind, here or in the tree. Called by everybody who reads; costs nothing when there is nothing."""
    folder = Path(folder)
    if not textio.holding(folder) and any((place / ".before" / "whole").exists() for place in (folder, folder / "tree")):
        with alone(folder):
            recover(folder)


def state(folder):
    """Every file that a change may replace, as the system numbers it. A replaced file is another file."""
    found = []
    for place in (Path(folder), Path(folder) / "tree", Path(folder) / "stories"):
        with contextlib.suppress(FileNotFoundError, NotADirectoryError), os.scandir(place) as entries:
            for one in entries:
                if one.name.endswith((".csv", ".md", ".jsonl")):
                    about = os.stat(one.path)
                    found.append((one.path, about.st_ino, about.st_mtime_ns, about.st_size))
    return sorted(found), (Path(folder) / ".before" / "whole").exists() or (Path(folder) / "tree" / ".before" / "whole").exists()


def steady(folder, read):
    """What read() returns, out of one state of the files and never out of the middle of a change. Readers need no lock and leave no file."""
    if textio.holding(folder):
        return read()
    for _ in range(5):
        settle(folder)
        was = state(folder)
        try:
            got = read()
        except (OSError, ValueError, KeyError):
            if was == state(folder) and not was[1]:
                raise
            continue
        if was == state(folder) and not was[1]:
            return got
    with alone(folder):  # somebody writes all the time
        recover(folder)
        return read()


def finished(before, place):
    """A save by broots until 0.11: its list was empty, and the journal was written last. It took the copies away in any order, so a missing table means the end too."""
    journal, copy = place / "journal.jsonl", before / "journal.jsonl"
    now = journal.read_bytes() if journal.exists() else b""
    return any(not (before / name).exists() for name in TREE if name != "journal.jsonl") or now.endswith(b"\n") and now != (copy.read_bytes() if copy.exists() else b"")


def recover(folder):
    for place in (Path(folder), Path(folder) / "tree"):
        if place.name == "tree" and place.is_symlink():
            if (place / ".before" / "whole").exists():
                raise ValueError(f"{place} is a link to another folder in which a change was not finished; nothing was touched there. Open that folder itself")
            continue  # what lies there belongs to another folder
        before, old = inside(place, ".before"), {}
        if (before / "whole").exists():
            try:
                text = (before / "whole").read_text(encoding="utf-8")
                plan = json.loads(text)["files"] if text else {} if finished(before, place) else {name: name if (before / name).exists() else "" for name in TREE}
                for name, slot in plan.items():
                    if not ours(name) or not isinstance(slot, str) or text and not re.fullmatch(r"\d*", slot):
                        raise ValueError(f"{name}: {slot!r}")
                    old[inside(place, name)] = inside(before, slot).read_bytes() if slot else None
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
                raise ValueError(f"{before} is not from broots or is damaged; nothing was changed. Look at it by hand ({error})")
            for path, data in old.items():
                if data is None:
                    path.unlink(missing_ok=True)
                else:
                    textio.replace_bytes(path, data)
            (before / "whole").unlink()
        clean(before)


def clean(before):
    """Only copies of ours; anything else in there stays, and the folder with it."""
    if before.is_dir():
        for path in before.iterdir():
            if path.name.isdigit() or path.name in TREE:
                path.unlink()
        with contextlib.suppress(OSError):
            before.rmdir()


def swap(folder, files):
    """files: {name: bytes}. The caller holds the lock and has called recover()."""
    folder = Path(folder)
    paths, before = {name: inside(folder, name) for name in files}, inside(folder, ".before")
    before.mkdir(exist_ok=True)
    plan = {name: str(at) if path.exists() else "" for at, (name, path) in enumerate(paths.items())}
    for name, slot in plan.items():
        if slot:
            try:
                os.link(paths[name], before / slot)  # files are replaced and never written over, so the old one stays as it is
            except OSError:
                shutil.copyfile(paths[name], before / slot)
    textio.replace(before / "whole", json.dumps({"files": plan}))
    try:
        for name, path in paths.items():
            path.parent.mkdir(exist_ok=True)
            textio.replace_bytes(path, files[name])
    except BaseException:
        recover(folder)
        raise
    (before / "whole").unlink()  # from here on it has happened
    clean(before)


def logged(folder):
    log = Path(folder) / LOG
    return [json.loads(line) for line in log.read_text(encoding="utf-8").split("\n") if line.strip()] if log.is_file() else []


def commit(folder, files, base, why, actor="", key=""):
    """Write several files of the family at once or none. files: {name: new text}.

    base is the revision that the writer had read: if the family has gone on since, nothing is written. key makes a repeated call harmless: the
    first answer is given again. Returns {"change", "revision", "files", "conflicts", "repeated"}."""
    from . import together
    folder = Path(folder).resolve()
    if not files or not why.strip():
        raise ValueError("a change needs files and a reason")
    for name in files:
        if not ours(name) or name == LOG or name in TREE:
            raise ValueError(f"{name}: only family.md, the registers and stories/*.md are changed here. The tree has its own commands: tree set, tree take")
        inside(folder, name)
    content = hashlib.sha256(json.dumps(files, sort_keys=True).encode("utf-8")).hexdigest()
    with alone(folder):
        recover(folder)
        entries = logged(folder)
        entry = next((one for one in entries if key and one["key"] == key), None)
        if entry and entry["content"] != content:
            raise ValueError(f"the key {key} was used for another change")
        repeated = bool(entry)
        if not entry:
            there = together.written(folder)
            now = together.revision_of(there)
            if base != now:
                raise ValueError(f"nothing was written: the family has changed since it was read (you read {base or 'nothing'}, now it is {now}). Read it again and repeat the change")
            tried(folder, files)
            data = {name: text.encode("utf-8") for name, text in files.items()}
            place = lambda name: name if name == "family.md" else "stories" if "/" in name else "the registers"
            new = {(place(name), Path(name).name): hashlib.sha256(one).hexdigest() for name, one in data.items()}
            after = together.revision_of([one for one in there if one[:2] not in new] + [(*where, mark) for where, mark in new.items()])
            entry = {"change": max([one["change"] for one in entries], default=0) + 1, "time": datetime.datetime.now().isoformat(timespec="seconds"), "actor": actor, "why": why.strip(), "key": key, "base": now,
                     "revision": after, "content": content, "files": sorted(files)}
            log = inside(folder, LOG)
            old = log.read_bytes() if log.is_file() else b""
            swap(folder, {**data, LOG: old + b"\n" * bool(old and not old.endswith(b"\n")) + (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8")})
        return {**{name: entry[name] for name in ("change", "revision", "files")}, "conflicts": together.view(folder).hard, "repeated": repeated}


def tried(folder, files):
    """The new files must be readable before they replace the old ones."""
    from .evidence import read_rows
    from .family import Record
    from .research import REGISTERS, from_tables
    with tempfile.TemporaryDirectory() as place:
        place = Path(place)
        for name in ("family.md", *REGISTERS):
            if name in files:
                (place / name).write_text(files[name], encoding="utf-8")
            elif (Path(folder) / name).is_file():
                shutil.copyfile(Path(folder) / name, place / name)
        if "family.md" in files:
            errors = Record(place / "family.md").errors
            if errors:
                raise ValueError("nothing was written: the new family.md has mistakes\n  " + "\n  ".join(errors[:10]))
        if any(name in REGISTERS for name in files):
            from_tables({name: read_rows(place / name, key, name == "person-register.csv") for name, key in REGISTERS.items()}, place)
