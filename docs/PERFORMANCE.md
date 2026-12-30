# Performance and cost

Measured on 29 December 2026 with `python3 ci/bench.py` on one MacBook with Apple silicon, Python 3.14, invented families. Measure again before you claim that something became faster, on the same computer, before and after.

## The program

| What | 100 people | 1,000 | 10,000 | 100,000 (1) |
|---|---|---|---|---|
| Read all files, as every command does | 7 ms | 52 ms | 0.5 s | 39 s |
| Build the index, once | 22 ms | 0.15 s | 1.5 s | 159 s |
| A question to the index: name, one card, ancestors, words | under 1 ms | under 1 ms | under 1 ms | 2 to 43 ms |
| A new program that asks one question | 2 ms | 2 ms | 2 ms | 7 ms |
| Change one link in the tree, safely | 15 ms | 78 ms | 0.8 s | 51 s |
| The index follows that change | 17 ms | 0.15 s | 1.5 s | 91 s |
| Write one story, safely | 6 ms | 41 ms | 0.45 s | 22 s |
| The index follows that story | 2 ms | 2 ms | 3 ms | 63 ms |
| Contradictions in dates and links | 6 ms | 48 ms | 0.5 s | not measured |
| Size of the tables, of the index | 0.1, 1.1 MB | 1.1, 3.3 MB | 11, 25 MB | 113, 249 MB |

100 people with 100,000 sources and 1,000,000 statements (1): reading 14 s, index once 154 s and 628 MB, afterwards 2 to 3 ms for a question and 0.2 s for the card of somebody with 10,000 statements.

(1) Measured with the program held back to half of the processor's time beside other work, so three to five times slower than the other columns. An honest upper bound, not a comparison.

**What this means.** A family of some thousand people needs no more. Beyond 10,000 a change of one row costs a second or more, because the tables are text and are written whole, and the index reads a changed table whole. That is the price of files that a person can open and keep without broots. Nobody with 100,000 people has asked yet; the way would be a table divided by families, not a server.

**Found by measuring:** `check` went through all links again for every mother. With 10,000 people that took over a minute on a busy computer; now the whole step takes half a second. Results are the same.

## The words an agent has to read

The larger part of the cost of a research is not the program but what the agent reads again with every step. Tokens are estimated as letters divided by four.

| When | Read | Tokens |
|---|---|---|
| The skill is offered, every conversation | its description | 170 |
| First message | `SKILL.md`, `guides/start.md` | 6,900 |
| Going on, our example with 20 people, until 0.11 | and the whole `family.md` | + 4,600 |
| Going on, from 0.12 | and `broots brief` | + 400 |
| A letter to an archive, a book, memories, a tree | one guide each, only when it comes to that | 2,000; 4,200; 1,300; 1,100 |

The record grows with the family and `brief` hardly does: that is where the saving comes from. How much a whole research becomes cheaper has not been measured yet.

## Rules for new functions

Three questions: what does it give to the person, what does it cost each time it runs, what does it cost to keep. What a program can find out no model is asked. Instructions for a special case go into a guide of their own, not into `SKILL.md`.
