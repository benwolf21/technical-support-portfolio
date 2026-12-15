# More handoffs, fewer people using the workflow

**Customer success simulation** · Two teams, eight assigned seats, two full weeks of fictional activity.

The account completed 18 handoffs in week two, up from 12. A manager wants to expand access. **Check North before expanding.** One person completed all ten of its handoffs. That could reflect a planned rotation, a training gap or missing telemetry. The logs cannot tell us which.

| Team | Completed handoffs | Active seats | Returned from week 1 | Newly active | Lapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| North | 8 → 10 | 4/4 → 1/4 | 1/4 | 0 | 3 |
| South | 4 → 8 | 2/4 → 4/4 | 2/2 | 2 | 0 |

South has broader participation. Confirm that the receiving team accepts the handoffs before recommending its process to North. A completion event alone says nothing about accuracy or independence.

## Follow-up with the customer

> Thanks for trying the handoff workflow. We saw more completed handoffs last week, with one North teammate handling all ten. Was that the planned rotation? Could we walk through one ticket with the next person on duty and confirm that the receiving team can see it?

| When (UTC) | Owner | What to verify |
| --- | --- | --- |
| Nov 16 | Customer success lead | Ask the North manager about shift coverage and check that the assigned roster is current. If duties changed, agree on a new cohort before comparing weeks. |
| Nov 17 | Support and shift lead | Trace one handoff from each available returning teammate. If the recipient sees it but the report does not, escalate the missing event with its ID and time. If the sender is blocked, resolve access or practice the failed step. |
| Nov 23 | Account owner | For an unchanged roster, check whether at least three of four North seats completed a handoff during week three. Confirm a recipient read-back separately. Below target, review the remaining blocker before expansion. |

The three-seat target is a proposed checkpoint for this exercise. Meeting it would still leave one teammate to follow up with.

## Reproduce the review

Run from the repository root with Python 3.9 or later. All data stays in memory.

```sh
python3 -B adoption/review.py
python3 -B -m unittest discover -s adoption -v
```

- [Example events](review.py) include sign-ins, a draft, a retried completion and a completion exactly at the next reporting boundary. Identical redeliveries count once. Conflicting event IDs and unknown seats stop the report.
- [Weekly SQL](weekly.sql) starts with the assigned roster, including seats with no activity. The two seven-day windows start at midnight UTC on November 2 and 9, 2026. November 16 belongs to week three.
- [Team SQL](summary.sql) counts a seat as active after one completed handoff. Retention uses week-one active seats as its denominator. Newly active means active only in week two of this comparison, even if the person used the tool before November.
- [Tests](test_review.py) exercise all 256 two-week activity patterns for four seats, plus exact boundaries, missing users and conflicting events.
