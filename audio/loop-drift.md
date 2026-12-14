# “My exported loop falls behind the click.”

**Illustrative support ticket** · [Try the timing lab](https://benwolf21.github.io/halo/#lab) · [Ouvrir la démo en français](https://benwolf21.github.io/halo/#fr)

A producer says their four-bar loop starts on the beat but finishes late. The change appeared after a new export. They cannot share the session.

## First reply

Does the first kick land late, or does the gap get bigger with each beat? Please keep the original project and make a fresh copy of the export. Import that copy into an empty session at the same tempo with automatic stretching off. Align the first kick, then check the last one.

If the gap grows, please send the session tempo, sample rate and length of the export in seconds. The figures alone are enough for this step. You can keep the track private.

## Première réponse

Le premier coup de grosse caisse est-il déjà en retard ou le décalage augmente-t-il à chaque temps ? Gardez le projet d’origine et faites une copie de l’export. Importez cette copie dans une session vide au même tempo, sans étirement automatique. Alignez le premier coup de grosse caisse, puis vérifiez le dernier.

Si le décalage augmente, pouvez-vous me préciser le tempo, la fréquence d’échantillonnage de la session et la durée du fichier exporté en secondes ? Ces chiffres suffisent pour commencer. Vous pouvez garder le morceau confidentiel.

## Reproduce the difference

1. In the [lab](https://benwolf21.github.io/halo/#lab), inspect the files. Both are 384,000 frames at 48,000 Hz, exactly eight seconds.
2. Select the 44.1 kHz simulation. Divide the same frame count by 44,100 and B lasts about 8.7075 seconds. That predicts a 707.5 ms gap at the end. The player still uses the original files.
3. Clear the simulation and confirm zero timing difference. For a real export, repeat the import and check both ends by ear and against the grid.

## Check a real pair locally

With Python 3.9 or later, run the [read-only comparison](timing.py) from the root of this repository. Use uncompressed integer PCM WAV files. The script reads both locally, omits filenames from the report and writes no audio.

```sh
python3 audio/timing.py "reference.wav" "export.wav"
```

| Observation | Next check |
| --- | --- |
| Same frame count, different rate | Confirm the recording rate with the original session. Re-export from the source with the correct rate. Changing a header alone can change speed and pitch. |
| Same rate, different frame counts | Compare the exact selection, leading silence and effect tails. |
| Both differ | Check the duration first. Correct sample-rate conversion changes the number of frames while preserving duration. |
| Equal durations but a constant offset | Compare the first transient. Check track offsets and plug-in delay compensation on a copy of the session. |

**Escalation boundary** — Equal file lengths cannot establish sample alignment. If the mismatch persists in a clean session, send engineering the host and plug-in versions, tempo, stretch settings, exact export range, first and last offsets, and the numeric report. Reproduce with a generated click before requesting any original material.

## Read the result

A positive `B_minus_A_ms` means B lasts longer. A negative value means B ends sooner when both start together. The report normally rounds to three decimal places, keeping extra digits when rounding would hide a difference.

For example, compare 48,037 frames at 48 kHz with 44,134 frames at 44.1 kHz. B lasts about 0.000142 ms longer, less than a single sample period at either rate. That tiny difference cannot explain a 707 ms gap in one playthrough. Check the stretch settings and the actual export range before suggesting another conversion.

If the tool rejects A or B, keep the original. A partial frame or conflicting header fields can make the reported length unreliable. Export a new integer PCM WAV from the session and run the comparison again. [See the test cases](test_timing.py).

## Vérifier les deux fichiers sur son ordinateur

Avec Python 3.9 ou une version ultérieure, lancez la commande ci-dessus depuis la racine du dépôt. Placez le fichier de référence en premier (A) et l’export en second (B). Utilisez deux fichiers WAV en PCM entier non compressé. L’outil lit les fichiers sur place, sans les modifier. Le rapport ne contient pas leurs noms.

- Si `B_minus_A_ms` est positif, B dure plus longtemps. Si le résultat est négatif, B est plus court.
- Avec 48 037 trames à 48 kHz pour A et 44 134 trames à 44,1 kHz pour B, l’écart est d’environ 0,000142 ms. C’est moins d’une période d’échantillonnage. Cet écart ne peut pas expliquer un retard de 707 ms sur une seule lecture.
- Si les durées sont identiques, comparez le premier et le dernier coup de grosse caisse. Si le décalage reste constant, vérifiez le décalage de piste et la compensation de latence des effets.
- Si l’outil refuse un fichier, conservez l’original. Une trame incomplète ou des données contradictoires dans l’en-tête peuvent fausser la durée. Refaites l’export en WAV PCM entier à partir du projet, puis relancez la comparaison.

Si le problème persiste dans une session vide, transmettez les versions du logiciel et des effets, le tempo, les réglages d’étirement, les limites de l’export, les décalages mesurés au début et à la fin et le rapport chiffré. Pour reproduire le problème sans partager le morceau, exportez une piste de métronome.
