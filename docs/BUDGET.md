# Shared research limits: coordinator prototype

This internal module is for local trials. No schedule, account connection,
automatic spending, command or agent integration is enabled. The coordinator
alone supplies the approved policy. Helpers must never choose their own
ledger, account, limits or identifiers.

Use a single absolute path in a private local directory for all helpers.
Keep the SQLite file outside the repository and out of exports. It contains
opaque local account and attempt IDs, times, windows and reserved bounds.
Do not use account addresses, keys, family names or research text as IDs.

Before each attempt, recheck consent, stop state, time, computer load and
provider access. Supply every applicable window to `broots.budget.reserve`.
Only the exact return value `reserved` permits dispatch. Errors stop work.
A repeated ID never permits a second dispatch. A real retry needs a new ID
and consumes another step. Call `finish` only after confirming the attempt
has ended, including failed or interrupted work. Never automatically restart it.
Use the original account and attempt strings. A repeated finish keeps the first
completion time. A missing ledger, unknown reservation or clock earlier than
the start of an unfinished attempt stops reconciliation.

After a restart, use `broots.budget.pending(path, account)` on an existing
budget ledger to list unfinished attempt IDs for that account, oldest first.
If the ledger is missing or unreadable, stop and check the path. Compare each
ID with the coordinator's task records. A reservation alone does not show
whether work started. The list is a read-only snapshot. It never grants a
retry, refunds a step or replaces a fresh usage reading.

- A step cap is exact for calls through this ledger. It cannot count work
  outside the coordinator. Use UTC seconds and fixed half-open windows.
- A percentage cap uses basis points of total account usage in a fixed
  provider window. For example, 2000 means 20 percent used across all work.
  Each window needs a measurement no older than 60 seconds including all
  completed usage up to the observation, and a known upper bound for the
  next attempt. Without both, pause. Estimates do not qualify.
- Reservations count until a newer reading covers completion. Reconcile
  outstanding work across a reset before continuing. A daily reset does
  not refill a weekly allowance. If a provider corrects a reset time or
  you approve a new percentage limit, pause until a fresh reading covers
  every finished attempt without a bound for that exact window. Any such
  attempt still in progress must finish first.
- External usage after a reading cannot be controlled. There is no hard
  guarantee for other clients. Do not change accounts, drop limits, switch
  to a paid API or substitute a step cap without explicit approval.

The caller must keep the same account alias and policy across calls, with
one percentage cap per distinct window. Use a separate explicit review
for policy changes. This prototype has no provider adapters or enforcement
outside cooperating callers. Never delete a ledger to recover capacity.
