# The tablet lost its connection. Did we send the order twice?

**Reply to the counter team**

Please pause before creating a replacement. Check the pickup day and order number with the kitchen. Three department tickets can all belong to one order. If two order numbers appear, ask a manager to reconcile them before canceling either one.

**Technical check**

1. Reproduce in the [local exercise](../api/replay.mjs). The first POST to `/api/orders` returns 201. Replay the same body and token. Expect 200, a duplicate flag and the original ID.
2. Bind that ID to the [read-only query](../sql/routing.sql). The left joins preserve an order even when no ticket exists. A missing section needs investigation. The balance is at order level and repeats on each row. Never add those rows together.
3. Check each department’s task list. A single bread line has five pieces. Each section gets one ticket. The order becomes ready only after the third team finishes.
4. Escalate two IDs for a single token, a missing section or an early ready state. Include times, app version and internal IDs. Omit names, session cookies, contact information and payment details.

## Did the corrected inscription reach the baker?

**Counter report** — “I changed the message and sent it again. The tablet said OK. Why does the baker still see the old version?”

A successful retry can return the original order. In this [two-tablet exercise](../api/replay.mjs), the second tablet sends a new inscription with the original creation token. The saved order and the Cakes ticket both still say *Happy Birthday*.

| Action | API response | Cakes ticket |
| --- | --- | --- |
| Create the order | 201, new ID | Happy Birthday |
| Repeat the creation request with the same token and a corrected message | 200, `duplicate: true`, unchanged revision | Happy Birthday |
| Edit the existing order with its current revision | 200, `changed: true`, revision increases by one | Bonne fête, Léa ! |
| Try to save a different message from the first tablet using the older revision | 409, edit rejected | Bonne fête, Léa ! |

The test reads the kitchen queue through the baker’s account and checks the underlying ticket links in SQLite after each attempted correction. It reloads the order after the conflict and verifies that one order, three tickets and one payment remain. These are observations from the local demo with fictional records.

**Reply to the counter**

Please hold the lettering and open the original order. If the wording is wrong, edit that order and ask the baker to read it back. If someone else saved a change, reload and compare both versions with the customer before editing again. Please don’t create another order.

**Réponse au comptoir**

Attendez avant d’écrire sur le gâteau. Ouvrez la commande d’origine et corrigez le message si nécessaire. Demandez ensuite au pâtissier de vous relire le texte. Si une autre personne a modifié la commande, rechargez-la et vérifiez les deux versions avec le client avant toute nouvelle modification. Ne créez pas de deuxième commande.

## The tablet never received a receipt

A connection error alone cannot tell the cashier whether the kitchen has the order. In the [replay](../api/replay.mjs), a [local relay](../api/lost-response.mjs) closes the connection at two different points. The simulated tablet gets no HTTP response either time.

| Where the connection closes | Records before retry | Same request and token sent again |
| --- | --- | --- |
| Before the relay forwards the request | No order | 201 creates the order |
| After the server returns 201 to the relay | One order with three tickets | 200 returns the same ID and flags the retry |

Run `node api/replay.mjs` with the [local setup](../README.md#run-the-retry-exercise). Both paths must finish with one new order, three correctly routed tickets and one full-amount payment entry. The exercise uses a fictional paid basket and never contacts a payment processor.

**At the counter** — Keep the original draft or waiting-list entry available. Check the order number and pickup time with the lead before starting another order. A fresh submission can get a new token and create a second order. If the order is still uncertain, hand off the time, the station and any internal order ID to support. Never ask the customer to pay again solely because the tablet lost its connection.

**What the test establishes** — The server handles an unchanged request retried with its original token in one running process. It does not test browser storage, an external charge, a changed basket, or a restart between attempts.

## When both tablets submit before either gets a response

| Two counter sessions submit the same basket | Expected HTTP responses | What to verify in SQL |
| --- | --- | --- |
| Shared request token | One 201 and one 200, same order ID | One new order and three tickets |
| Separate request tokens | Two 201s with different IDs | Two new orders and three tickets per order |

The exercise sends both requests without waiting for the first response. It checks the counts and contents of the tickets regardless of which request arrives first. This covers one server process using one in-memory SQLite database. The two-session test keeps both connections open and uses one server process.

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

## One cake on two orders

A shift lead reports an extra cake on order B. The cake on order A looks correct. Can both reports be true?

The [replay](../api/replay.mjs) deliberately links a line from A to a second ticket on B. It uses synthetic orders in memory. This tests the diagnostic query and does not establish that the app creates such links.

| Order checked | Finding | Related order | Meaning |
| --- | --- | --- | --- |
| A | `on_other_order` | B | A line owned by A appears on B’s ticket. |
| B | `unexpected` | A | The extra line belongs to A. |

Match **the same item ID** across both results. Two orders for the same product can be legitimate. If A also shows `missing` for that line, its expected assignment is absent. A missing assignment calls for a different response than an extra copy.

Ask the lead to pause the disputed item and compare both original receipts with the kitchen tickets. Record the two internal order IDs, item ID and station. Avoid canceling either order or changing payment records based on this query alone.

The reverse lookup covers non-canceled tickets on other **open** orders only. If B is ready, collected or canceled, check its history separately. The exercise rolls back each scenario and verifies that both open orders return to their original assignments.
