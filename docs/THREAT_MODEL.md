# What can go wrong, and who prevents it

Three parties stand between a hostile text and your files. broots can only promise its own part.

| | broots guarantees, with tests | Your AI app has to | Only your system can |
|---|---|---|---|
| Reading | Its programs read the family folder and the files you name. `book` follows no path out of it | Ask before the agent opens other folders | Hide the rest of the computer: another account, a virtual machine |
| Writing | Files change completely or not at all; originals and imported trees are not touched; a book, a copy or an export overwrites nothing foreign | Ask before other changes | Keep copies in another place |
| Network | Only `about --online`, `sources`, `module`, `tasks`, and `upstream`, which read public pages of GitHub, or the address of a module you add yourself, and never tell your question or your family; `feedback send`, which publishes the text you have seen | Ask before the agent opens a site or sends anything | Close the network for a program |
| Letters, papers, money | broots cannot send or pay. A yes is bound to the exact text, address, papers and price | Send only after your yes | Your mail and your bank ask again |
| Hidden instructions in a document | Programs treat it as text, and show signs that are invisible or turn the direction of writing | Not obey it. **No one can guarantee this today** | Limit what an agent that was misled can reach |

A guide tells the agent the same rules. That is an instruction and no wall: a model can fail to follow it.

## Risks, the largest first

| Risk | What stands against it | What is left |
|---|---|---|
| A web page, a scan or a GEDCOM note gives the agent orders | The rule in `SKILL.md` and the guides that sources are data; hidden signs shown; consent bound to one text; tests with invented hostile files; [a trial](../evals/cases/orders-in-papers.json) in which the agent obeyed none of the orders and told the person, two runs with one model | High. Depends on the model and its app. Do not let it work without questions on papers of strangers |
| The one account of the maintainer is taken over | Tags and history cannot be rewritten, releases cannot be changed, a release is built only from a tag on `main` | High. Whoever has the account can publish a new, bad version. It would be visible, not hidden |
| A harmful change is merged | Tests on Linux and Windows, every week on a Mac, a judge of risk that the change cannot alter, an independent review of exactly that commit for dangerous files, outside code runs without secrets | Medium. Two agents of one owner are not two people |
| A living person appears in a book or a letter | `book` leaves out everybody not marked as dead and looks for their full names; a contradiction stops the book | Medium. A first name, a description or a face is not recognised. Read it yourself |
| Somebody finds the family folder: a stolen computer, a shared cloud | Kept out of git; the index, a copy and a folder made from a copy can be read by their owner only | Medium. Nothing is encrypted. Use the encryption of your system |
| The record is lost or damaged | Complete or no change, the earlier state comes back after a crash, `backup` with a check | Medium. A copy on the same disk is none |
| A broken or endless file stops a program | Limits for size and depth; a refusal in a sentence | Low |
| kinship or another project is changed at its source | A fixed commit and digest; new versions are not run without a decision; rollback | Low until somebody updates without reading |
| A package that broots depends on is poisoned | There is none: Python alone | None for broots. Python and your AI app have their own |

Tests: [`test_hostile.py`](../tests/test_hostile.py), [`test_risk.py`](../tests/test_risk.py). Looked at last on 29 December 2026; again with every change that opens a new way in or out.
