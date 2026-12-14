# From paper slips to a supervised bakery pilot

**Proposed rollout**<br>
The existing counter workflow inspired this application. This plan uses fictional orders. No adoption or time savings are claimed.

## Where the data goes

```mermaid
flowchart LR
  A[Counter or mobile client] -->|One order| B[Node.js API]
  B --> C[(SQLite)]
  B --> D[Cakes ticket]
  B --> E[Tarts ticket]
  B --> F[Bread ticket]
  D --> G[Counter status]
  E --> G
  F --> G
  G --> H[Pickup]
```

The public browser demo runs the bundled server in a service worker with SQLite in WebAssembly. Each browser has its own data. For a shared pilot, connect staff devices to one test server. Separate demo browsers cannot exchange orders.

## Before training

- Walk a paper order through the shop. Record who owns changes, cancellations and final pickup.
- Confirm opening hours, cutoff times, section mapping and language preferences with a shift lead. Start with a fictional menu and dedicated test accounts.
- In a test checkout, run `npm test`, then `npm run demo`. Keep the demo isolated. Verify backup recovery into a disposable copy before considering a shared installation.
- If importing an existing menu, preserve the original export. Match item, size, price in cents and section. Compare row counts and check exceptions with the owner. Keep customer data out of the exercise.

## Practice at the counter

Enter a cake with a short inscription, a fruit tart and five baguettes. Read the pickup time back. Ask each station to locate its own line. Change the inscription and have the baker read back the revised text. Confirm that the counter sees the corrected order.

| Scenario | Acceptance criterion |
| --- | --- |
| Mixed order | One order number, three tickets, seven pieces |
| Last team still working | Order stays open until all teams finish |
| Repeated submission with the same token | No second order or extra tickets |
| Staff handoff | Each kitchen account opens its assigned queue |
| Language switch | Staff controls translate and the inscription stays unchanged |

## Decision and recovery

Run the same tasks using paper and the test app. Alternate which method goes first. Use anonymous participant codes on the [observation sheet](observations.csv). Record seconds to correct routing, missed items, duplicate orders and help requests. Report participant count, median times, failures and limitations separately.

Stop on a lost order, an unintended duplicate, incorrect routing or a recovery failure. Keep the agreed paper register authoritative during the trial. Reconcile every open order by pickup time and number with a shift lead before returning to normal operations. Proceed only after the team confirms the workflow and resolves critical failures.
