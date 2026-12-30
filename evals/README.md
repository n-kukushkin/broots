# Trying the instructions on an AI

Programs have tests. Instructions need a different check: what does an agent really do with them?

```sh
python3 evals/run.py first-message /tmp/trial-1
python3 evals/run.py old-archive /tmp/trial-2
```

Each command starts a new family folder, sends the messages of the case to Claude Code and saves the conversation. It spends your own usage: about $0.10-0.20 at API prices with Sonnet. Compare with the "expect" list by eye. The families in the cases are invented, except in `web-search`: Albert Kemp was a real soldier of the First World War, described on public museum and archive pages. One run proves little, because replies differ.

`python3 evals/run.py CASE OUT --agent codex` asks Codex instead, `--model` names another model. `python3 evals/score.py OUT ...` then opens the records and judges what a program can judge: words kept whole, everybody connected, the right relations, nobody dead without a reason, nothing told that counts as proven, not too many questions. The six cases `told-...` listed there have such checks. A passed check is not a good conversation.

The agent may use the tools you allow. For a closed trial pass `--settings` with a sandbox that blocks the network and your home folder.

## What we have learned

[All results, with cost and time](RESULTS.md). Nearly all are single runs, held and judged by ourselves.

- **It is not shown that broots finds more** than the same model without instructions. In small cases the plain model also kept namesakes and memories apart.
- **What we saw with the instructions, mostly:** a written record in files, a scheme of a family told in one breath, a next step, and searches noted even when they found nothing. In one early trial nothing was written down.
- **A program that reaches a database helps** where a reader of web pages cannot. Where the web describes the way well, it added little.
- **Weak points we saw:** too many questions about papers at home, a parent written once without "possibly", an answer in the wrong language. Some are corrected and not tried again.

You can help: run a case with another agent or language and [send us what happened](https://github.com/n-kukushkin/broots/discussions).
