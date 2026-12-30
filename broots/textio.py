"""Reading and writing files in one place: letters of old programs, tables with a stray quote, a write that never leaves half a file."""
import codecs
import contextlib
import csv
import json
import os
import re
import threading
import time
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt

csv.field_size_limit(2 ** 31 - 1)  # a cemetery register may name thousands of people in one field


# Characters that nobody sees but a terminal or an agent obeys: escape sequences, a changed direction of writing, "tags" that spell hidden words.
HIDDEN = re.compile("[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f\\x7f-\\x9f\\u061c\\u180e\\u200b\\u200e\\u200f\\u202a-\\u202e\\u2060-\\u206f\\ufeff\\ufff9-\\ufffb\\U000e0000-\\U000e0fff]|\\r(?!\\n)")


def calm(text):
    """The same text with hidden characters written out, so that everybody sees them."""
    return HIDDEN.sub(lambda found: f"<U+{ord(found[0]):04X}>", text)


class Calm:
    """The output of the program. Names and notes in it come from files of strangers."""

    def __init__(self, stream):
        self.stream = stream

    def write(self, text):
        if HIDDEN.search(text):
            self.stream.write(HIDDEN.sub(lambda found: json.dumps(found[0])[1:-1], text) if self.for_programs(text) else calm(text))
        else:
            self.stream.write(text)
        return len(text)

    def writelines(self, lines):
        for line in lines:
            self.write(line)

    @staticmethod
    def for_programs(text):
        """JSON has its own way to write such signs, and whoever reads it gets the true name back."""
        try:
            return text.lstrip()[:1] in ("{", "[") and bool(json.loads(text) or True)
        except ValueError:
            return False

    def __getattr__(self, name):
        return getattr(self.stream, name)


def bounded(path, most):
    """The bytes of a file that somebody has given us, if it is not absurdly large."""
    with open(path, "rb") as handle:
        data = handle.read(most + 1)
    if len(data) > most:
        raise ValueError(f"{Path(path).name}: larger than {most // 1_000_000} MB; this is more than broots reads at once")
    return data


def utf8(foreign, broken):
    """Is it UTF-8? foreign: letters outside English and lost bytes, broken: the lost bytes alone."""
    return not broken or 2 * broken < foreign


def letters(text):
    """(foreign, broken) for utf8(), of a text that was read as UTF-8 with surrogateescape."""
    if text.isascii():
        return 0, 0
    return sum(map(len, re.findall(r"[^\x00-\x7f]+", text))), sum(map(len, re.findall(r"[\udc80-\udcff]+", text)))


def encoding_of(path):
    """The whole file decides: old Windows letters may first stand far below an English beginning.

    A few broken places among many letters do not make a file Windows: programs that cut long lines by bytes cut letters in two, MyHeritage among them.
    """
    with open(path, "rb") as handle:
        start = handle.read(4)
        if start.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            return "utf-16"
        if start.startswith(codecs.BOM_UTF8):
            return "utf-8-sig"
        decoder, part, foreign, broken = codecs.getincrementaldecoder("utf-8")("surrogateescape"), start, 0, 0
        while part:
            text = decoder.decode(part)
            part = handle.read(1 << 20)
            more, lost = letters(text + ("" if part else decoder.decode(b"", True)))
            foreign, broken = foreign + more, broken + lost
    return "utf-8" if utf8(foreign, broken) else "cp1251"


def decode(data):
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16", "replace")
    if data.startswith(codecs.BOM_UTF8) or utf8(*letters(data.decode("utf-8", "surrogateescape"))):
        return data.decode("utf-8-sig", "replace")
    return data.decode("cp1251", "replace")


def table(path):
    """Rows of a register. A quotation mark that was never closed would swallow the rows after it, and people with them: that is an error."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        try:
            rows = list(csv.DictReader(handle, strict=True))
        except csv.Error as error:
            raise ValueError(f"{Path(path).name}: a quotation mark is not closed or stands in a wrong place ({error})")
    for row in rows:
        for column, value in row.items():
            if column and isinstance(value, str) and "\n" in value.strip() and re.search(r"(?:^|_)(?:id|ids|status|label|type)$", column):
                raise ValueError(f"{Path(path).name}: {column} {value.split()[0][:40]!r} goes on over several lines. Look for a quotation mark that is not closed")
    return [row for row in rows if any(isinstance(value, str) and value.strip() for value in row.values())]


def replace(path, text):
    """Write a file completely or not at all."""
    replace_bytes(path, text.encode("utf-8"))


def replace_bytes(path, data):
    path = Path(path)
    draft = path.with_name(f"{path.name}.{os.getpid()}-{time.time_ns()}.part")
    try:
        with open(draft, "xb") as handle:  # never a file that somebody else left here
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(draft, path)
    except BaseException:
        draft.unlink(missing_ok=True)
        raise


def seize(handle):
    """The lock of an open file, or BlockingIOError while somebody else has it. The system lets it go when the program ends, also after a crash."""
    if fcntl:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return
    try:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except PermissionError as error:
        raise BlockingIOError(str(error))


held = {}  # {(folder, thread): how many times}


def holding(folder):
    return (str(Path(folder).resolve()), threading.get_ident(), os.getpid()) in held


@contextlib.contextmanager
def alone(folder, seconds=10):
    """Only one program at a time reads or writes the tables of this folder. Where files cannot be locked (a read-only copy, some network disks) it goes on without:
    whoever writes compares the state on the disk with the one it read in any case."""
    mine = (str(Path(folder).resolve()), threading.get_ident(), os.getpid())
    if mine in held:  # a program does not wait for itself
        yield
        return
    handle = None
    try:
        handle = open(Path(folder) / ".lock", "a+b")
    except OSError:
        pass
    try:
        until = time.monotonic() + seconds
        while handle:
            try:
                seize(handle)
                break
            except BlockingIOError:
                if time.monotonic() > until:
                    raise ValueError(f"{folder}: another program is writing there. Try again when it has finished")
                time.sleep(0.02)
            except OSError:
                break
        held[mine] = True
        yield
    finally:
        held.pop(mine, None)
        if handle:
            handle.close()
