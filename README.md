# Bilingual support, onboarding and software QA

**Ben Abrahami**　/　[LinkedIn](https://www.linkedin.com/in/benjamin-abrahami/)　/　[GitHub](https://github.com/benwolf21)

[![Order replay](https://github.com/benwolf21/technical-support-portfolio/actions/workflows/replay.yml/badge.svg)](https://github.com/benwolf21/technical-support-portfolio/actions/workflows/replay.yml)

[QA report](qa.md) · [Onboarding and handoff](implementation/handoff.md) · [SQL routing check](sql/routing-diff.sql) · [Support desk](https://benwolf21.github.io/counter/)

A baker opens the Cakes screen and sees the product catalog. Has the order disappeared? A counter employee retries an order after losing the connection. Should the kitchen make two cakes?

These examples show how to answer both questions with a user walkthrough, a reproducible test and a database check. The cases use fictional data. The routing defect came from an actual review of the public demo. The training scenarios and replies are illustrative. Codex assisted with investigation, code, testing and writing.

| Start with a question | Follow the evidence |
| --- | --- |
| How did three successful API requests lose a ticket? | [Replay a changing queue](pagination/) · [Compare the export with SQL](pagination/reconcile.sql) |
| Which customer is overdue even though the ticket was updated five minutes ago? | [Reconstruct a support queue from event history](troubleshooting/unanswered.md) · [Review the SQL](sql/unanswered.sql) |
| The tablet said OK. Why does the baker still see the old message? | [Compare a retry, a saved edit and a conflicting edit](troubleshooting/retries.md#did-the-corrected-inscription-reach-the-baker) |
| Can a ticket go to the wrong recipient even when the export count matches? | [Try the import](https://benwolf21.github.io/imports/) · [Investigate a swap and update the customer](implementation/ticket-import.md) · [Review the SQL](sql/recipient-review.sql) |
| Where is the birthday message? | [English and French reply, cause and verification](knowledge-base/cake-ticket.md) · [Issue](https://github.com/benwolf21/bakery-orders/issues/1) · [Fix](https://github.com/benwolf21/bakery-orders/pull/2) |
| Why did Cancel mark an order paid? | [Bilingual reply and reproduction](troubleshooting/cancel-payment.md) · [Check the ledger with SQL](sql/cancel-review.sql) |
| Did a retry create duplicate work? | [Triage four cases](https://benwolf21.github.io/counter/) · [Run the HTTP exercise](api/replay.mjs) · [Inspect routing in SQL](sql/routing.sql) · [Interpret the result](troubleshooting/retries.md) |
| Can the right number of tickets hide a routing error? | [Reproduce a swap](troubleshooting/retries.md#when-the-totals-match) · [Compare individual items](sql/routing-diff.sql) |
| Can a cake appear on a second order while the original ticket looks right? | [Trace the same line from both orders](troubleshooting/retries.md#one-cake-on-two-orders) |
| Why won't a PDF open? | [Diagnose a misleading extension](troubleshooting/file-type.md) |
| Did the app save time if everyone was slower? | [Inspect the repeated attempts and compare each person’s times](implementation/pilot.md#did-the-app-actually-save-time) |
| Can activity grow while fewer people use the product? | [Review two weeks of adoption and plan a customer follow-up](adoption/) · [Check the cohort SQL](adoption/summary.sql) |
| How would a shop pilot the app? | [Make a rollout decision](https://benwolf21.github.io/pilot/) · [Architecture, rollout, training and acceptance](implementation/pilot.md) · [Run a fictional pilot and assess the results](implementation/pilot.md#would-you-roll-out-a-faster-workflow-if-one-inscription-went-missing) · [Guide en français](implementation/pilote-fr.md) |

## What if the tablet never gets a receipt?

[Compare two interrupted requests](troubleshooting/retries.md#the-tablet-never-received-a-receipt). One never reached the bakery. The other already created three kitchen tickets. The retry exercise disconnects a local client in both situations and checks the final order, ticket and payment records.

## Can the totals be right when the tickets are wrong?

Yes. Swap a cake and a tart between stations and each still sees one piece. The retry exercise reproduces this with a deliberate swap in memory. The original count check passes. The [line-by-line SQL comparison](sql/routing-diff.sql) catches both missing assignments and both unexpected ones.

[Read the investigation steps](troubleshooting/retries.md#when-the-totals-match) or run the exercise below.

## Run the retry exercise

Use Node.js 22.13 or newer. The script starts a temporary server on loopback, uses SQLite in memory and closes both on exit. It needs no real accounts, orders, payment details or third-party packages.

```sh
git clone https://github.com/benwolf21/technical-support-portfolio.git
git clone https://github.com/benwolf21/bakery-orders.git
cd technical-support-portfolio
node api/replay.mjs
```

The script submits one cake, one tart and five baguettes twice with the same request token. Expect one order, three tickets and seven pieces. It checks that the order stays open while any ticket is unfinished, then records pickup. It also sends overlapping requests from two counter sessions. A shared token should produce one order, while distinct tokens should preserve both orders even with identical baskets. The [workflow](.github/workflows/replay.yml) pins the tested server version.

[Try the browser demo](https://benwolf21.github.io/bakery-orders/) · [Explore the bakery source](https://github.com/benwolf21/bakery-orders)
