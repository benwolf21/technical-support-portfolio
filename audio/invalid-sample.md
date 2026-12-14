# Why did my render stop at frame 513?

**Illustrative support case** based on the [Wolf Halo renderer fix](https://github.com/benwolf21/wolf-halo-rust/pull/3). The reproduction uses synthetic audio.

```text
halo-render: non-finite input at frame 513, channel 2
```

## Reply to the producer

The renderer found an invalid number in the right channel of the stereo file. It stopped before writing a new recording. Your source file is unchanged.

Please keep the original. In a copy of the session, check the first 11 milliseconds of the export at 48 kHz. Export that section to a new floating-point WAV with the master effects bypassed. If the new file renders, enable one effect at a time and repeat. If it still fails, check the source tracks individually. Send the exact error and sample rate first. You can keep the song private.

## Réponse au producteur

Le logiciel a détecté une valeur numérique invalide dans le canal droit du fichier stéréo. Il s’est arrêté avant de créer un nouveau fichier. L’original est intact.

Conservez l’original. Dans une copie de la session à 48 kHz, vérifiez les 11 premières millisecondes de l’export. Désactivez les effets de la piste principale et exportez ce passage dans un nouveau fichier WAV à virgule flottante. Si le rendu réussit, réactivez les effets un par un et refaites le test. Si le problème persiste, vérifiez chaque piste séparément. Pour commencer, envoyez uniquement le message d’erreur exact et la fréquence d’échantillonnage. Vous pouvez garder le morceau confidentiel.

## Engineering handoff

Frame and channel numbers start at one. The timestamp is (513 − 1) / 48,000 seconds, about 10.67 ms from the start of this export. Frame 513 is the first frame of the second processing block. The channel index does not double the time.

The original renderer returned success for a NaN sample and for an empty recording. The [CLI regression tests](https://github.com/benwolf21/wolf-halo-rust/blob/666fd99ea4f82f88b97f76f53dda4a14a97a4296/halo-render/tests/recordings.rs) now check rejection, location, source preservation and absence of a destination file. Silence and finite peaks above 0 dBFS remain valid. An error mentioning non-finite **output** requires a separate investigation of the processing settings and renderer.
