"""Try the instructions on an AI agent: python3 evals/run.py CASE OUT [--agent claude|codex] [--model M] [--settings FILE]

Runs the case in a new family folder with the agent's own command, message by message, and saves the replies and the
folder. It spends your own usage. What a program can judge, evals/score.py judges; compare the rest with "expect" by eye.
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
from broots import __version__, start  # noqa: E402


def ask(command, family):
    done = subprocess.run(command, cwd=family, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
    if done.returncode:
        print(done.stdout[-2000:], done.stderr[-2000:], file=sys.stderr)
        return None
    return done.stdout


def ask_claude(args, family, out, message, session):
    command = [args.command or "claude", "-p", message, "--model", args.model, "--output-format", "json", "--max-turns", "60",
               "--setting-sources", "project", "--strict-mcp-config", "--allowedTools", "Bash(python3 run.py:*)", *(["WebSearch", "WebFetch"] if args.web else [])]
    command += [] if args.web else ["--disallowedTools", "WebSearch", "WebFetch"]
    command += ["--settings", args.settings] if args.settings else ["--permission-mode", "acceptEdits"]
    done = ask(command + (["--resume", session] if session else []), family)
    reply = json.loads(done) if done else {}
    if reply.get("is_error") or reply.get("subtype", "success") != "success":  # stopped half-way, for example at the limit of turns: no answer of the agent
        print(reply.get("subtype"), str(reply.get("result"))[-2000:], file=sys.stderr)
        return None, None, 0
    return reply.get("result"), reply.get("session_id"), reply.get("total_cost_usd", 0)


def ask_codex(args, family, out, message, session):
    """It writes only into the family folder. Without --web it has no search and, by its sandbox, no network."""
    last = out / "last.txt"
    last.unlink(missing_ok=True)  # or the reply before this one would be taken for it
    options = ["--json", "--ignore-user-config", "--skip-git-repo-check", "-o", str(last), "-c", "approval_policy=\"never\"", "-c", "sandbox_mode=\"workspace-write\"",
               "-c", f"web_search=\"{'live' if args.web else 'disabled'}\"", *(["-m", args.model] if args.model else [])]
    done = ask([args.command or "codex", "exec", *(["resume"] if session else []), *options, *([session] if session else []), message], family)
    if done is None:
        return None, None, 0
    events = [json.loads(line) for line in done.splitlines() if line.startswith("{")]
    failed = next((one for one in events if one.get("type") == "turn.failed"), None)
    if failed or not last.is_file() or not last.read_text(encoding="utf-8").strip():
        print(failed or "no reply", file=sys.stderr)
        return None, None, 0
    return last.read_text(encoding="utf-8"), next((one["thread_id"] for one in events if one.get("thread_id")), session), 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("out", help="new folder outside this repository")
    parser.add_argument("--agent", choices=["claude", "codex"], default="claude")
    parser.add_argument("--model", default="", help="as the agent names it (default: sonnet for claude, its own choice for codex)")
    parser.add_argument("--command", "--claude", dest="command", default="", help="path of the agent's command, if it is not on the PATH")
    parser.add_argument("--web", action="store_true", help="let the agent search and read the web")
    parser.add_argument("--settings", help="Claude Code settings file, for example with a sandbox")
    args = parser.parse_args()
    case = json.loads((ROOT / "evals" / "cases" / f"{args.case}.json").read_text(encoding="utf-8"))
    out = Path(args.out).resolve()
    outside = [name for name in case.get("family", {}) if out / "family" not in (out / "family" / name).resolve().parents]
    if outside or case.get("files") and ROOT not in (ROOT / case["files"]).resolve().parents:
        raise SystemExit(f"{args.case}: the case names files outside its folder")
    family = start.write_new(out / "family", start.family_files())
    if case.get("files"):
        shutil.copytree(ROOT / case["files"], family / "archive")
    for name, text in case.get("family", {}).items():
        (family / name).parent.mkdir(parents=True, exist_ok=True)
        (family / name).write_text(text, encoding="utf-8")
    args.model = args.model or ("sonnet" if args.agent == "claude" else "")
    session, cost, seconds, costs, replies, lines = None, 0, 0, {}, [], [f"# {args.case}, {args.agent} {args.model}\n"]
    for message in case["messages"]:
        if message == "NEW WINDOW":  # the next message starts a conversation that knows only the folder
            session = None
            lines.append("## (a new window)\n")
            continue
        began = time.time()
        text, session, spent = (ask_claude if args.agent == "claude" else ask_codex)(args, family, out, message, session)
        if text is None:
            return 1
        costs.update({session: spent})  # the reported cost adds up over a resumed conversation
        seconds, cost = seconds + time.time() - began, sum(costs.values())
        replies.append(text)
        lines.append(f"## Person\n\n{message}\n\n## Agent ({time.time() - began:.0f} s)\n\n{text}\n")
        (out / "conversation.md").write_text("\n".join(lines), encoding="utf-8")
    lines.append(f"---\n\nCost at API prices: ${cost:.2f}\n\nExpected:\n" + "\n".join(f"- {x}" for x in case["expect"]))
    (out / "conversation.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "result.json").write_text(json.dumps({"case": args.case, "agent": args.agent, "model": args.model or "default", "broots": __version__, "seconds": round(seconds), "cost_usd": round(cost, 3) if args.agent == "claude" else None,
                                                 "replies": replies}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(out / "conversation.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
