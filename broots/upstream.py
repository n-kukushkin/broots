"""Use unmodified releases of other projects: pinned, verified, tested before an update, reversible.

upstream.lock.json records the exact commit and a digest of its files. The code
itself is never copied into this repository. Nothing updates on its own.

"check" only reads the new version. With --run it also executes the scripts we
rely on, and with --tests the project's own tests: review the changes first.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCK = ROOT / "upstream.lock.json"
NAME = re.compile(r"[a-z0-9][a-z0-9-]*\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")


class UpstreamError(Exception):
    pass


def cache_dir():
    return Path(os.environ.get("BROOTS_UPSTREAM_DIR") or Path.home() / ".cache" / "broots" / "upstream")


def read_lock(path=LOCK):
    lock = json.loads(Path(path).read_text(encoding="utf-8"))
    for name in lock:
        if not NAME.match(name):
            raise UpstreamError(f"bad upstream name: {name!r}")
    return lock


def write_lock(lock, path=LOCK):
    temporary = Path(str(path) + ".tmp")
    temporary.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def git(*args, **kwargs):
    result = subprocess.run(["git", "-c", "core.autocrlf=false", *map(str, args)],
                            capture_output=True, text=True, **kwargs)
    if result.returncode:
        raise UpstreamError(f"git {args[0]}: {result.stderr.strip()[:300]}")
    return result.stdout.strip()


def digest(directory):
    """One hash over every relative path, its kind and its content. Python would load a planted
    bytecode cache, so those count too."""
    total = hashlib.sha256()
    for path in sorted(Path(directory).rglob("*"), key=lambda p: p.relative_to(directory).as_posix()):
        if path.is_dir() and not path.is_symlink():
            continue
        body = b"L" + os.fsencode(os.readlink(path)) if path.is_symlink() else b"F" + path.read_bytes()
        name = path.relative_to(directory).as_posix().encode()
        total.update(hashlib.sha256(name).digest() + hashlib.sha256(body).digest())
    return total.hexdigest()


def resolve(name, url, ref):
    """Fetch into a bare mirror and return the full commit id."""
    mirror = cache_dir() / name / "mirror.git"
    if not mirror.exists():
        mirror.parent.mkdir(parents=True, exist_ok=True)
        git("init", "--bare", "--quiet", mirror)
    if not COMMIT.match(ref) or subprocess.run(["git", "--git-dir", str(mirror), "cat-file", "-e", ref + "^{commit}"],
                                               capture_output=True).returncode:
        git("--git-dir", mirror, "fetch", "--quiet", "--force", url, "+refs/heads/*:refs/heads/*",
            "+refs/tags/*:refs/tags/*")
    return git("--git-dir", mirror, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def materialize(name, commit):
    """Write the files of one commit to their own directory and return it with its digest.

    The digest always comes from a fresh checkout. An existing copy must match it.
    """
    target = cache_dir() / name / commit
    staging = Path(tempfile.mkdtemp(prefix=".new-", dir=target.parent))
    try:
        environment = dict(os.environ, GIT_INDEX_FILE=str(staging) + ".index")
        git("--git-dir", target.parent / "mirror.git", "--work-tree", staging, "checkout", "--quiet", "--force",
            commit, "--", ".", env=environment)
        expected = digest(staging)
        if not target.exists():
            os.replace(staging, target)
        elif digest(target) != expected:
            raise UpstreamError(f"{name}: cached files differ from the commit. Remove {target} and try again")
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        Path(str(staging) + ".index").unlink(missing_ok=True)
    return target, expected


def install(name, lock, source=None):
    entry = lock[name]
    resolve(name, source or entry["url"], entry["commit"])
    directory, _ = materialize(name, entry["commit"])
    verify(name, lock)
    return directory


def verify(name, lock):
    directory = cache_dir() / name / lock[name]["commit"]
    if not directory.exists():
        raise UpstreamError(f"{name} is not installed; run: upstream install {name}")
    if digest(directory) != lock[name]["digest"]:
        raise UpstreamError(f"{name}: installed files differ from the lock. Remove {directory} and install again")
    return directory


def clean_environment():
    """Other people's code gets no keys or tokens from the caller's environment."""
    environment = {key: os.environ[key] for key in ("PATH", "HOME", "LANG", "SYSTEMROOT", "TMPDIR") if key in os.environ}
    environment["PYTHONUTF8"] = "1"
    return environment


# Isolated Python does not look beside the script, where programs of one project keep what they share. The folder was
# compared with its fingerprint, so that one place is added back; the current folder and PYTHONPATH stay out.
START = "import os,runpy,sys;p=sys.argv[1];sys.argv=sys.argv[1:];sys.path.insert(0,os.path.dirname(p));runpy.run_path(p,run_name='__main__')"


def run_python(directory, script, *args, **kwargs):
    return subprocess.run([sys.executable, "-I", "-B", "-c", START, str(Path(directory) / script), *map(str, args)],
                          env=clean_environment(), **kwargs)


def check_contract(directory, contract, execute=False):
    """Return what we rely on and no longer find. Extra columns and options are welcome."""
    problems, directory = [], Path(directory)
    for file, columns in contract.get("csv_columns", {}).items():
        try:
            with open(directory / file, encoding="utf-8-sig", newline="") as handle:
                header = next(csv.reader(handle), [])
        except OSError:
            problems.append(f"{file}: missing")
            continue
        problems += [f"{file}: column {column} is gone" for column in columns if column not in header]
    if not execute:
        return problems
    for script, options in contract.get("script_options", {}).items():
        result = run_python(directory, script, "--help", capture_output=True, text=True, timeout=60)
        if result.returncode:
            problems.append(f"{script}: --help exits with {result.returncode}")
            continue
        problems += [f"{script}: option {option} is gone" for option in options
                     if not re.search(re.escape(option) + r"(?![\w-])", result.stdout)]
    for case in contract.get("runs", []):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary) / "case"
            if not (directory / case["case"]).is_dir():
                problems.append(f"{case['case']}: missing")
                continue
            shutil.copytree(directory / case["case"], work)
            args = [str(work) if arg == "{case}" else arg for arg in case["args"]]
            result = run_python(directory, case["script"], *args, capture_output=True, text=True, timeout=120)
            if result.returncode != case["exit_code"]:
                problems.append(f"{case['script']}: exit code {result.returncode}, expected {case['exit_code']}")
    return problems


def routes(name):
    """The file of broots that says when to open which guide of this project, if there is one."""
    path = ROOT / "modules" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def check_routes(name, directory):
    """(guides, sections and programs that are gone, guides that are new and that no question leads to yet)"""
    from .knowledge import Module  # it builds on this file
    manifest = routes(name)
    if manifest is None:
        return [], []
    module = Module(Path(directory), manifest, name)
    return module.problems(), module.unknown()


def upstream_tests(directory):
    """Run the project's own test suite on a disposable copy. Returns (passed, last output line)."""
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary) / "copy"
        shutil.copytree(directory, work, symlinks=True)
        result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=work,
                                capture_output=True, text=True, timeout=1800, env=clean_environment())
        lines = result.stderr.strip().splitlines() or ["no output"]
        return result.returncode == 0, " ".join(line for line in lines if re.match(r"Ran |OK|FAILED", line)) or lines[-1]


def load_contract(name):
    path = ROOT / "contracts" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def changes(name, old, new):
    """Files that differ between two commits, for review before any code runs."""
    mirror = cache_dir() / name / "mirror.git"
    return git("--git-dir", mirror, "diff", "--name-status", "--no-renames", old, new).splitlines()


def check(name, lock, ref, source=None, execute=False, run_tests=False, contract=None):
    entry = lock[name]
    resolve(name, source or entry["url"], entry["commit"])
    commit = resolve(name, source or entry["url"], ref)
    directory, fresh = materialize(name, commit)
    contract = load_contract(name) if contract is None else contract
    report = {"name": name, "ref": ref, "commit": commit, "digest": fresh, "current": entry["commit"],
              "changed_files": changes(name, entry["commit"], commit), "executed": execute, "problems": []}
    if contract is None:
        report["problems"].append("no contract for this project: compatibility is unknown")
    else:
        report["problems"] += check_contract(directory, contract, execute)
    gone, report["new_guides"] = check_routes(name, directory)
    report["problems"] += gone
    license_file = directory / entry["license_file"]
    actual = hashlib.sha256(license_file.read_bytes()).hexdigest() if license_file.exists() else None
    if actual != entry["license_sha256"]:
        report["problems"].append("the license file changed: read it before updating")
    if run_tests:
        passed, report["tests"] = upstream_tests(directory)
        if not passed:
            report["problems"].append("the project's own tests fail here")
    return report


def update(name, lock, ref, path=LOCK, **options):
    """Pin a new commit only if every check passes. The replaced pin is kept for rollback."""
    if not options.get("execute"):
        raise UpstreamError("update needs --run: review the output of check first, then allow the new code to run")
    report = check(name, lock, ref, **options)
    if not report["problems"] and report["commit"] != lock[name]["commit"]:
        materialize(name, report["commit"])  # the code has just run: make sure it left its own files alone
        entry = lock[name]
        entry.setdefault("previous", []).insert(0, {key: entry[key] for key in ("version", "commit", "digest")})
        entry.update(version=ref, commit=report["commit"], digest=report["digest"])
        write_lock(lock, path)
        report["updated"] = True
    return report


def rollback(name, lock, path=LOCK):
    entry = lock[name]
    if not entry.get("previous"):
        raise UpstreamError(f"{name}: no earlier version is recorded")
    entry.update(entry["previous"].pop(0))
    write_lock(lock, path)
    return entry["version"]


def component_decisions(path, project):
    """Read a local index of review descriptions. Keep the last decision per component and revision."""
    def unique(pairs):
        row = dict(pairs)
        if len(row) != len(pairs):
            raise UpstreamError("duplicate field in component decisions")
        return row

    rows = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(rows, list):
        raise UpstreamError("expected a list of component decisions")
    index = {}
    for number, row in enumerate(rows, 1):
        fields = ("project", "revision", "component", "need", "decision", "reason", "test", "reopen")
        if (not isinstance(row, dict)
                or not all(isinstance(row.get(k), str) and row[k].strip() for k in fields)
                or not COMMIT.fullmatch(row["revision"])
                or row["decision"] not in ("adapter", "independent", "defer", "reject")):
            raise UpstreamError(f"invalid component decision at row {number}")
        if row["project"] == project:
            index.setdefault(row["revision"], {})[row["component"]] = number
    return index


def watch(name, entry, limit=30, decisions=None):
    """Read-only list of releases and open pull requests from the public GitHub API."""
    match = re.match(r"https://github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?/?\Z", entry["url"])
    if not match:
        raise UpstreamError(f"{name}: only github.com projects can be watched")

    def get(path):
        request = urllib.request.Request(f"https://api.github.com/repos/{match[1]}/{path}",
                                         headers={"User-Agent": "broots", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(request, timeout=20) as response:
            links = getattr(response, "headers", {}).get("Link", "")
            return json.loads(response.read(8_000_000)), 'rel="next"' in links

    index = component_decisions(decisions, entry["url"]) if decisions is not None else None
    # An older proposal can have a new head even when it is far down the creation list.
    order = "updated" if index is not None else "created"
    tags, more_tags = get("tags?per_page=10")
    pulls, more_pulls = get(f"pulls?state=open&sort={order}&direction=desc&per_page={limit}")
    if not all(isinstance(rows, list) and all(isinstance(row, dict) for row in rows)
               for rows in (tags, pulls)):
        raise UpstreamError("incomplete watch response")
    if (any(not isinstance(tag.get("name"), str) for tag in tags)
            or any(not isinstance(p.get("created_at"), str) for p in pulls)):
        raise UpstreamError("invalid tag or pull request in watch response")
    report = {"pinned": entry["version"], "latest_tags": [tag["name"] for tag in tags],
              "open_pull_requests": [{"number": p["number"], "title": p["title"], "created": p["created_at"][:10]}
                                     for p in pulls]}
    if index is not None:
        def lookup(item, key):
            ref = item.get(key)
            sha = ref.get("sha") if isinstance(ref, dict) else None
            if not isinstance(sha, str) or not COMMIT.fullmatch(sha):
                raise UpstreamError("missing revision in watch response")
            return {"revision": sha, "decision_rows": sorted(index.get(sha, {}).values())}

        report["more_pages"] = {"tags": more_tags, "open_pull_requests": more_pulls}
        report["tag_reviews"] = [dict(tag=tag["name"], **lookup(tag, "commit")) for tag in tags]
        for result, pull in zip(report["open_pull_requests"], pulls):
            result.update(lookup(pull, "head"))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots upstream", description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["status", "install", "verify", "check", "update", "rollback", "watch", "run"])
    parser.add_argument("name", nargs="?")
    parser.add_argument("--ref", help="tag, branch or commit to check")
    parser.add_argument("--source", help="install and check only: local clone to fetch from instead of the locked URL")
    parser.add_argument("--run", action="store_true", help="execute the scripts we rely on (runs the new version's code)")
    parser.add_argument("--tests", action="store_true", help="execute the project's own tests (runs its code)")
    parser.add_argument("--decisions", help="watch only: local component decisions in JSON")
    parser.add_argument("--lock", default=str(LOCK))
    # Everything after -- belongs to the upstream script.
    argv = list(sys.argv[2:] if argv is None else argv)
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    args = parser.parse_args(argv[:argv.index("--")] if "--" in argv else argv)
    try:
        if args.decisions is not None and args.action != "watch":
            raise UpstreamError("--decisions is only for watch")
        lock = read_lock(args.lock)
        if args.action == "status":
            for name, entry in lock.items():
                present = (cache_dir() / name / entry["commit"]).exists()
                print(f"{name} {entry['version']} {entry['commit'][:12]} {'installed' if present else 'not installed'}")
            return 0
        if args.name not in lock:
            raise UpstreamError(f"unknown project; known: {', '.join(lock)}")
        if args.action in ("check", "update") and not args.ref:
            raise UpstreamError("--ref is required")
        if args.action == "update" and args.source:
            raise UpstreamError("update reads only the locked URL, so that others can install the same commit")
        if args.action == "install":
            print(install(args.name, lock, args.source))
        elif args.action == "verify":
            print(f"{args.name}: files match the lock at {verify(args.name, lock)}")
        elif args.action in ("check", "update"):
            options = dict(source=args.source, execute=args.run, run_tests=args.tests)
            report = (check(args.name, lock, args.ref, **options) if args.action == "check"
                      else update(args.name, lock, args.ref, path=args.lock, **options))
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return int(bool(report["problems"]))
        elif args.action == "rollback":
            print(f"{args.name}: back to {rollback(args.name, lock, args.lock)}")
        elif args.action == "watch":
            print(json.dumps(watch(args.name, lock[args.name], decisions=args.decisions), ensure_ascii=False, indent=2))
        else:
            if not extra:
                raise UpstreamError("name a script after --")
            return run_python(verify(args.name, lock), *extra).returncode
    except (UpstreamError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
