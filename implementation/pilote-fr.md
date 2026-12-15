# Le comptoir et la cuisine sont-ils prêts à passer au numérique ?

[English version](pilot.md) · [Exemple fictif](example.csv) · [Feuille vierge](observations.csv)

**Exercice de formation.** Ces observations sont fictives. Le but est de vérifier qu’une correction demandée au comptoir arrive en cuisine avant le retrait.

## Préparer la séance

Gardez le registre papier comme référence. Utilisez une commande fictive et deux comptes de test reliés au même serveur. Si vous ouvrez la démo publique sur deux appareils, chacun dispose de sa propre base de données. Pour une démonstration individuelle, utilisez un seul navigateur.

1. Demandez à la personne au comptoir de saisir une commande comprenant un gâteau, une tarte et cinq baguettes. Faites inscrire « Bon anniversaire Léa » sur le gâteau.
2. Demandez une modification précise, par exemple « Joyeux anniversaire Léa ! ». La personne en cuisine doit relire le nouveau texte, le numéro de commande et l’heure de retrait.
3. Refaites l’exercice avec un autre message, sans donner d’indice. Chaque personne essaie les deux méthodes. Alternez la méthode utilisée en premier.
4. Si un article manque ou si un doublon apparaît, suspendez l’essai. Vérifiez les bons avec le responsable avant de ressaisir une commande. [Exercice sur les doublons](https://benwolf21.github.io/counter/#fr)

## Saisir les observations

Utilisez une feuille par tâche et par série d’essais. Enregistrez une ligne par tentative, même en cas d’échec. Conservez les en-têtes du modèle et exportez un CSV en UTF-8. Par défaut, les colonnes sont séparées par des virgules.

Conservez les majuscules, les accents et les zéros initiaux des codes. Dans les codes et les libellés de tâche, un accent encodé séparément de sa lettre donne le même résultat qu’une lettre préaccentuée. Les codes `É01`, `E01` et `é01` désignent trois personnes différentes.

| Colonne | Consigne |
| --- | --- |
| `participant_code` | Réutilisez le même code anonyme pour les deux méthodes. |
| `method` | Saisissez `app` pour l’application ou `paper` pour le papier. |
| `task` | Gardez un seul libellé par feuille, par exemple `inscription`. |
| `seconds_to_correct_routing` | Durée en secondes avec un point décimal par défaut. Laissez la case vide si la transmission n’a jamais abouti. |
| `missing_items`, `duplicates`, `help_requests` | Nombre d’articles manquants, de doublons et de demandes d’aide. Inscrivez zéro s’il n’y en a pas. |
| `pass` | Saisissez `yes` si la relecture est correcte et la commande complète, sans doublon. Sinon, saisissez `no`. |
| `anonymous_notes` | Commentaire facultatif. Ne saisissez aucun nom ni détail de commande réelle. |

## Mon tableur affiche 24,5 secondes

Si les colonnes sont séparées par des points-virgules et les décimales par des virgules, gardez le fichier tel quel. Évitez le remplacement global des virgules, qui modifierait aussi les commentaires. Depuis la racine du dépôt, essayez cet [exemple fictif](decimal-example.csv).

```sh
python3 implementation/scorecard.py --decimal-comma --fr implementation/decimal-example.csv
```

L’option `--decimal-comma` précise le format du fichier. Saisissez les nombres sans séparateur de milliers. L’option `--fr` choisit la langue du bilan.

Deux personnes ont réussi sans aide avec les deux méthodes. Pour ces deux personnes, le gain médian est de 5,5 secondes. La troisième a manqué une correction. **Suspendez le déploiement** et vérifiez où le message s’est perdu.

## Lire le bilan

Depuis la racine du dépôt, avec Python 3, lancez le calcul sur les données fictives.

```sh
python3 -B implementation/scorecard.py --fr implementation/example.csv
```

Le calcul se fait localement. Le bilan omet les codes et les commentaires. Gardez les feuilles remplies hors du dépôt public.

Dans cet exemple, les trois personnes ont essayé les deux méthodes. Sur papier, les trois tentatives ont réussi sans aide. Dans l’application, une seule a réussi sans aide. Une autre a nécessité un indice et la troisième a échoué.

**Décision proposée — maintenir le papier.** La médiane de 21,5 secondes pour l’application ne porte que sur deux réussites, dont une assistée. La médiane sur papier est de 38 secondes pour trois réussites. Le gain de temps apparent ne suffit pas à justifier un changement de méthode. Vérifiez la transmission de la correction, reprenez la recherche du bon avec l’équipe, puis refaites l’essai.

Si le bilan affiche « Deux méthodes 1/3 », une seule personne sur trois a essayé les deux méthodes. Complétez les essais avant de comparer les groupes. Les médianes comprennent toujours toutes les tentatives réussies de chaque méthode. Le responsable doit encore vérifier chaque commande avant d’autoriser une extension de l’essai.

### Pourquoi le bilan indique-t-il plus de 99 % ?

Avec 199 réussites sans aide sur 200 essais, l’arrondi donnait auparavant 100 %. Le bilan affiche maintenant `199/200 (>99%)`. Vérifiez le nombre d’échecs avant de poursuivre. Un seul article manquant suffit pour suspendre le déploiement. À l’inverse, une réussite sur 200 donne `1/200 (<1%)`.

Saisissez les secondes en chiffres, par exemple `0,5` avec le fichier à points-virgules et `--decimal-comma`, ou `0.5` avec le fichier à virgules. Évitez les signes, les séparateurs de milliers et les exposants. Si une personne gagne 0,1 seconde et qu’une autre perd 0,1 seconde, l’écart médian est exactement nul.

## Les essais répétés peuvent fausser la comparaison

Lancez `python3 implementation/scorecard.py --fr implementation/repeat-example.csv` à la racine du dépôt. Dans cet [exemple fictif](repeat-example.csv), la personne la plus rapide a fait trois essais avec l’application. La médiane des essais est de 6 secondes avec l’application et de 15 secondes sur papier. Pourtant, chaque personne a mis plus de temps avec l’application.

Pour chaque personne ayant réussi sans aide avec les deux méthodes, le bilan calcule la différence entre les deux durées médianes. Les écarts sont de +1, +3 et +3 secondes. La médiane de **+3 secondes** indique que la tâche prend plus de temps avec l’application. Le dénominateur inclut toutes les personnes ayant participé. En dessous de deux personnes admissibles, le bilan masque l’écart. Les échecs et les demandes d’aide restent pris en compte dans la recommandation.
