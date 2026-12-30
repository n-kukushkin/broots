"""How dangerous a change is, by the files and lines it touches. No model is asked, nothing of the change is run.

    python3 ci/risk.py [--base origin/main]                       a change on this computer
    python3 ci/risk.py --files F.json --reviews R.json --head SHA --author WHO    in the workflow "risk review", with what GitHub answers

high    it can act on the computers of users, on the checks themselves or on the release: a second pair of eyes has to have looked at exactly this commit
medium  other programs, and data that agents read
low     texts for people, invented examples, added tests that start no program

A review counts when the owner wrote it on this commit, beginning with "Independent review", with lines "reviewer:", "written by:" (another one) and
"result: accept". Any new commit needs a new one. GitHub cannot know whether two agents of one account are two: that is a promise, kept in public.
"""
import argparse
import json
import re
import subprocess
import sys

HIGH = [
    (r"\.github/|\.githooks/|ci/", "the checks, the release, or who may do what"),
    (r"(?:.*/)?(?:SKILL|AGENTS|CLAUDE)\.md$|broots/guides/", "instructions that agents of all users obey"),
    (r"\.claude-plugin/|\.codex-plugin/|\.cursor-plugin/|\.agents/|gemini-extension\.json$|pyproject\.toml$|run\.py$|broots/__(?:init|main)__\.py$", "how broots is installed and started"),
    (r"broots/(?:start|upstream|about|backup)\.py$|broots/upstream\.lock\.json$", "installing, updating, and the code of others"),
    (r"broots/(?:commits|textio)\.py$", "writing files"),
    (r"broots/(?:case|privacy|feedback|inquiry|together)\.py$", "what is kept from others, or leaves with a consent"),
    (r"README\.md$|docs/(?:INSTALL|QUICKSTART)\.md$|docs/.*\.html$", "what people give to their agent, or open in a browser"),
    (r"SECURITY\.md$|docs/(?:THREAT_MODEL|SECURITY_ARCHITECTURE|INCIDENT_RESPONSE|MAINTAINING)\.md$|LICENSE$|NOTICE$", "the rules"),
]
LOW = r"docs/|examples/|tests/|evals/[^/]+\.md$|[A-Z_]+\.md$|\.gitignore$|\.gitattributes$"
ADDED = [
    (r"\b(?:urllib|http\.client|socket|ftplib|smtplib|ssl|webbrowser|requests|httpx|aiohttp)\b", "opens the network"),
    (r"\b(?:subprocess|os\.(?:system|popen|exec\w*|spawn\w*)|pty|ctypes|multiprocessing)\b", "starts another program"),
    (r"\b(?:eval|exec|compile|__import__)\s*\(|\bimportlib\b|\bpickle\b|\bmarshal\b", "runs text as a program"),
    (r"\b(?:rmtree|unlink|os\.remove|rmdir|chmod|symlink)\b", "deletes files or changes rights"),
    (r"\bos\.environ\b|\bgetenv\b|\.ssh\b|\bkeyring\b|\btoken\b", "reads the surroundings or keys"),
]
WEAKER = re.compile(r"^\s*(?:def test_|self\.(?:assert|fail)|assert )")


def judged(files):
    """(level, [reasons]) of [{filename, status, patch, previous_filename}]"""
    level, why = 0, []

    def tell(how, name, reason):
        nonlocal level
        level = max(level, how)
        why.append((how, f"{name}: {reason}"))
    for one in files:
        name, patch = one["filename"], one.get("patch")
        for path in filter(None, (name, one.get("previous_filename"))):
            for pattern, reason in HIGH:
                if re.match(pattern, path):
                    tell(2, path, reason)
            if not re.match(LOW, path):
                tell(1, path, "a program, or data that agents read")
        if one.get("status") == "removed" and name.startswith("tests/"):
            tell(2, name, "a test is taken away")
        before = one.get("previous_filename")
        if before and before.startswith("tests/") and not re.match(r"tests/test_\w+\.py$", name):
            tell(2, name, "a test that is not found any more under this name")
        if patch is None:
            if one.get("changes", 1):
                tell(2, name, "GitHub does not show this change, it is too large or no text")
            continue
        lines = [line for line in patch.split("\n") if not line.startswith(("+++", "---"))]
        added, gone = ([line[1:] for line in lines if line.startswith(sign)] for sign in "+-")
        if name.startswith("tests/") and (lost := sum(bool(WEAKER.match(line)) for line in gone)) > sum(bool(WEAKER.match(line)) for line in added):
            tell(2, name, f"fewer tests or assertions than before ({lost} lines gone)")
        elif name.startswith("tests/") and any(WEAKER.match(line) for line in gone):
            tell(1, name, "an existing test says something else now")
        if any(re.search(r"\bskip(?:If|Unless|Test)?\b|expectedFailure", line) for line in added) and name.startswith("tests/"):
            tell(2, name, "a test is skipped")
        if name.startswith("tests/") and any(re.match(r"\s*(?:return|sys\.exit\(.*\)|os\._exit\(.*\))\s*(?:#.*)?$", line) for line in added):
            tell(2, name, "a test may end before it has looked")
        if name.endswith((".py", ".sh")):
            for pattern, reason in ADDED:
                if any(re.search(pattern, line) for line in added):
                    tell(1 if name.startswith("tests/") else 2, name, reason)
    if len(files) >= 300:
        tell(2, "the whole", "more files than anybody reads")
    return ("low", "medium", "high")[level], [reason for how, reason in sorted(dict.fromkeys(why), key=lambda one: -one[0]) if how == level]


def documented(files, body):
    """Empty when the change touches documents or says in one line why none has to change."""
    names = [one["filename"] for one in files]
    if not any(re.match(r"broots/|SKILL\.md$|run\.py$", name) for name in names) or any(re.match(r"(?:docs/.+|[A-Z_]+)\.md$", name) and name != "SKILL.md" for name in names):
        return ""
    said = re.search(r"^Documentation:[ \t]*(\S.{9,})$", (body or "").replace("\r", ""), re.M)
    return "" if said else 'no document changes. Change it here, or write a line "Documentation: not needed, because ..." into the description'


def accepted(reviews, head):
    """The review that lets this very commit through, or why there is none."""
    said, refused = "no independent review yet", False
    for one in reviews:
        body = one.get("body") or ""
        if one.get("author_association") != "OWNER":
            continue
        if one.get("state") == "CHANGES_REQUESTED":
            refused = True  # until GitHub says that this review was dismissed
        if one.get("state") not in ("COMMENTED", "APPROVED", "DISMISSED") or not body.startswith("Independent review"):
            continue
        if one.get("commit_id") != head or one.get("state") == "DISMISSED":
            said = "the review was of an earlier commit"
            continue
        told = {key: value.strip() for key, value in re.findall(r"^(reviewer|written by|result): *(.+?) *$", body, re.M)}
        if told.get("result") != "accept":
            said = "the last review does not accept it"  # and an older yes no longer counts
        elif not told.get("reviewer") or not told.get("written by") or told["reviewer"].casefold() == told["written by"].casefold():
            said = "the review does not name two different ones: who wrote the change and who looked at it"
        else:
            said = ""
    return "the owner has asked for changes" if refused else said


def local(base):
    git = lambda *args: subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
    names, found = git("diff", "--name-status", "--no-renames", "-z", f"{base}...HEAD").split("\0"), []
    for status, name in zip(names[::2], names[1::2]):
        patch = git("diff", "--no-renames", f"{base}...HEAD", "--", name)
        found.append({"filename": name, "status": "removed" if status == "D" else "modified", "patch": None if "\nBinary files " in patch else patch.partition("\n@@")[2]})
    return found


def main():
    parser = argparse.ArgumentParser(description="Say how dangerous a change is, and whether somebody independent has looked at it.")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--files")
    parser.add_argument("--reviews")
    parser.add_argument("--body", help="file with the description of the pull request, as JSON")
    parser.add_argument("--head", default="")
    parser.add_argument("--author", default="", help="OWNER, MEMBER ... as GitHub calls who sent the change")
    args = parser.parse_args()
    read = lambda name: json.load(open(name, encoding="utf-8"))
    pages = read(args.files) if args.files else [local(args.base)]
    files = [one for page in pages for one in page]
    level, why = judged(files)
    print(f"Risk: {level}")
    print("\n".join("- " + "".join(sign if sign.isprintable() else "?" for sign in reason) for reason in why[:40]))
    if not args.files:
        return 0
    lacking = documented(files, read(args.body) if args.body else "")
    print(f"\nDocuments: {lacking or 'looked after'}")
    if level == "low" or level == "medium" and args.author == "OWNER":
        return int(bool(lacking))
    missing = accepted([one for page in read(args.reviews) for one in page], args.head)
    print(f"\nIndependent review: {missing or 'accepted for this commit'}. How: docs/MAINTAINING.md")
    return int(bool(missing or lacking))


if __name__ == "__main__":
    sys.exit(main())
