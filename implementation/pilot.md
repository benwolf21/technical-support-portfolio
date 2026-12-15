# From paper slips to a supervised bakery pilot

**Proposed rollout**<br>
The existing counter workflow inspired this application. This plan uses fictional orders. No adoption or time savings are claimed.

[Guide en français pour le responsable de service](pilote-fr.md)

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

## Would you roll out a faster workflow if one inscription went missing?

**Fictional exercise.** Run the [sample sheet](example.csv) through the [scorecard](scorecard.py) from the repository root with Python 3. No packages or uploads are needed.

```sh
python3 -B implementation/scorecard.py implementation/example.csv
```

| Method | Correct without help | Median time on successful attempts | Missing items |
| --- | --- | --- | --- |
| App | 1 of 3 | 21.5 seconds across 2 passes | 1 |
| Paper | 3 of 3 | 38 seconds across 3 passes | 0 |

The final line shows how many distinct participants attempted both methods. Two groups can have the same size but different members. For example, if A and B try paper and B and C try the app, the summary shows “Both methods 1/3”. Only B tried both. The medians still include all successful attempts per method. The count flags gaps, without excluding attempts or identifying anyone.

**Pause the rollout.** The app’s median excludes the failed attempt, and one of the two successes needed help. The missing revision matters more than the time difference. Keep paper authoritative, compare the saved inscription with the kitchen ticket on the same test server, and repeat the handoff with a new message. Coach the queue navigation separately.

**Message au responsable**
Gardons le registre papier pour le prochain service. Lors de l’exercice, une modification du message n’est pas arrivée en cuisine. Je vais vérifier avec le pâtissier où la modification s’est perdue. Nous referons ensuite le test sans aide avant d’élargir l’essai.

### My spreadsheet uses decimal commas

If the export separates columns with semicolons and writes seconds as `24,5`, keep the original file. Run this [fictional example](decimal-example.csv) from the repository root.

```sh
python3 implementation/scorecard.py --decimal-comma implementation/decimal-example.csv
```

The app was faster by a median of 5.5 seconds among the two people who succeeded independently with both methods. The third person missed a revision. **Pause the rollout** and investigate the missing message.

The input flag applies to the whole file. Use UTF-8, the template headers and ungrouped numbers. Keep commas inside notes intact. Add `--fr` to change the report language independently of the input format.

### Recording rules

- Use one copy of the [blank sheet](observations.csv) per task and trial round. Record one row per attempt, including failures. Reuse an anonymous code for repeat attempts. Keep names and order details out of the sheet.
- Keep code capitalization, accents and leading zeros consistent. The scorecard treats a letter and its combining accent as equivalent to the same precomposed letter in codes and task names. Codes `É01`, `E01` and `é01` identify three different people.
- Enter `paper` or `app`, the task name and elapsed seconds. Leave the duration blank if routing never finished. Use whole counts of zero or more for missing items, duplicates and prompts.
- Mark `yes` only after a correct read-back with no missing or duplicate items. Use `no` for any failure. An assisted success counts toward the median but never toward independent completion.
- Participant counts are distinct within each method. Attempts are counted separately. The report omits codes and notes. Do not commit completed sheets.
- Compare like tasks and check that each participant tried both methods. The report cannot establish causation or confirm that every shift completed its reconciliation. A shift lead still owns the rollout decision.

### Can one failed handoff disappear in the percentage?

With 199 independent successes in 200 attempts, rounding to whole percentages used to give `100%`. The scorecard now shows `199/200 (>99%)`. Check the failure count before rolling out. One missing item still means the team should pause. Similarly, one success in 200 appears as `1/200 (<1%)`.

Enter seconds as plain digits with an optional fraction, such as `0.5`. Use `0,5` with the semicolon template and `--decimal-comma`. Leave out signs, thousands separators and exponents. The [regression cases](test_scorecard.py) check both formats. If one person saves 0.1 seconds and the other takes 0.1 seconds longer, the paired median is exactly zero.

## Did the app actually save time?

Run this [fictional repeat exercise](repeat-example.csv) from the repository root.

```sh
python3 implementation/scorecard.py implementation/repeat-example.csv
```

The app median is **6 seconds** and the paper median is **15 seconds**. The fastest person made three app attempts. Counting every attempt gives that person extra weight.

| Person | Paper | App attempts | Median app time minus paper time |
| --- | --- | --- | --- |
| A | 4 s | 5, 6, 5 s | +1 s |
| B | 15 s | 18 s | +3 s |
| C | 27 s | 30 s | +3 s |

Every person took longer with the app. The median difference is **+3 seconds**. Ask the team to demonstrate the lookup step before promising a time saving.

The paired line uses each person’s median successful time without help for each method. A positive difference means the app took longer. The denominator includes everyone who attempted the task. The report withholds the comparison below two eligible people to avoid presenting one person’s result as a group trend. Even with several pairs, treat the difference as descriptive. Failed and assisted attempts still affect the rollout advice.
