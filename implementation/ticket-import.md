# Three tickets, three rows, two wrong recipients

**Service desk onboarding exercise** · All records are fictional. No messages are sent.

A customer wants to move three open tickets into a new help desk. The export contains three rows. Before enabling notifications, can the team show that **each ticket will reach the intended recipient**?

## Reproduce the incident

1. Open the [interactive import](https://benwolf21.github.io/imports/). Ticket B has two contacts and C has none. Hold the import.
2. Change East to account `003`, leaving West on `002`. Every ticket now has exactly one match. Compare B and C against the customer’s confirmed directory. Both would go to the wrong place.
3. Set East to `002` and West to `003`. Leave North on `001`. Run a test import with notifications disabled and compare the destination records with the approved list.

## Check the evidence in SQLite

Run these commands from the repository root with Python 3. The [exercise](recipient_review.py) creates fresh in-memory tables for each case and switches SQLite to query-only mode before running the [diagnostic query](../sql/recipient-review.sql).

```sh
python3 implementation/recipient_review.py
python3 -B -m unittest discover -s implementation -p test_recipient_review.py
```

| Export | Rows for A, B, C | What to tell the implementation lead |
| --- | --- | --- |
| Duplicate | 1, 2, 0 | Hold. B has two matches and C disappears from an inner join. |
| Swap | 1, 1, 1 | Hold. The directory says East owns B and West owns C. The proposed assignments are reversed. |
| Corrected | 1, 1, 1 | Proceed to a test import. Confirm the destination and obtain approval before sending notifications. |

The query starts from the source tickets so that a missing match stays visible. It groups the directory and the proposed contacts separately before joining. Otherwise a repeated directory entry could inflate the apparent export count. The exercise also runs the export join independently and compares its row count with the report.

Use account IDs as text. `001` and `1` may refer to different customers. In this exercise North, East and West stand for stable contact IDs. A real review needs an independently confirmed directory. If both files contain the same mistake, this comparison cannot detect it.

## Why did two empty IDs match?

A tab in the account column can look empty in a spreadsheet. SQLite’s default `TRIM` removes ordinary spaces but leaves the tab. When the ticket, directory and proposed import all used that same tab, the old check returned one match and approved a test import.

The [regression test](test_recipient_review.py) now expects zero destinations and `missing_account`. It also covers a nonbreaking space copied into both contact fields. That case still produces one joined row, but `check_directory` blocks the batch. Ask the account owner for the original IDs before retrying. Removing characters from a nonempty ID could route a ticket to a different account.

## Customer update while the import is on hold

**English**

We paused the test import before any notifications went out. Two tickets have one recipient each, but those assignments differ from the directory you approved. Could you confirm the contact IDs for accounts 002 and 003 through the usual support channel? We’ll check the corrected test records with you before enabling notifications.

**Français** · [Essayer la simulation](https://benwolf21.github.io/imports/#fr)

Nous avons suspendu l’import de test avant l’envoi des notifications. Deux tickets ont chacun un destinataire, mais les affectations diffèrent du répertoire que vous avez validé. Pouvez-vous confirmer les identifiants des contacts associés aux comptes 002 et 003 par votre canal d’assistance habituel ? Nous vérifierons ensemble les données corrigées avant d’activer les notifications.
