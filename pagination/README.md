# Three successful requests, one missing ticket

**Fictional migration incident · Technical support and QA**

A support team exported five open tickets for a handoff. The receiving team saw four. Should they resend the entire batch?

**Hold the retry.** Compare the IDs first. Ticket 43 is missing from this export. Sending the whole batch again could give four people duplicate assignments. The source ticket still exists.

## Reproduce in under a minute

From the repository root, run with Python 3.9 or later. No packages, accounts or credentials are required. The server binds to loopback on a temporary port, uses an in-memory SQLite database and shuts down after each run.

```sh
python3 -B pagination/replay.py
python3 -B -m unittest discover -s pagination -v
```

| Request | Live list | Snapshot at export start |
| --- | --- | --- |
| First two | 200 · 41, 42 | 200 · 41, 42 |
| Agent closes 41 | 42, 43, 44, 45 remain open | Original five IDs retained |
| Skip two, take two | 200 · 44, 45 | 200 · 43, 44 |
| Skip four, take two | 200 · empty | 200 · 45 |
| [SQL comparison](reconcile.sql) | **43 missing** | Each ID exactly once |

Closing 41 moved 43 into the second position. The next request skipped two positions, including 43. Both runs sort by ID. Stable sorting alone cannot keep a changing list in place.

## Can the next shift recover just the missing request?

Run `python3 -B pagination/recovery.py` from the repository root. The script replays the local HTTP incident, then gives a simulated receiving desk the four exported IDs. Each receipt means the South team received a request. A receipt says nothing about whether someone has answered it.

| What the receiving desk sees | What happens next |
| --- | --- |
| Only 43 is missing and it is still open and unassigned | Restore 43 and check all five receipts. |
| A teammate already restored 43 | Leave the five receipts alone. |
| Another team received 43 | Hold for review, even with five receipts. |
| The request has closed or someone owns it | Check with the current team before acting. |
| A test deliberately sends the repair to the wrong team | Undo the attempted repair and keep the four original receipts. |

The [receipt query](receipts.sql) checks IDs, teams and copy counts. The [recovery tests](test_recovery.py) also cover a late receipt, a changed roster and unrelated errors. The original export stays available for comparison. Run the test command above to exercise these paths.

## Decision and recovery

1. **Support** records the export time, filters, page size and request IDs. Preserve the original export. Keep customer content out of the escalation.
2. **Implementation** compares against the source IDs at the start of the export. If that evidence is unavailable, the original scope is uncertain. Agree on a fresh cutoff with the customer before rebuilding the batch.
3. **QA** checks for missing, unexpected and repeated IDs. [The tests](test_replay.py) also insert a ticket ahead of the second page and reproduce a duplicate. One fixture passes a row count check despite four ID discrepancies.
4. **Handoff owner** confirms 43 still needs assignment and checks its current owner before restoring it. Verify the destination and confirm the receiving team has the ticket. A snapshot answers who was included at the cutoff. It cannot tell you who still needs a reply now.

### Customer update

> We found why ticket 43 was missing from your handoff. A ticket closed while the export was running, which shifted the next page. Please hold off on resending the file. We’ll verify the current assignment for 43 and confirm the final list with you before the next handoff.

### Engineering boundary

[The replay](replay.py) models one export with a fixed snapshot of IDs. It compares the exported IDs with the same frozen list. The regression tests independently require exactly 41 through 45 in order. A real integration would also need a defined snapshot lifetime, consistent field values if exporting details, and a way to obtain independent receipts from the receiving system. The recovery example keeps its fictional roster, ownership and receipts in one local database. It cannot undo a message sent to an external system. This exercise does not contact a customer system.
