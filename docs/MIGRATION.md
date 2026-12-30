# Moving to a new version, and back

A family folder outlives versions of broots. The rule: a newer broots reads what an older one has written, without being asked and without changing it by the way.

| From | What happens |
|---|---|
| 0.11.0 and earlier, `family.md` or registers | Nothing. The files stay as they are |
| 0.11.0, a tree | Read as it is. If the computer stopped during a save by 0.11.0, a finished save is kept and an unfinished one taken back |
| Any version, `.broots/index.sqlite` | Made from the files; broots makes it anew when its form has changed. It may be deleted at any time |
| A folder of the skill kinship | `broots check` reads its registers; nothing is written there |

New files that an older version does not know: `requests.jsonl`, `changes.jsonl`, `.broots/`. It leaves them alone.

**Back to 0.11.0:** install that version again. It reads `family.md`, the registers and the tree that 0.12.0 has written. It does not know the letters in `requests.jsonl`, and does not notice when two programs write at once.

**Before a change of a format** the change needs: a reader for the old form, a trial with a folder written by the last released version, the way back, and a line in this table. A copy of the family folder before the update is always right; it holds everything.
