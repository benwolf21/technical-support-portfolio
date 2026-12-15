# Which customer needs a reply first?

At the 10:00 UTC handoff, the queue shows activity on T-41 just five minutes ago. The customer is asking whether to restart a delayed report export. A teammate added an internal note and the help desk sent an automatic receipt. Has anyone actually replied?

**Take T-41 first.** The customer has been waiting 80 minutes. Assign a second agent to T-42, which is due now. If you’re alone, flag both tickets to the shift lead and send the two updates before investigating the export.

This fictional team aims to send a public human reply within 60 elapsed minutes, with a warning 15 minutes before the deadline. A follow-up does not restart the clock. A new customer message after a public reply starts a new wait. This exercise measures reply timing only. It assumes complete event history and does not model business hours, priority or resolution.

## Read the handoff

| Ticket | Activity visible at 10:00 UTC | Next action |
| --- | --- | --- |
| T-41 | Customer at 08:40, automatic receipt at 08:41, internal note at 09:51, customer again at 09:55 | 20 minutes overdue. Acknowledge the delay and check the export history. |
| T-42 | Agent replied at 09:00. The customer responded in that same second, with a later event ID. | Due now. Read the follow-up and respond. |
| T-43 | Customer at 09:15. A reply recorded at 10:01 falls outside the snapshot. | Due in 15 minutes. Check for a newer reply before sending one. |
| T-45 | Customer at 09:42 | Due in 42 minutes. Assign an owner. |

T-44 is absent by design. Its customer message and agent reply arrived in the same second, in the opposite order from T-42. Sorting on time alone cannot distinguish them.

## Reply to T-41

**English**

I’m sorry you’ve been waiting. Please hold off on starting another export while I check the first one. Could you send the export ID from the activity page? You can leave out the report itself. I’ll update you by 10:15 UTC, even if the export is still running.

**Français**

Désolé pour cette attente. Pouvez-vous patienter avant de relancer l’export ? Je vais vérifier où en est la première demande. Il me suffit de l’identifiant de l’export dans l’historique des activités. Vous pouvez garder le rapport de votre côté. Je vous donnerai des nouvelles d’ici 10 h 15 UTC, même si l’export est toujours en cours.

## Reproduce the decision

From the repository root, run the [fixture](../implementation/queue_review.py) and [regression tests](../implementation/test_queue_review.py) with Python 3 and SQLite window function support.

```sh
python3 -B implementation/queue_review.py
python3 -B -m unittest discover -s implementation -p test_queue_review.py
```

The [SQL query](../sql/unanswered.sql) filters out future events before it orders each ticket’s history. It finds the last public reply and counts customer messages after it. The earliest unanswered message sets the deadline. The fixture uses integer UTC seconds and an event ID that orders ties within a ticket. For a different system, confirm the source provides that ordering before relying on it.

The test replays all 256 possible four-event sequences in Python and compares them against SQL with the input rows reversed. Separate cases check the exact deadline, the warning boundary, duplicate event IDs and unknown event types. The database runs in memory and uses no customer message content.

## Did we keep our promise?

[Try the queue](https://benwolf21.github.io/queue/) · [Essayer en français](https://benwolf21.github.io/queue/#fr)

Choose T-41 and simulate a reply. The waiting count drops from four to three, but support still owes this customer an update by 10:15 UTC. Download the shift notes and look for T-41 under follow-up.

The [separate training replay](../implementation/promises.py) continues the story beyond the browser exercise. An internal note at 10:08 helps the team. The customer still needs a public update.

| Time in UTC | What the next agent knows |
| --- | --- |
| 10:00 | The first reply promises an update by 10:15. |
| 10:15 | The update is due now. |
| 10:16 | The update is overdue. Check the latest conversation before replying. |
| 10:17 | The customer receives the update two minutes late. Keep the delay in the review and avoid a duplicate reply. |

**Shift note at 10:16** — T-41 is waiting for news about an export. Check the export history and send an update now, even if the report is still running. Do not start a second export.

**Note de relève à 10 h 16** — Le client du ticket T-41 attend des nouvelles de son export. Vérifiez l’historique et répondez maintenant, même si le rapport est encore en cours de préparation. Ne relancez pas l’export.

### Check the timeline

From the repository root, run these commands with Python 3 and SQLite.

```sh
python3 -B implementation/promises.py
python3 -B -m unittest discover -s implementation -p test_promises.py
```

The [read-only query](../sql/promises.sql) uses one deadline per originating public reply. Each update must be explicitly linked to that promise on the same ticket. The first qualifying update determines whether it was on time. A later conversation on another topic cannot close a promise just because it shares a ticket number.

This exercise assumes complete event history and links recorded when the update is sent. It does not infer promises from message text or prove the export finished. The [tests](../implementation/test_promises.py) compare 512 combinations of event types and links with a separate Python calculation and check ties, repeated updates, missing links and future events.
