Every sound in the game was made on this Mac: generated from words, synthesised by our own code, or both layered
together. No recordings or sample libraries were used. Nobody could listen while making them, so takes were chosen by
measurement: loudness, attack, loop seams, spectrograms, and two listening models that say what a clip sounds like.
**They still need a human ear.**

## How it is made

| Step | File in `tools/audio/` |
|---|---|
| Which ids the stories and the game use, and when they play | `ids.py` |
| The words each sound is generated from | `spec.py` |
| Job list, then generation (many takes in one process, resumable) | `jobs.py`, `sa3_batch.py` |
| Our own choir, horn, heartbeat, room tone, low strings, reverb | `synth.py` |
| What each take sounds like to CLAP and an AudioSet tagger | `score.py` |
| Pick, cut, layer, level, encode | `master.py`, picks made by eye in `overrides.json` |
| Measure the finished mp3s, including the loop seam | `check.py` |
| Spectrogram sheets | `look.py` |
| This page | `doc.py` with `SOUND.head.md` |

To redo one sound: change its words in `spec.py`, delete its takes, run `jobs.py <id> > jobs.json`,
`tools/gpu.sh … sa3_batch.py jobs.json`, then `score.py`, `master.py <id>` and `check.py`. Raw takes live outside the
repo in `../i-was-there-tools/audio-raw`.

## Levels

Music is about -20 LUFS. Places are about -28 LUFS; quiet rooms and still water are set lower on purpose, down to -34.
Effects peak at about -3 dBFS, and soft ones (a hand in ash, a lamb held close) at -5 to -8. Effects are mono at 96 kbps,
places stereo at 96, music stereo at 128. The engine crosses the last 3 s of a loop into its start, so the files are
not faded at the end. `hold` and `pour` play their sound again every 2.6 s; `heartbeat` is cut to fit that.

## Models and licences

| Used for | Model | Licence |
|---|---|---|
| Making sound | Stable Audio 3 Medium and Small SFX, MLX port (`stabilityai/stable-audio-3-optimized`) | Code MIT. Weights: Stability AI Community License. Free for commercial use while yearly revenue is under US$1M, **but commercial use must be registered** at stability.ai/community-license. The licence says you own the outputs. |
| Its text encoder | T5Gemma, inside the same download | Gemma Terms of Use |
| Checking only, nothing of it is in the game | `laion/larger_clap_general` | Apache 2.0 |
| Checking only, nothing of it is in the game | `MIT/ast-finetuned-audioset-10-10-0.4593` | BSD 3-Clause |

The weights themselves are not shipped with the game.
