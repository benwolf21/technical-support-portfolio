# The tablet lost its connection. Did we send the order twice?

**Reply to the counter team**

Please pause before creating a replacement. Check the pickup day and order number with the kitchen. Three department tickets can all belong to one order. If two order numbers appear, ask a manager to reconcile them before canceling either one.

**Technical check**

1. Reproduce in the [local exercise](../api/replay.mjs). The first POST to `/api/orders` returns 201. Replay the same body and token. Expect 200, a duplicate flag and the original ID.
2. Bind that ID to the [read-only query](../sql/routing.sql). The left joins preserve an order even when no ticket exists. A missing section needs investigation. The balance is at order level and repeats on each row. Never add those rows together.
3. Check each department’s task list. A single bread line has five pieces. Each section gets one ticket. The order becomes ready only after the third team finishes.
4. Escalate two IDs for a single token, a missing section or an early ready state. Include times, app version and internal IDs. Omit names, session cookies, contact information and payment details.

## When both tablets submit before either gets a response

| Two counter sessions submit the same basket | Expected HTTP responses | What to verify in SQL |
| --- | --- | --- |
| Shared request token | One 201 and one 200, same order ID | One new order and three tickets |
| Separate request tokens | Two 201s with different IDs | Two new orders and three tickets per order |

The exercise sends both requests without waiting for the first response. It checks the counts and contents of the tickets regardless of which request arrives first. This covers one server process using one in-memory SQLite database. It does not simulate network loss or multiple server processes.

**Réponse au comptoir**

Avant de ressaisir la commande, vérifiez avec la cuisine la date de retrait et le numéro de commande. Une seule commande peut générer trois bons de préparation. Si vous voyez deux numéros distincts, demandez au responsable de vérifier les deux commandes avant d’en annuler une. Deux commandes peuvent avoir le même montant.

## When the totals match

A cake and a tart can trade places without changing the total for either station. Ask the shift lead to confirm the **items** on both tickets before anyone re-enters the order.

1. Use [the summary](../sql/routing.sql) to confirm the internal order ID and open status. A missing or closed order also returns zero rows in the next check.
2. Bind that same ID to [the routing comparison](../sql/routing-diff.sql). It compares each order line’s active catalog destinations with its assignments on non-canceled tickets for this order.
3. Read findings together. The exercise deliberately swaps two assignments in an in-memory database. Here are the four resulting findings with item IDs replaced by product names.

| Line | Missing from | Unexpectedly on |
| --- | --- | --- |
| Cake | Cakes | Tarts |
| Tart | Tarts | Cakes |

A product can legitimately go to several stations. An `unmapped` line has no active destination in the current catalog. An unexpected item may even belong to another order. Escalate with the internal order ID, line IDs and affected stations. Leave customer details out of the report.

**Limit of the check** — The catalog may have changed since submission. Confirm the original routing rules with the lead before calling a difference a defect. A clean comparison only establishes that the assignments match today’s configuration. It cannot prove that a printer delivered a ticket or that staff saw it.
