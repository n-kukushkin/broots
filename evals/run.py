"""Try the instructions on an AI agent: python3 evals/run.py CASE OUT [--model M] [--settings FILE]

Runs the case in a new family folder with the `claude` command, message by message, and saves the replies and the
folder. It spends your own usage. Compare the result with "expect" in the case by eye: there is no automatic score.
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from broots import start  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("out", help="new folder outside this repository")
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--claude", default="claude", help="path of the claude command")
    parser.add_argument("--web", action="store_true", help="let the agent search and read the web")
    parser.add_argument("--settings", help="Claude Code settings file, for example with a sandbox")
    args = parser.parse_args()
    case = json.loads((ROOT / "evals" / "cases" / f"{args.case}.json").read_text(encoding="utf-8"))
    out = Path(args.out).resolve()
    family = start.write_new(out / "family", start.family_files())
    if case.get("files"):
        shutil.copytree(ROOT / case["files"], family / "archive")
    for name, text in case.get("family", {}).items():
        (family / name).write_text(text, encoding="utf-8")
    session, cost, costs, lines = None, 0, {}, [f"# {args.case}, {args.model}\n"]
    for message in case["messages"]:
        if message == "NEW WINDOW":  # the next message starts a conversation that knows only the folder
            session = None
            lines.append("## (a new window)\n")
            continue
        command = [args.claude, "-p", message, "--model", args.model, "--output-format", "json", "--max-turns", "60",
                   "--setting-sources", "project", "--strict-mcp-config",
                   "--allowedTools", "Bash(python3 run.py:*)", *(["WebSearch", "WebFetch"] if args.web else [])]
        command += [] if args.web else ["--disallowedTools", "WebSearch", "WebFetch"]
        command += ["--settings", args.settings] if args.settings else ["--permission-mode", "acceptEdits"]
        command += ["--resume", session] if session else []
        began = time.time()
        done = subprocess.run(command, cwd=family, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if done.returncode:
            print(done.stdout[-2000:], done.stderr[-2000:], file=sys.stderr)
            return 1
        reply = json.loads(done.stdout)
        # The reported cost adds up over a resumed conversation.
        costs[reply["session_id"]] = reply["total_cost_usd"]
        session, cost = reply["session_id"], sum(costs.values())
        lines.append(f"## Person\n\n{message}\n\n## Agent ({time.time() - began:.0f} s)\n\n{reply['result']}\n")
        (out / "conversation.md").write_text("\n".join(lines), encoding="utf-8")
    lines.append(f"---\n\nCost at API prices: ${cost:.2f}\n\nExpected:\n" + "\n".join(f"- {x}" for x in case["expect"]))
    (out / "conversation.md").write_text("\n".join(lines), encoding="utf-8")
    print(out / "conversation.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
