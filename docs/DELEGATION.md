# Trial of scoped helper proposals

This is a coordinator library for local tests. No helper is started.
There is no client integration, permission to spend, filesystem sandbox
or automatic change to family records.

1. The coordinator checks consent, budget and stop state separately. Use
   an absolute SQLite path in a private local directory outside exports.
   Supply opaque local task and attempt IDs, a model label and a UTC expiry
   in seconds. Never use names, paths or account details as identifiers.
2. Call `delegation.issue` with a neutral question and approved byte copies.
   Screen the material for prior opinions and identifying metadata first.
   Only send the returned grant's **packet** to the helper. Keep the grant
   and ledger in the trusted coordinator. Bind the grant to that callback.
   Do not accept a grant, role, model, isolation claim or ID from a helper.
3. Keep the exact proposal privately before calling `submit`. Readers return
   a transcription, auditors a finding, researchers a lead, archivists a
   draft and editors a revision. Treat their contents as untrusted text.
   Submission records a digest. It neither accepts the proposal nor
   authorizes sending, publishing or changing a fact.
4. For two readings use distinct task and attempt IDs with the same question,
   role and ordered pages. Keep answers apart until both are submitted.
   Call `compare` with both grants and exact answers. Matching text alone
   proves neither correctness nor independence.
5. Inspect `status` on restart. Use the original string IDs, even for digits.
   Only issuing a grant initializes the task ledger. If a recovery check fails,
   verify the ledger path before issuing anything. A submitted task cannot be submitted again.
   Call `stop` to revoke an open attempt. After expiry or revocation, check
   permissions again and use a fresh attempt ID. Do not retry automatically.

The ledger stores local identifiers, model, role, expiry, state and digests.
It does not store page bytes, questions or answers. A digest is not encryption.
The default mark is self-check. Only attest a clean context if it was actually
used. The highest mark here is separate, not isolated. With no tested barrier,
the library cannot stop a client from reading other files. Never describe a
trial as independent on the strength of this module alone.

## Coordinator trial with a shared budget

Use `prepare` in place of the low-level `issue` when testing admission.
The trusted coordinator supplies two callbacks. Do not take them from a helper.

- `ready()` checks current consent, task permissions, stop state and machine
  load. It must return exactly True both before and after reservation.
- `reserve(attempt)` binds the same attempt to the approved account and
  every applicable limit. For example, when the budget module is available,
  use `lambda key: budget.reserve(ledger, account, key, windows, approved=True)`
  only with prior approval. Only the exact string `reserved` passes.

Use the returned packet immediately and once. No return means no dispatch.
A ledger row alone never authorizes dispatch. Budget and task writes commit
separately. After a crash, inspect both ledgers and revoke stranded open
attempts before trying a new ID. A late stop can consume a step. Never refund
or repeat it. Mark the budget attempt finished only after confirming that
work has ended or never started. Clients must handle cancellation after
handoff themselves.

When the task ID is lost, take each attempt ID from `budget.pending` and
call `delegation.lookup(task_ledger, attempt)` on the corresponding private
task ledger. Keep attempt IDs unique across all accounts sharing that ledger.
The read-only result contains only the task ID and current state. An expired
grant does not prove that a worker stopped. A missing match (`None`) or
ledger error requires investigation. Never use it to clear a reservation.
Use the original task queue to check for grants created before a reservation
was recorded. Those attempts cannot appear in the budget list.
