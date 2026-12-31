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

## A read-only check before updating

From a separate, trusted candidate checkout run
`python3 run.py update --plan FOLDER`. This prints JSON and neither downloads
nor installs a release. It checks the installed manifest against the candidate
package and checks local files at candidate paths. It never opens a path just
because an old manifest names it. Removed paths are counted, not inspected.
It does not inspect stories, scans or family records. It does not authenticate
a checkout, prove that an update is safe or verify a backup.

## Proposed automatic checks for a long-running case

1. At the start of a session, at most weekly, check release metadata if enabled.
   Select an explicitly allowed channel. Include pre-releases only by opt-in.
   Pin the approved tag and full commit outside the family archive. Never run
   the product development branch against a live family by default.
2. Stage a trusted candidate separately. Check its revision against the pin
   and run the plan above. A version string alone cannot identify the program.
   A different build under the same version, a downgrade, missing files, local
   edits, removed paths or an unreadable manifest require review. An unmanaged
   archive needs a separate pilot. Do not initialize it automatically.
3. With a verified backup, run the candidate on invented records first. Only
   the family operator may repeat on an approved minimal copy. Compare counts,
   stable IDs, evidence links, privacy filtering and known answers. Share only
   aggregate results and fictional reproductions with product maintainers.
4. After explicit approval and with writers stopped, switch only the tested
   component. Keep the previous pin and a restorable snapshot. Check again
   before resuming writes. On failure revert the program and verify the old
   data. Never overwrite work added since a snapshot.

Only the local plan is implemented here. Scheduling, release verification,
switching and restoration are operator responsibilities.

## Local edits during installation

The update checks packaged code and data against the installed and incoming
digests before it writes anything. If a candidate path contains a local edit,
stop and compare the files in a separate copy. Keep the original installation.
Changed Markdown guides and the launcher still stay in place with an incoming
copy under `.broots/new`. The updater only cleans up unchanged obsolete files
in the packaged program and the former family-book skill. Other retired
skills may need manual review. A manifest entry alone cannot remove family.md.
Update skips files and incoming copies that already match the candidate.
It still restores missing package files and records a version change even
when the package contents are identical.
If cleanup stops, retry with the same candidate. The old manifest stays in
place until cleanup finishes. This check does not provide a transaction. Keep writers stopped during updates.

## Did the family switch?

The plan reports three separate facts.

- `state` compares the recorded version and manifest with the candidate.
- `candidate_files_match` checks the bytes at every candidate path on disk.
  `candidate_files_different` counts changed or absent candidate files,
  including new paths. Custom instructions can cause a mismatch even when
  `state` is `same`. Extra files outside the candidate list are not checked.
- Neither value establishes daily use. Record the installed release, which
  command ran on a real task, its outcome and which old tool it replaced
  in a private log. Keep trials separate. An unmanaged folder has no match
  result. Do not count it as a successful installation.

If you edit an incoming copy in `.broots/new` while keeping your custom
instructions, a later update can need that same path. The plan counts such
conflicts in `pending_conflicts`. The update stops before the first write
if a pending copy differs from both the previous and incoming package.
Save your draft elsewhere in the private folder, move it out of the way
and repeat the preview. Preview and installation both reject damaged or
ambiguous installation manifests.
