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

## Five receipts, one missing request

[Open the shift report](example-handoff.csv). In this variation a second copy of 44 reaches North. The total is now five, exactly what the team expected. South still has no receipt for 43.

| Request | South | North | Next step |
| --- | --- | --- | --- |
| 43 | 0 | 0 | Check who owns the missing request. |
| 44 | 1 | 1 | Ask both leads to confirm who has it and prevent duplicate replies. |

**Shift note** · Hold the resend. South received 44 and North also has a copy. Confirm who is handling 44, investigate the extra delivery, then check 43 again before restoring anything. Receipts alone cannot show who opened a request.

**Note de relève** · Suspendez le renvoi. Les équipes Sud et Nord ont toutes deux reçu la demande nº 44. Confirmez qui la traite et vérifiez pourquoi les deux équipes l’ont reçue. Vérifiez ensuite la situation de la demande nº 43 avant tout nouvel envoi.

Run `python3 -B pagination/handoff.py` to print the CSV. The [query](receipts.sql) counts copies sent to the approved team separately from all other copies. Two copies to South alone are a duplicate. One to each team is also a routing error. An unknown ticket has no approved team. The [tests](test_handoff.py) compare every sequence of zero through four receipts across three teams. All examples use fictional data.

## What if a teammate is already taking request 43?

Ana selects request 43 just as the next shift tries to restore it. Her assignment is still being saved. If the recovery tool forgets that change, two people could start helping the same customer.

**Pause the retry.** Let Ana finish, then check the owner and receipts again. If Ana took the request, confirm the handoff with her. If she canceled and the request is still open, unassigned and missing, restore it once.

**En français** · Attendez la fin de l’enregistrement, puis vérifiez qui traite la demande nº 43 et si l’équipe l’a reçue. Si Ana s’en occupe, confirmez la prise en charge avec elle. Si elle a annulé, vérifiez que la demande est encore ouverte, sans responsable et toujours absente avant de la transmettre une seule fois.

Run `python3 -B pagination/recovery.py` to compare two outcomes for the same missing request. The first run ends with five receipts. In the second, Ana keeps the assignment and the count stays at four. The missing receipt still needs investigation.

<details>
<summary>Why the first retry used to erase the assignment</summary>

On a shared SQLite connection, recovery tried to start a second transaction. That failed, and leaving the connection context rolled back the assignment already in progress. A second attempt then saw an unassigned ticket. Recovery now returns `finish pending work` before entering that context. The original caller can still commit or cancel.

The [two-connection test](test_recovery.py) also holds a write lock on a temporary database. The other connection uses a zero timeout so it fails immediately while the lock is held. After release, the test calls recovery again and checks three possible outcomes. A saved assignment blocks delivery, a canceled assignment permits it, and a late receipt prevents a duplicate.

</details>

## Decision and recovery

1. **Support** records the export time, filters, page size and request IDs. Preserve the original export. Keep customer content out of the escalation.
2. **Implementation** compares against the source IDs at the start of the export. If that evidence is unavailable, the original scope is uncertain. Agree on a fresh cutoff with the customer before rebuilding the batch.
3. **QA** checks for missing, unexpected and repeated IDs. [The tests](test_replay.py) also insert a ticket ahead of the second page and reproduce a duplicate. One fixture passes a row count check despite four ID discrepancies.
4. **Handoff owner** confirms 43 still needs assignment and checks its current owner before restoring it. Verify the destination and confirm the receiving team has the ticket. A snapshot answers who was included at the cutoff. It cannot tell you who still needs a reply now.

### Customer update

> We found why ticket 43 was missing from your handoff. A ticket closed while the export was running, which shifted the next page. Please hold off on resending the file. We’ll verify the current assignment for 43 and confirm the final list with you before the next handoff.

### Engineering boundary

[The replay](replay.py) models one export with a fixed snapshot of IDs. It compares the exported IDs with the same frozen list. The regression tests independently require exactly 41 through 45 in order. A real integration would also need a defined snapshot lifetime, consistent field values if exporting details, and a way to obtain independent receipts from the receiving system. The recovery example keeps its fictional roster, ownership and receipts in one local database. It cannot undo a message sent to an external system. This exercise does not contact a customer system.
