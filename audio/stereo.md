# Both meters move. Is the bass back?

[Try the stereo case](https://benwolf21.github.io/halo/channel/) · [Essayer en français](https://benwolf21.github.io/halo/channel/#fr) · [Guide en français](#le-retour-des-deux-vumètres-suffit-il)

Copying the right channel to the left makes both meters move. It also puts the same melody in both ears. The left bass part is still missing.

## Check the repair independently

1. Download A and B from the case before trying a repair. The demo generates a three-second synthetic example. No customer recordings are needed.
2. Try copying the right channel, raising the level and restoring the stereo routing in turn. Download B after each change.
3. Put the five WAV files in the same folder as [stereo.py](stereo.py) and [timing.py](timing.py). Open a terminal in that folder. Python 3 uses only its standard library here.

```sh
python3 stereo.py stereo-source.wav stereo-missing.wav
python3 stereo.py stereo-source.wav stereo-duplicate.wav
python3 stereo.py stereo-source.wav stereo-boost.wav
python3 stereo.py stereo-source.wav stereo-reroute.wav
```

Each comparison covers 144,000 stereo frames at 48 kHz, 24 bits. Counts below are samples that differ from A on each side.

| B | Left / Gauche | Right / Droite | Observation |
| --- | ---: | ---: | --- |
| missing | 143992 | 0 | Silent left / Gauche muette |
| duplicate | 143992 | 0 | Left copies right / Droite copiée à gauche |
| boost | 143992 | 143992 | Left still silent / Gauche toujours muette |
| reroute | 0 | 0 | Both match / Deux canaux identiques à la source |

**Why the first two counts tie** — The missing and copied channels both differ from the bass at the same positions. Check `left.silent` and `left.matches_opposite_source` to tell them apart. The first changed frame is 2, counting from 1. A null value means no difference on that side.

Exit 0 means identical samples, 1 means a difference and 2 means the comparison could not run. Use aligned stereo PCM16 or PCM24 WAVs of equal length, sample rate and bit depth. Metadata may differ. Gain, dither or effects can change valid samples. An opposite-channel match is ambiguous when the source channels already match.

**Reply to the musician** — I found silence on the left in the exported file. Please check that both sides of the stereo bus feed the export and render the same section to a new file. If the bass is still missing, send the channel results and export settings with personal details removed. Keep the recording local. If the samples match but playback still sounds wrong, try the file in a second player and check the output mapping.

## Le retour des deux vumètres suffit-il?

La mélodie peut sortir des deux côtés alors que la basse manque toujours. Pour le vérifier, téléchargez A et B avant toute modification. Essayez ensuite chaque correction et téléchargez B à chaque fois. Les sons sont synthétiques.

Placez les cinq fichiers WAV avec les deux scripts Python indiqués plus haut. Dans ce dossier, lancez les quatre commandes du guide. Comparez les résultats au tableau. Chaque colonne indique le nombre d’échantillons différents par rapport à A.

Les deux premiers essais donnent le même nombre d’écarts à gauche. Si `left.silent` vaut `true`, tous les échantillons de gauche sont nuls. Si `left.matches_opposite_source` vaut `true`, la gauche reproduit exactement la droite de la source. Cet indice seul ne permet pas de conclure si les deux canaux d’origine sont identiques. La première trame porte le numéro 1. La valeur `null` indique qu’aucun écart n’a été détecté sur ce canal.

Le code de sortie 0 indique que les échantillons sont identiques, 1 signale un écart et 2 indique que la comparaison est impossible. Utilisez deux fichiers WAV stéréo PCM de 16 ou 24 bits, alignés, de même durée, de même fréquence d’échantillonnage et de même résolution. Le test ignore les différences de métadonnées. Un effet, un changement de gain ou l’ajout de bruit de quantification volontaire peut modifier les échantillons.

**Réponse au musicien** — Le canal gauche du fichier exporté est muet. Vérifiez que les deux canaux du bus stéréo alimentent bien l’export, puis exportez le même passage dans un nouveau fichier. Si la basse manque toujours, envoyez les résultats par canal et les réglages d’export après avoir retiré vos données personnelles. Gardez l’enregistrement sur votre ordinateur. Si les échantillons correspondent mais que le problème persiste à l’écoute, essayez un autre lecteur et vérifiez l’affectation des sorties.
