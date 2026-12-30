"""Compare read-only commands on the same invented families in two Git revisions."""
import argparse
import difflib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = ("brief", "next", "kin", "consistency", "coverage", "impact", "check")

# Measure inside the child: process_time excludes waiting and works on Windows too.
RUN = """
import runpy, sys, time
from pathlib import Path
timer = Path(sys.argv[1])
del sys.argv[:2]
if sys.path and not sys.path[0]:
    sys.path.pop(0)
sys.path.insert(0, str(Path(sys.argv[0]).parent))
start = time.process_time()
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit:
    timer.write_text(str(time.process_time() - start), encoding="ascii")
    raise
timer.write_text(str(time.process_time() - start), encoding="ascii")
"""


def snapshot(revision, folder):
    git = ["git", "-C", str(ROOT)]
    sha = subprocess.check_output(git + ["rev-parse", "--verify", "--end-of-options", revision + "^{commit}"]).decode().strip()
    archive = folder.with_suffix(".zip")
    subprocess.run(git + ["archive", "--format=zip", "-o", str(archive), sha], check=True)
    with zipfile.ZipFile(archive) as files:
        files.extractall(folder)
    if not (folder / "run.py").is_file():
        raise ValueError(f"{revision} has no run.py")
    print(f"{folder.name}: {sha[:12]}")


def invent(folder):
    """Ten generations. Keep the links for impact apart from the Markdown record."""
    folder.mkdir()
    links = folder / "links"
    links.mkdir()
    with (folder / "family.md").open("w", encoding="utf-8") as record, (links / "relationship-register.csv").open("w", encoding="utf-8") as table:
        print("# Family record\n\n## People", file=record)
        print("relationship_id,person_a_id,relationship_type,person_b_id,status", file=table)
        for n in range(1, 1024):
            year = 1910 - (n.bit_length() - 1) * 30
            print(f"### P-{n} Person {n} Oak\n- living: no\n- born: {year} [S-1]", file=record)
            if n < 512:
                for parent in (2 * n, 2 * n + 1):
                    print(f"- parent: P-{parent} [S-1]", file=record)
                    print(f"R-{parent},P-{parent},parent-of,P-{n},hypothesis", file=table)
        print("## Sources\n### S-1 Invented register\n- kind: document\n- says: Births and parents", file=record)


def cases(examples):
    for folder in sorted(examples.iterdir()):
        record = (folder / "family.md").is_file()
        if not record and not (folder / "person-register.csv").is_file():
            continue
        for name in COMMANDS:
            if name == "check" and not record:
                continue
            if name == "impact":
                if folder.name == "large":
                    yield folder, [name, "--case-dir", "links", "--root", "P-1"]
                elif folder.name == "gavrilov":
                    yield folder, [name, "--case-dir", ".", "--root", "P-0001"]
            else:
                yield folder, [name]


def answer(version, folder, args):
    timer = version.parent / "seconds"
    timer.unlink(missing_ok=True)
    result = subprocess.run([sys.executable, "-B", "-c", RUN, str(timer), str(version / "run.py"), *args],
                            cwd=folder, capture_output=True, timeout=60,
                            env=dict(os.environ, PYTHONHASHSEED="0", PYTHONUTF8="1", PYTHONPATH="", PYTHONNOUSERSITE="1"))
    # A validation finding is an answer. A crash (no timer) never is.
    finding = args[0] == "check" and result.returncode == 1 and timer.is_file()
    if result.returncode and not finding:
        raise ValueError(f"{version.name} {folder.name} {args[0]} exited {result.returncode}: "
                         + (result.stderr or result.stdout).decode("utf-8", "replace")[:1000])
    return (result.stdout, result.stderr, result.returncode), float(timer.read_text(encoding="ascii"))


def compare(work, expected):
    before, after = work / "before", work / "after"
    examples = work / "examples"
    shutil.copytree(before / "examples", examples)
    invent(examples / "large")
    other = work / "other"
    shutil.copytree(examples, other)
    failed = False
    print("Family / command                 CPU seconds before -> after")
    for folder, args in cases(examples):
        name = args[0]
        left, first = answer(before, folder, args)
        right, second = answer(after, other / folder.name, args)
        status = "same"
        if left != right:
            status = "expected" if name in expected else "changed"
            failed |= name not in expected
        print(f"{folder.name + ' / ' + name:32} {first:.4f} -> {second:.4f}  {status}", flush=True)
        if left[2] != right[2]:
            print(f"exit status: {left[2]} -> {right[2]}")
        for stream, a, b in zip(("stdout", "stderr"), left, right):
            if a != b:
                if a.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n"):
                    print(f"{stream}: only line endings differ (CRLF/LF)")
                    continue
                lines = difflib.unified_diff(a.decode().splitlines(True), b.decode().splitlines(True),
                                             "before/" + stream, "after/" + stream)
                for line in lines:
                    print(line, end="" if line.endswith("\n") else " [no newline]\n")
    return int(failed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Runs code from both revisions. Review outside changes with ci/outside.sh first.")
    parser.add_argument("before", metavar="REVISION")
    parser.add_argument("after", metavar="REVISION", nargs="?", default="HEAD", help="default: HEAD")
    parser.add_argument("--expect", action="append", choices=COMMANDS, default=[], help="allow changes to this command; repeat as needed")
    args = parser.parse_args(argv)
    try:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp).resolve()
            snapshot(args.before, work / "before")
            snapshot(args.after, work / "after")
            return compare(work, args.expect)
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace", newline="")
    sys.exit(main())
