"""Several files of one family changed together: all of them or none, only on what the writer has read, with a line that says who and why.

.broots/before holds the files as they were and the list "whole" while a change is under way. The line in changes.jsonl ends it: with that line a
change is done, without it the next program that reads or writes puts the old files back.
"""
import datetime
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

from . import textio

LOG = "changes.jsonl"


def allowed(folder, name):
    """Only the files a family is written in. Never a path of the caller's own choice."""
    from .research import REGISTERS
    path = Path(folder) / name
    if name not in ("family.md", *REGISTERS) and not re.fullmatch(r"stories/[^/\\\x00-\x1f:]+\.md", name) or ".." in name:
        raise ValueError(f"{name}: only family.md, the registers and stories/*.md are changed here. The tree has its own commands: tree set, tree take")
    if path.is_symlink() or path.parent.resolve() not in (Path(folder).resolve(), Path(folder).resolve() / "stories"):
        raise ValueError(f"{name}: it leads out of the family folder")
    return path


def logged(folder):
    log = Path(folder) / LOG
    return [json.loads(line) for line in log.read_text(encoding="utf-8").split("\n") if line.strip()] if log.is_file() else []


def settle(folder):
    """What a stopped program has left behind. Called by everybody who reads; costs nothing when there is nothing."""
    folder = Path(folder)
    if (folder / ".broots" / "before" / "whole").exists() and not textio.holding(folder):
        with textio.alone(folder):
            recover(folder)


def recover(folder):
    before = Path(folder) / ".broots" / "before"
    if (before / "whole").exists():
        try:
            plan = json.loads((before / "whole").read_text(encoding="utf-8"))
            number, old = plan["change"], {allowed(folder, name): there and before / str(int(there)) for name, there in plan["files"].items()}
            missing = [there for there in old.values() if there and not there.is_file()]
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise ValueError(f"{before} is not from broots or is damaged; nothing was changed. Look at it by hand ({error})")
        if missing:
            raise ValueError(f"{before} is not complete; nothing was changed. Look at it by hand")
        if number not in [one["change"] for one in logged(folder)]:
            for path, there in old.items():
                if there:
                    textio.replace_bytes(path, there.read_bytes())
                else:
                    path.unlink(missing_ok=True)
        (before / "whole").unlink()
    shutil.rmtree(before, ignore_errors=True)


def commit(folder, files, base, why, actor="", key=""):
    """Write several files of the family at once or none. files: {name: new text}.

    base is the revision that the writer had read: if the family has gone on since, nothing is written. key makes a repeated call harmless: the
    first answer is given again. Returns {"change", "revision", "files", "conflicts", "repeated"}."""
    from . import together
    folder = Path(folder).resolve()
    if not files or not why.strip():
        raise ValueError("a change needs files and a reason")
    paths = {name: allowed(folder, name) for name in files}
    (folder / ".broots").mkdir(exist_ok=True)
    content = hashlib.sha256(json.dumps(files, sort_keys=True).encode("utf-8")).hexdigest()
    with textio.alone(folder):  # a tree of this family is saved under the same lock
        recover(folder)
        entries = logged(folder)
        earlier = next((one for one in entries if key and one["key"] == key), None)
        if earlier:
            if earlier["content"] != content:
                raise ValueError(f"the key {key} was used for another change")
            return {**{name: earlier[name] for name in ("change", "revision", "files")}, "conflicts": together.view(folder).hard, "repeated": True}
        now = together.revision(folder)
        if base != now:
            raise ValueError(f"nothing was written: the family has changed since it was read (you read {base or 'nothing'}, now it is {now}). Read it again and repeat the change")
        tried(folder, files)
        safe, there, number = folder / ".broots" / "before", {}, max([one["change"] for one in entries], default=0) + 1
        safe.mkdir()
        for at, (name, path) in enumerate(paths.items()):
            there[name] = str(at) if path.exists() else ""
            if path.exists():
                shutil.copyfile(path, safe / str(at))
        textio.replace(safe / "whole", json.dumps({"change": number, "files": there}))
        try:
            for name, path in paths.items():
                path.parent.mkdir(exist_ok=True)
                textio.replace(path, files[name])
            entry = {"change": number, "time": datetime.datetime.now().isoformat(timespec="seconds"), "actor": actor, "why": why.strip(), "key": key, "base": now, "revision": together.revision(folder),
                     "content": content, "files": sorted(files)}
            log = folder / LOG
            old = log.read_bytes() if log.is_file() else b""
            textio.replace_bytes(log, old + b"\n" * bool(old and not old.endswith(b"\n")) + (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8"))
        except BaseException:
            recover(folder)
            raise
        recover(folder)
        return {**{name: entry[name] for name in ("change", "revision", "files")}, "conflicts": together.view(folder).hard, "repeated": False}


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
