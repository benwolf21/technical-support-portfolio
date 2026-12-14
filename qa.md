# QA report | Shared tablet sign-in and order retries

**Tested December 14, 2026** · [Bakery Orders 839451c](https://github.com/benwolf21/bakery-orders/tree/839451c) · Node.js 24.18.0 on macOS 26.7 · Fictional orders

**Recommendation** — Keep the corrected routing in the demo. All 110 automated tests passed locally with no skips. A separate HTTP replay produced one order, three tickets and seven pieces. A shared-store trial still requires [staff acceptance](implementation/handoff.md).

## Defect and evidence

[Issue 1](https://github.com/benwolf21/bakery-orders/issues/1) · [Merged fix](https://github.com/benwolf21/bakery-orders/pull/2) · [Support reply and reproduction](knowledge-base/cake-ticket.md)

On a shared tablet, choosing Cakes could land a baker on New order. This risked a duplicate entry or a missed inscription. The original ticket remained available in My station. The fix clears the previous staff selection and uses the new role to choose the opening screen.

| Check | Expected | Observed |
|---|---|---|
| Sign in with a previous staff selection as Cakes, Tarts, Bread or Kitchen | Assigned station and no stale selection | Four routing assertions passed |
| Return to counter staff | New order with no inherited station | Counter assertion passed |
| Submit the same mixed order twice with one token | One order with separate bread, cake and tart tickets | SQLite showed one ID and quantities 5, 1 and 1 |
| Complete the tickets separately | No premature pickup | Replay passed through ready and pickup |

The five [routing checks](https://github.com/benwolf21/bakery-orders/blob/839451c/test/navigation.test.js) exercise the sign-in callback with simulated UI dependencies. The [HTTP replay](api/replay.mjs) runs real routes against an in-memory database. Neither simulates two devices losing connectivity at the same instant.

## Repeat locally

From the root of this repository, with a fresh sibling checkout, run

```sh
git clone https://github.com/benwolf21/bakery-orders.git ../bakery-orders
git -C ../bakery-orders checkout 839451c
(cd ../bakery-orders && npm test)
node api/replay.mjs ../bakery-orders
```

The CI exercise pins its own server revision. The results above refer specifically to the local run. Codex assisted with the investigation, automated run and report.

