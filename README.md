# Bilingual support, onboarding and software QA

**Ben Abrahami**　/　[LinkedIn](https://www.linkedin.com/in/benjamin-abrahami/)　/　[GitHub](https://github.com/benwolf21)

[![Order replay](https://github.com/benwolf21/technical-support-portfolio/actions/workflows/replay.yml/badge.svg)](https://github.com/benwolf21/technical-support-portfolio/actions/workflows/replay.yml)

[Audio QA report](audio/) · [Interactive limiter demo](https://benwolf21.github.io/halo/) · [Bakery QA report](qa.md) · [Onboarding and handoff](implementation/handoff.md)

A baker opens the Cakes screen and sees the product catalog. Has the order disappeared? A counter employee retries an order after losing the connection. Should the kitchen make two cakes?

These examples show how to answer both questions with a user walkthrough, a reproducible test and a database check. The cases use fictional data. The routing defect came from an actual review of the public demo. The training scenarios and replies are illustrative. Codex assisted with investigation, code, testing and writing.

| Start with a question | Follow the evidence |
| --- | --- |
| Where is the birthday message? | [English and French reply, cause and verification](knowledge-base/cake-ticket.md) · [Issue](https://github.com/benwolf21/bakery-orders/issues/1) · [Fix](https://github.com/benwolf21/bakery-orders/pull/2) |
| Why did Cancel mark an order paid? | [Bilingual reply and reproduction](troubleshooting/cancel-payment.md) · [Check the ledger with SQL](sql/cancel-review.sql) |
| Did a retry create duplicate work? | [Triage three orders](https://benwolf21.github.io/counter/) · [Run the HTTP exercise](api/replay.mjs) · [Inspect routing in SQL](sql/routing.sql) · [Interpret the result](troubleshooting/retries.md) |
| Both meters move. Is the bass back? | [Try three repairs](https://benwolf21.github.io/halo/channel/) · [Test en français](https://benwolf21.github.io/halo/channel/#fr) · [Verify the exported WAVs independently](audio/stereo.md) |
| Can a short export lose its last note? | [54 timing checks](https://github.com/benwolf21/technical-support-portfolio/tree/main/audio#can-a-short-export-lose-its-last-note) · [Troubleshoot an invalid sample in English and French](audio/invalid-sample.md) |
| Why does a loop fall behind the click? | [English and French replies](audio/loop-drift.md) · [Simulate a clock mismatch](https://benwolf21.github.io/halo/#lab) · [Compare two WAV files locally](audio/timing.py) |
| Why won't a PDF open? | [Diagnose a misleading extension](troubleshooting/file-type.md) |
| How would a shop pilot the app? | [Make a rollout decision](https://benwolf21.github.io/pilot/) · [Architecture, rollout, training and acceptance](implementation/pilot.md) · [Run a fictional pilot and assess the results](implementation/pilot.md#would-you-roll-out-a-faster-workflow-if-one-inscription-went-missing) · [Guide en français](implementation/pilote-fr.md) |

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
