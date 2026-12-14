# “I clicked Cancel. Why does the order say paid?”

**Reproduced in a training database** · [Web client fix](https://github.com/benwolf21/bakery-orders/pull/4) · [Dialog regression tests](https://github.com/benwolf21/bakery-orders/blob/1adaa98/test/dialogs.test.js) · [Read-only review query](../sql/cancel-review.sql)

## Reply to the counter

Please keep the receipt and the order number. A previous version of the web order card could record the outstanding balance when someone dismissed the payment picker with the Cancel button. The order screen alone cannot confirm that money changed hands.

Ask your shift lead to check the receipt against the payment history before recording anything else. If the two disagree, send support the internal order number, approximate time and interface language. Leave out customer details and card information.

## Réponse au comptoir

Gardez le reçu et le numéro de commande. Dans une ancienne version de l’application web, le bouton « Annuler » du menu de paiement pouvait enregistrer le solde comme réglé. La mention « Payé » à l’écran ne suffit donc pas à confirmer l’encaissement.

Avant toute nouvelle saisie, demandez au responsable de comparer le reçu à l’historique des paiements. En cas d’écart, indiquez à l’assistance le numéro interne de la commande, l’heure approximative et la langue de l’interface. N’envoyez ni coordonnées du client ni données de carte bancaire.

## Trace the defect

The action sheet used the option label whenever a value was null. The payment handler interpreted the resulting text as a method. In an isolated comparison, two baguettes left a balance of 600 cents. The test passed the captured client request to the order service in memory.

| Client revision | Selection | Writes | Remaining balance |
| --- | --- | ---: | ---: |
| [3792ae9](https://github.com/benwolf21/bakery-orders/tree/3792ae9) | Cancel | 1 | 0 cents |
| [76430a8](https://github.com/benwolf21/bakery-orders/tree/76430a8) | Cancel | 0 | 600 cents |
| 76430a8 | Cash | 1 | 0 cents |

The fix preserves explicit cancellation and accepts only listed payment methods in the order card. It leaves past entries intact. These checks used fictional data and never contacted a payment processor.

## Review earlier entries

The [exercise](../api/cancel-review.mjs) supplies the former request values directly to the order service. It checks whether a support analyst can find the corresponding entries even after a correction. It does not run an old browser build. From the support repository with the sibling Bakery Orders checkout, run

```sh
node api/cancel-review.mjs ../bakery-orders
```

The exercise creates a fresh in-memory database. Once the examples are ready it enables SQLite query-only mode. The two query parameters bound the search by payment ID, including both endpoints.

| Signal | Interpretation |
| --- | --- |
| Positive amount, exact counter note and a known cancel label | Candidate for receipt review. The query covers English, French, Spanish and Persian. |
| A later adjustment on the same order | The original entry stays visible. Check whether the discrepancy has already been resolved. |
| No matches | The exact signature was absent. Other versions, translations or entry paths could produce different values. |

The query returns internal IDs, amount and method only. A match cannot establish what the customer paid. Never total the flagged rows as losses or use them to trigger automatic reversals.
