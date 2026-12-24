# I Was There

You walk a candlelit library, take down a book, and the page takes you in. You stand
inside a Bible story as someone at its edge: the servant, the sailor, the boy with the
lunch. You talk, carry, dig, pour and pull. The story happens the way Scripture says it
happened, and you were there.

The feeling comes from the radio dramas the player grew up with: voices, footsteps,
weather, a held breath. The name, characters and every asset are our own.

## Promises

1. **The Bible's words stay the Bible's words.** Anything spoken by a person in the text
   and marked with a verse is quoted from the Berean Standard Bible (public domain).
   `tools/check_stories.mjs` compares every marked line with `content/scripture/`.
2. **Invented lines are marked as ours.** Every story ends with a page that lists what
   Scripture says and what we imagined, with the chapter to read.
3. **You can't change what happened.** Choices change what you notice, say and feel, never
   the event. No fail screens: a missed action gets another try.
4. **Jesus speaks only words recorded in the Gospels**, and God only words recorded in
   Scripture. No exceptions.
5. **For the whole family.** Honest about fear and death, never gory.

## The ten stories

| # | Book | You are | In the text? | Passage | What your hands do |
|---|---|---|---|---|---|
| 1 | The House on the Wall | Rahab's younger sister | "her brothers and all who belonged to her", Joshua 6:23 | Joshua 2, 6 | hide the spies under flax, let down the rope, tie the scarlet cord, count the marches |
| 2 | Torches in the Dark | Purah, Gideon's servant | Judges 7:10-11 | Judges 7 | drink, creep past the outposts, hold still, break the jar, blow the horn |
| 3 | The Keeper of the Supplies | the quartermaster David left his things with | 1 Samuel 17:22 | 1 Samuel 17 | take the bread and cheese, buckle and unbuckle Saul's armor, watch five stones chosen |
| 4 | Seven Times | Elijah's servant | 1 Kings 18:43 | 1 Kings 18 | carry stones, pour twelve jars, climb and look seven times |
| 5 | The Hold of the Ship | a sailor on the ship to Tarshish | Jonah 1:5 | Jonah 1 | haul rope, throw cargo, cast lots, row for land |
| 6 | The Messenger | Hathach, the queen's attendant | Esther 4:5 | Esther 4-7 | carry words between Mordecai and Esther, pour the wine |
| 7 | Keeping Watch by Night | a shepherd | Luke 2:8 | Luke 2 | count sheep, warm a lamb, run to Bethlehem, find the manger |
| 8 | Through the Roof | one of the four who carried him | Mark 2:3 | Mark 2 | carry the mat, dig through the roof, pay out the rope |
| 9 | Five Loaves | the boy with the lunch | John 6:9 | John 6 | give up the lunch, hand out bread, gather twelve baskets |
| 10 | The First Day of the Week | Joanna | Luke 8:3, 24:10 | Luke 23-24 | grind spices, walk in the dark, look into the tomb, run and tell |

## How it plays

- **The library** is a real 3D room you walk through (keys and mouse, or touch). Ten books
  wait on lecterns in alcoves. Walk up, the book opens, its picture moves; step inside.
- **A story** is a chain of photographs with depth. You look around, walk by choosing
  where to go, lean, and act with your hands. People speak aloud, with subtitles.
- **Actions** are gestures: hold, pull, scrub, strike, keep steady, find, give, row. Each
  works with mouse, touch and keyboard. The gesture drives the picture: scrubbing the roof
  really opens it.
- 8 to 12 minutes a story.

## Look

Photographic, naturalistic, first person. See `docs/ART.md`.

## Pipeline

Everything is made on this Mac: pictures and character edits with an open image model,
depth from a depth model, voices from a designed-voice model, music and sound from our own
synth (grown from an earlier game's music engine). `tools/gpu.sh` lets one heavy job run
at a time.

## Lifecycle

concept → one finished story and the library (slice) → review → tools hardened → the other
nine → art review passes → play every story start to finish → fix → release build.
