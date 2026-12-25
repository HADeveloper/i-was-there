# I Was There

You walk a candlelit library, take down a book, and the page takes you in. You stand inside a Bible story as someone
at its edge, and you walk, look, help and talk while it happens the way Scripture says it happened.

**[Play it in your browser](https://i-was-there-game.vercel.app)**. It is free and needs no account or install.

![Two shepherds and a flock at night, an angel standing among them, and the heavenly host filling the sky](art/keys/shepherd.jpg)

The Christmas book comes first. It has four chapters, and in each one you are somebody nearby:

| Chapter | Passage | You are |
|---|---|---|
| The Hill Country | Luke 1 | Dinah, a neighbour's daughter who helps in Elisabeth's house |
| No Room | Matthew 1, Luke 2 | Micah, Joseph's young cousin, on the road to Bethlehem |
| Keeping Watch by Night | Luke 2 | Asa, the youngest shepherd on the hill |
| The Star | Matthew 2 | Daro, who looks after the travellers' camels |

Nine more books, from Jericho to the empty tomb, are written in `content/stories/` and still being made.

| | |
|---|---|
| ![Two shepherds sitting by a fire at night, the lamps of Bethlehem behind them](art/keys/fire.jpg) | ![Three people talking by an open wooden gate in a stone courtyard](art/keys/hills.jpg) |
| ![A man in a turban and a woman in blue by stone houses at dusk](art/keys/road.jpg) | ![Travellers and camels in the desert at night under a bright star](art/keys/star.jpg) |

## How to play

| | Keyboard and mouse | Touch |
|---|---|---|
| Walk | W A S D or the arrow keys | drag on the left half |
| Look | move the mouse | drag on the right half |
| Do something, go on | E, Enter or click | tap |
| Jump | Space | the round button |
| Menu: volume, look speed, subtitles | Esc or P | the button at the top |

Sound matters here, so headphones help. You can't lose, and you can't change what happened. Your choices only change what
you notice and say.

## What is Scripture and what is imagined

- Words quoted from the Bible are from the **King James Version**. The game marks them with their verse, and
  `npm run check` compares every marked line with the text in `content/scripture/`.
- Jesus speaks only words recorded in the Gospels, and God only words recorded in Scripture.
- The person you play, some of the people around you, and the everyday talk are imagined. Every chapter ends with a page
  that lists what Scripture says, what we made up, and what to read.

`content/scripture-bsb/` holds the same chapters in the Berean Standard Bible, for reference. Both texts are in the public
domain in the United States.

## Run it

You need Node 22.12 or newer (or 20.19), and Python 3 with Pillow to put the stories together.

```bash
git clone https://github.com/HADeveloper/i-was-there.git
cd i-was-there
npm ci
python3 -m pip install pillow     # in a virtual environment if you prefer
python3 tools/pack.py             # makes public/stories/ from content/, art/ and the spoken lines
npm run dev                       # http://localhost:5199
```

| Command | What it does |
|---|---|
| `npx tsc --noEmit` | checks the types |
| `npm run check` | checks every story file and every quoted verse (it doesn't know the newest kinds of beat yet, so it reports some that are fine) |
| `npm run build` | builds the game into `dist/` |
| `node tools/ship.mjs` | builds it and keeps only what players need |

`pack.py` reports missing pictures, voices and positions. That is expected: most of the other nine books have no voices
yet, and the Christmas chapters use the 3D world in place of pictures.

### What you can't rebuild from a clone

The finished models, textures, music, sounds and spoken lines are all here, so the game runs and builds. Some of what
they were made from is not:

- **Working pictures and raw takes** (`art/raw`, `art/film`, uncut audio). They are large, and only needed to remake a
  person, a texture or a sound. The film clips for the trailer are among them.
- **The AI models.** The tools download some of them, and expect others in a folder called `i-was-there-tools` next to
  this one. `tools/world/mesh/README.md` shows how to set up the 3D one.
- Most of the art and sound tools need a Mac with Apple silicon. Running a model again can give a slightly different result.

## How it was made

There are no asset packs, sample libraries, recordings or actors. Everything was made for this game on one Mac, with
open AI models and our own code.

- **World.** three.js and TypeScript. The hills, Bethlehem, the rooms and the library are built by Python and Blender
  scripts in `tools/world/` and `tools/library/`. See [docs/WORLD.md](docs/WORLD.md).
- **People and pictures.** Reference pictures of imagined people come from FLUX.2 klein. Our own scripts turn them
  into heads, cloth and bodies that move, and Pixal3D made some of the first shapes. See [docs/ART.md](docs/ART.md).
- **Voices.** Each voice was designed from a written description with Qwen3-TTS, then used for every line that person
  speaks. The designed voices are in `art/voices/`. None is a copy of a real person's voice.
- **Music and sound.** Made with Stable Audio 3, our own synthesiser, or both. [docs/SOUND.md](docs/SOUND.md) lists every
  sound, how it was made, and the licence of each model used.
- **Type.** Gentium Book Plus and IM Fell Double Pica, both under the SIL Open Font License.

[docs/DESIGN.md](docs/DESIGN.md) has the promises the game is built on, and
[docs/STORY_FORMAT.md](docs/STORY_FORMAT.md) explains how a story file is written.
