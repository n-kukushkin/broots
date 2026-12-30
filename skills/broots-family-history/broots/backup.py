"""A copy of everything that was written about the family, in one file, and the way back.

    broots backup OUT.zip [--case FOLDER] [--with-documents]
    broots backup --check COPY.zip
    broots backup --restore COPY.zip NEW-FOLDER

It copies the record, the registers, the tree, stories, letters and logs, and says what it leaves out. Every file is listed with its digest.
Restoring checks them all first and writes only into a new or empty folder: what is there now is never replaced. The copy is not encrypted.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

from . import __version__, commits, start

LIST = "broots-backup.json"
DOCUMENTS = {".jpg", ".jpeg", ".png", ".gif", ".tif", ".tiff", ".webp", ".heic", ".pdf", ".mp3", ".m4a", ".wav", ".mp4", ".mov", ".doc", ".docx", ".djvu"}
DEVICE = re.compile(r"(?:con|prn|aux|nul|(?:com|lpt)[\d\u00b9\u00b2\u00b3])(?:\.|$)", re.I)
ORDERS = re.compile(r"(?:^|/)(?:AGENTS|CLAUDE|GEMINI|SKILL)(?:\.(?:override|local))?\.md$", re.I)
MOST_FILES, MOST_BYTES = 100_000, 20_000_000_000


def ours(folder):
    """The instructions as broots wrote them. They need no copy, `broots start` writes them again."""
    try:
        if (folder / start.INSTALLED).is_symlink() or (folder / start.OWN).is_symlink():
            return set()
        written = json.loads((folder / start.INSTALLED).read_text(encoding="utf-8"))["files"]
        return {name for name in ("AGENTS.md", "CLAUDE.md") if (folder / name).is_file() and not (folder / name).is_symlink() and start.digest((folder / name).read_text(encoding="utf-8")) == written.get(name)}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return set()


def files(folder, documents=False):
    """({name in the copy: path}, [(name, why it is left out)])"""
    found, left, own = {}, [], ours(folder)

    def unread(error):
        raise error  # a folder that cannot be opened would be missing in silence
    for place, below, names in os.walk(folder, onerror=unread):
        for name in sorted(below):
            if name.startswith(".") and name not in (".broots", ".git", ".agents", ".claude") or (Path(place) / name).is_symlink():
                left.append(((Path(place) / name).relative_to(folder).as_posix() + "/", "a hidden folder" if name.startswith(".") else "a link"))
        below[:] = sorted(one for one in below if not one.startswith(".") and not (Path(place) / one).is_symlink())
        for name in sorted(names):
            path = Path(place) / name
            inside = path.relative_to(folder).as_posix()
            if inside in (".gitignore", "run.py", *own) or name in (".DS_Store", "Thumbs.db"):
                continue
            if path.is_symlink() or not path.is_file():
                left.append((inside, "a link"))
            elif name.startswith("."):
                left.append((inside, "a hidden file"))
            elif path.suffix.lower() in DOCUMENTS and not documents:
                left.append((inside, "a document"))
            elif not safe(inside):
                left.append((inside, "a name that other systems cannot store"))
            else:
                if ORDERS.search(inside):  # instructions of the person come back beside the new ones and not in their place
                    stem, number = inside[:-3], 1
                    while (folder / (inside := f"{stem}.mine{'' if number == 1 else number}.md")).exists():
                        number += 1
                found[inside] = path
    return found, left


def make(folder, out, documents=False):
    folder, out = Path(folder).resolve(), Path(out).expanduser()
    out = out.parent.resolve() / out.name
    if out.exists() or out.is_symlink():
        raise ValueError(f"{out} exists already; choose another name")
    room = Path(tempfile.mkdtemp(prefix=f".{out.name}.", suffix=".part", dir=out.parent))  # its owner's only; nobody else has business there
    draft = room / "copy.zip"

    def write():
        found, left = files(folder, documents)
        left[:] = [one for one in left if room.name not in one[0]]
        if not found:
            raise ValueError(f"{folder}: nothing to copy here")
        digests = {}
        draft.touch(0o600)  # the finished copy keeps these rights
        with open(draft, "r+b") as handle:
            handle.truncate()
            with zipfile.ZipFile(handle, "w", zipfile.ZIP_DEFLATED) as package:
                for name, path in found.items():
                    mark = hashlib.sha256()
                    with open(path, "rb") as source, package.open(name, "w", force_zip64=True) as target:
                        while part := source.read(1 << 20):
                            mark.update(part)
                            target.write(part)
                    digests[name] = mark.hexdigest()
                package.writestr(LIST, json.dumps({"broots": __version__, "files": digests}, indent=1))
            handle.flush()
            os.fsync(handle.fileno())
        check(draft)
        return digests, left
    try:
        done = commits.steady(folder, write)
        publish(draft, out)
        return done
    finally:
        shutil.rmtree(room, ignore_errors=True)


def publish(draft, out):
    """The finished copy gets its name in one step, and only if nothing has this name. Where a disk cannot do that, it is written out and compared again."""
    try:
        os.link(draft, out)
    except FileExistsError:
        raise ValueError(f"{out} was made by another program meanwhile; it was not touched, and there is no copy")
    except OSError:  # a disk that knows no second name for a file, such as many USB sticks
        with open(draft, "rb") as source, os.fdopen(os.open(out, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600), "wb") as target:
            shutil.copyfileobj(source, target)
            target.flush()
            os.fsync(target.fileno())
        try:
            check(out)
        except (OSError, ValueError) as error:
            raise ValueError(f"{out} is not a good copy, perhaps another program wrote there too. Look at it and delete it yourself ({error})")


def safe(name):
    """No absolute path, no way up, no second spelling, nothing that Windows takes for a drive or a device."""
    parts = name.split("/")
    return not any(sign in name for sign in "\\:\0") and not any(not part or part.startswith(".") or part.endswith((".", " ")) or DEVICE.match(part) for part in parts)


def check(copy):
    """{name: digest}, after every file was read and compared. The sizes in the file are not believed: reading stops at the limit."""
    try:
        with zipfile.ZipFile(copy) as package:
            inside = [one for one in package.infolist() if not one.is_dir()]
            if len(inside) > MOST_FILES or sum(one.file_size for one in inside) > MOST_BYTES:
                raise ValueError(f"{copy}: too large for a copy made by broots")
            if LIST not in package.namelist() or package.getinfo(LIST).file_size > 50_000_000:
                raise ValueError(f"{copy} was not made by broots backup")
            digests = json.loads(package.read(LIST))["files"]
            if not isinstance(digests, dict) or not digests or not all(isinstance(one, str) for one in digests.values()):
                raise ValueError(f"{copy}: its list of files is empty or damaged")
            names = [one.filename for one in inside if one.filename != LIST]
            if sorted(names) != sorted(digests) or len({unicodedata.normalize("NFC", name).casefold() for name in names}) != len(names):
                raise ValueError(f"{copy}: its list and its files are not the same")
            for one in inside:
                if one.filename != LIST and (not safe(one.filename) or stat.S_ISLNK(one.external_attr >> 16)):
                    raise ValueError(f"{copy}: {one.filename!a} would lead out of the folder")
                if one.filename.casefold() == "run.py" or ORDERS.search(one.filename):
                    raise ValueError(f"{copy}: {one.filename} would run or instruct an agent; broots never puts it into a copy")
            for name in names:
                mark = hashlib.sha256()
                with package.open(name) as source:
                    while part := source.read(1 << 20):
                        mark.update(part)
                if mark.hexdigest() != digests[name]:
                    raise ValueError(f"{copy}: {name} is damaged")
            return digests
    except (zipfile.BadZipFile, KeyError, TypeError, AttributeError, json.JSONDecodeError) as error:
        raise ValueError(f"{copy}: this is no copy made by broots, or it is damaged ({error})")


def put(source, path):
    """The digest of what was written. In parts: a recording may be larger than the memory."""
    mark = hashlib.sha256()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as target:
        while part := source.read(1 << 20):
            mark.update(part)
            target.write(part)
        target.flush()
        os.fsync(target.fileno())
    return mark.hexdigest()


def restore(copy, folder):
    digests, folder = check(copy), Path(folder).expanduser()
    folder = folder.parent.resolve() / folder.name
    if folder.is_symlink() or folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ValueError(f"{folder} is not empty, or it is a link. Nothing is replaced: name a new folder, look at it, and then decide which one to keep")
    folder.parent.mkdir(parents=True, exist_ok=True)
    draft = Path(tempfile.mkdtemp(prefix=f"{folder.name}.", suffix=".part", dir=folder.parent))  # readable by its owner only
    try:
        with zipfile.ZipFile(copy) as package:
            for name, digest in digests.items():
                with package.open(name) as source:
                    if put(source, draft / name) != digest:
                        raise ValueError(f"{copy} changed while it was read; nothing was written")
        empty = folder.exists()
        if empty and os.name == "nt":
            folder.rmdir()  # elsewhere the new folder takes the place of an empty one, and of no other
        try:
            os.rename(draft, folder)
        except OSError:
            if empty:
                folder.mkdir(exist_ok=True)
            raise
    except BaseException:
        shutil.rmtree(draft, ignore_errors=True)
        raise
    return digests


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots backup", description="Copy everything that was written about the family into one file, or bring such a copy back into a new folder.")
    parser.add_argument("copy", help="the ZIP file")
    parser.add_argument("folder", nargs="?", help="with --restore: a new folder")
    parser.add_argument("--case", default=".")
    parser.add_argument("--with-documents", action="store_true", help="scans, photographs and recordings too")
    todo = parser.add_mutually_exclusive_group()
    todo.add_argument("--check", action="store_true")
    todo.add_argument("--restore", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.restore and not args.folder:
            raise ValueError("name the new folder")
        if args.check:
            print(f"{args.copy}: {len(check(args.copy))} files, each as the list in the copy says. This finds damage; it does not prove who made the copy")
        elif args.restore:
            print(f"{args.folder}: {len(restore(args.copy, args.folder))} files, each as the list in the copy says. Earlier versions of files were not in it. Next: broots start {args.folder}. It adds the programs, and the file that keeps the family out of git.")
        else:
            done, left = make(args.case, args.copy, args.with_documents)
            print(f"{args.copy}: {len(done)} files, read again and compared. It holds private data and is not encrypted: keep it where only you can open it. A book or an older copy in the folder is in it too, with its pictures.")
            print("Not in it: the earlier versions of files that broots keeps in .broots, and its programs. `broots start` writes the programs again.")
            papers = [name for name, why in left if why == "a document"]
            if papers:
                print(f"Left out: {len(papers)} scans, photographs, recordings or word processor files, for example {papers[0]}. They come along with --with-documents.")
            for name, why in left:
                if why != "a document":
                    print(f"Left out: {name}: {why}")
    except (OSError, ValueError) as error:
        print(f"broots backup: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
