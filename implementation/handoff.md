# Can a shift lead run the next order without help?

**Customer onboarding simulation** · Bakery Orders · Fictional data

The shift lead wants to know whether an updated cake inscription reaches the baker before pickup. The first success is a correct read-back by the baker after a counter edit. A sign-in or a completed training call tells us less.

## First session

| When | Owner | Action and evidence |
|---|---|---|
| Before the call | Implementation lead | Confirm who can change an order, who checks the wording and which language each station uses. Prepare one shared test server and fictional accounts. |
| First five minutes | Shift lead | Show how a change is handled on paper. Identify the last point where the team can catch an error. |
| Guided practice | Counter and baker | Enter a mixed order. Revise “Happy Birthday Noa” to “Happy Birthday Noa!” and have the baker read the new text back with the order number and pickup time. |
| Independent practice | Shift lead | Repeat with a new message and no prompting. Log assistance, routing, accuracy and elapsed time in the [observation sheet](observations.csv). |
| Next shift | Support owner | Check failed steps with the shift lead. Resolve blockers and repeat the failed task before expanding access. |

**Common setup trap** — Two people opening the public demo on different devices get separate databases. If both can sign in but only one sees the order, confirm the environment and order number before asking anyone to enter it again. Use one browser for a walkthrough or a shared test server for a team exercise.

## Decision rules

Track independent completion as correct, unassisted read-backs divided by all attempted handoffs. Record the counts alongside the percentage. Track missed changes, duplicate orders and time to first correct handoff separately. No real trials have been reported here. [Work through a fictional go/no-go decision](pilot.md#would-you-roll-out-a-faster-workflow-if-one-inscription-went-missing).

- **Proceed to a larger supervised trial** after each participating shift has demonstrated an independent handoff and the lead has reconciled every order.
- **Coach and repeat** if the data is correct but the team needs a prompt to locate it. Send the [bilingual station guide](../knowledge-base/cake-ticket.md).
- **Pause** if a message is lost, a ticket is duplicated or a station sees the wrong work. Keep paper authoritative, capture anonymous order references and [check the retry path](../troubleshooting/retries.md).

## Example follow-up after a blocked exercise

**English**

Hi Camille, the two tablets were using separate copies of the demo. Please keep today’s orders on paper. I’ll connect both test accounts to the same practice system before our next call. Could you bring one fictional order with a last-minute change? We’ll confirm the baker sees the corrected message before we try a full shift.

**Français**

Bonjour Camille, chaque tablette utilisait sa propre copie de la démo. Pour aujourd’hui, gardez les commandes sur papier. Avant notre prochain appel, je connecterai les deux comptes au même environnement de test. Pourriez-vous préparer une commande fictive avec une modification de dernière minute ? Nous vérifierons ensemble que le pâtissier voit bien le nouveau message avant de tester le logiciel pendant tout un service.

[Full pilot and recovery plan](pilot.md) · [Regression evidence](../qa.md)

