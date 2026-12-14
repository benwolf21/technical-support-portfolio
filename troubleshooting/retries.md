# The tablet lost its connection. Did we send the order twice?

**Reply to the counter team**

Please pause before creating a replacement. Check the pickup day and order number with the kitchen. Three department tickets can all belong to one order. If two order numbers appear, ask a manager to reconcile them before canceling either one.

**Technical check**

1. Reproduce in the [local exercise](../api/replay.mjs). The first POST to `/api/orders` returns 201. Replay the same body and token. Expect 200, a duplicate flag and the original ID.
2. Bind that ID to the [read-only query](../sql/routing.sql). The left joins preserve an order even when no ticket exists. A missing section needs investigation. The balance is at order level and repeats on each row. Never add those rows together.
3. Check each department’s task list. A single bread line has five pieces. Each section gets one ticket. The order becomes ready only after the third team finishes.
4. Escalate two IDs for a single token, a missing section or an early ready state. Include times, app version and internal IDs. Omit names, session cookies, contact information and payment details.

**Limit**<br>
The exercise replays an identical request. Two independently entered orders may have different tokens. A matching total alone cannot establish a duplicate.
