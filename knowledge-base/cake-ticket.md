# Bakery Orders | Where is the birthday cake ticket?

**Demo support case · English and French · December 14, 2026**

This example uses fictional orders from the [public browser demo](https://benwolf21.github.io/bakery-orders/). The navigation issue was reproduced during an AI-assisted portfolio review. The staff question and replies below are illustrative.

> I chose Cakes and landed on a menu. The counter says we have a birthday cake due at 10. Where do I find the message?

## Reply to the baker

Tap **My station** at the bottom of the screen. Select **Cakes** if another section is showing. Under **Messages and notes**, match the pickup date, time and order number. In the sample order, the 10 AM Royal Chocolate cake says “Happy Birthday Noa.”

You can leave **New order** without entering the order again. If the message is missing, please send the pickup date, time and order number so I can check the ticket with the counter. Please leave out the customer's name and phone number.

## Réponse à l’équipe de pâtisserie

Touchez **Mon poste** en bas de l’écran. Si une autre section s’affiche, choisissez **Gâteaux**. Dans **Messages et notes**, vérifiez la date et l’heure de retrait ainsi que le numéro de commande. Dans la démo, le message à inscrire sur le Royal Chocolate de 10 h est « Happy Birthday Noa ».

Vous pouvez quitter l’écran **Nouvelle commande** sans ressaisir la commande. Si le message manque, envoyez-moi la date et l’heure de retrait ainsi que le numéro de commande. Je vérifierai le ticket avec l’équipe du comptoir. Merci de ne pas inclure le nom ni le numéro de téléphone du client.

## How the defect was resolved

**Impact**<br>
A baker can mistake the product catalog for an empty queue and enter a duplicate order. The sample ticket was present. The review found no evidence of data loss.

**Before the fix in the English web demo**

1. From the signed-out role picker, choose **Cakes section**.
2. The app opens **New order** at `#/new`. This happened twice when switching roles through the sign-in screen.
3. Choose **My station**. The Cakes queue loads. In the sample data, the 10 AM Royal Chocolate ticket includes the birthday message.
4. Compare this with the front counter view. Under **Front**, select the relevant pickup day and open the same order. In the observed example the counter showed a cake, a tart and four croissants, with $50 paid against $116 and $66 remaining.

**Cause**<br>
The [demo role buttons](https://github.com/benwolf21/bakery-orders/blob/5ecd57e/public/app/ui.js#L242-L258) share one sign-in callback. [The callback opens the new-order screen](https://github.com/benwolf21/bakery-orders/blob/5ecd57e/public/app/main.js#L18-L30) for every successful sign-in. The [person-change handler](https://github.com/benwolf21/bakery-orders/blob/5ecd57e/public/app/main.js#L47-L50) already distinguishes staff assigned to a station.

**Deployed fix**<br>
The [merged change](https://github.com/benwolf21/bakery-orders/pull/2) clears the previous staff selection on sign-in. Section workers go to **My station** and the counter opens **New order**.

| Regression check | Expected result |
| --- | --- |
| Sign in as Cakes, Tarts, Bread and Kitchen in turn | Each role opens its own queue |
| Sign out of Cakes and choose Front counter staff | The product catalog opens for a new order |
| Compare the same mixed order at the counter and in Cakes | The counter shows the full order. Cakes shows the cake and exact inscription |
| Repeat in French | Staff can find **Mon poste**, **Gâteaux** and **Messages et notes** |

**Status**<br>
[Issue #1](https://github.com/benwolf21/bakery-orders/issues/1) closed. All five new [routing checks](https://github.com/benwolf21/bakery-orders/blob/main/test/navigation.test.js) failed on the previous version and passed after the change. Chrome checks on the rebuilt demo covered four kitchen roles, returning to the counter and opening the French cake queue with the inscription intact. The customer replies above are examples.
