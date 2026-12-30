# When something went wrong

For the maintainer and the maintaining agent. An agent prepares; **the owner decides** about withdrawing, publishing and changing keys.

| | Sign | First, within the hour |
|---|---|---|
| **A** | Private data in the repository, an issue or a release | Hide or remove it, then talk about it. Say honestly that forks, e-mails and caches keep copies |
| **B** | A harmful version, or a release nobody made | Withdraw the version, see below. Switch Actions off |
| **C** | The account or a key is in strange hands | Owner: end all sessions, new password and keys, look through the log of the account. Then B |
| **D** | A weakness was reported | Answer, reproduce it with an invented family, keep it private until there is a version without it |
| **E** | kinship or another project was changed at its source | `upstream rollback`, leave the lock alone, tell them |

## Withdraw a version

1. Add it to `WITHDRAWN` in `broots/__init__.py`, with one sentence that says what is wrong. `broots about --online` reads this list from `main` and prints STOP to everybody who has that version and looks.
2. Write a warning at the top of the release and of the README. Releases cannot be changed or replaced: that is on purpose.
3. Release a new number from the last good state. A tag is never moved.
4. The branch `plugin` gets the new version from the same workflow. Tell the catalogues if they keep copies.
5. Publish an advisory: which versions, what could happen, how to find out, what to do. No blame, no family data.

**Limits.** broots has no way to reach its users: there is no list of them, and nothing updates by itself. A version that nobody asks for news stays as it is.

## Bring a family back

`broots backup --check copy.zip`, then `broots backup --restore copy.zip NEW-FOLDER`. It never writes into a folder that has something in it. Compare, then decide which one to keep. Then `broots start NEW-FOLDER` for the programs and the protection from git. Earlier versions of files are not in a copy. As long as the old folder lives: `broots store versions`, `broots store restore`.

## Afterwards

A test that fails without the correction, a line in the changelog, a line in [the threat model](THREAT_MODEL.md). If a check could have found it, add the check and not a rule for people.
