# Story format

One file per story: `content/stories/<nn>-<id>.json`. `npm run check` validates it.

```jsonc
{
  "id": "shepherd", "order": 7,
  "title": "Keeping Watch by Night",
  "ref": "Luke 2", "read": "Luke 2:1-20",
  "place": "Hills near Bethlehem", "era": "about 5 BC",
  "role": { "name": "Asa", "line": "You are the youngest shepherd on the hill.", "src": "Luke 2:8" },
  "blurb": "one sentence on the library page",
  "music": "night",                       // starting music, see docs/SOUND.md
  "cast": {
    "you":  { "name": "Asa", "voice": "voice design text", "look": "" },
    "boaz": { "name": "Old Boaz", "voice": "…", "look": "face, age, hair, clothes; used in every picture of them", "imagined": true }
  },
  "shots": {
    "hill": { "prompt": "what the camera sees (the house style is added for you)", "cast": ["boaz"],
              "fx": ["fire", "dust"], "amb": ["night", "fire_small"], "from": null, "edit": null }
  },
  "beats": [ … ],
  "end": { "scripture": ["…"], "imagined": ["…"], "ask": "one question to talk about together" }
}
```

A shot made with `"from": "<shot>"` and `"edit": "instruction"` is an edit of that earlier picture, so the
camera, people and light stay the same. Use it for before/after pairs (an act) and for changes
of light. `"cast"` shots pass each person's portrait to the image model so faces stay the same.

## Beats

| Beat | Fields | What happens |
|---|---|---|
| `shot` | `to`, `how`: `cut` `fade` `walk` `turn` | change picture; `walk` dollies in with footsteps |
| `say` | `who`, `text`, `src?`, `shot?` | a voice speaks; `src` ("Luke 2:10") means it is quoted from the KJV and is checked; `shot` cuts to that picture for the line |
| `narr` | `text`, `src?` | the narrator |
| `think` | `text` | your own thoughts, in your voice |
| `choice` | `ask?`, `options: [{text, beats}]` | you speak or decide; all branches rejoin |
| `look` | `ask`, `need`, `spots: [{id, at, text?, beats}]` | find things in the picture. `at` describes the thing ("the lantern on the wall"); the pipeline turns it into x, y |
| `walk` | `ask`, `at`, `to` | the player clicks the place to walk there |
| `act` | `kind`, `ask`, `to?`, `at?`, `n?`, `sfx?` | your hands (below); `to` is the picture it turns into |
| `music` | `id` | change music (`none` for silence) |
| `sfx` | `id` | a sound |
| `fx` | `set: […]` | change effects |
| `wait` | `s` | a held breath |

Acts: `hold` (press and hold), `pull` (drag down, n times), `rub` (scrub to reveal `to`), `strike`
(one sharp press), `steady` (keep the light inside the ring), `pour` (hold and tilt), `row` (press in
rhythm, n times), `give` (drag to each person, n times), `blow` (hold to sound the horn).

## Rules for writers

- Quote speech in the text from `content/scripture/*.txt` exactly, with `src`. You may quote part of a verse,
  but don't change or join words. Leave out "he said".
- Jesus and God (and angels) speak only quoted words. Never invent a line for them.
- For named biblical people, prefer quoted words. An invented line for one is allowed only for small practical
  talk that the text implies, never teaching or prophecy, and must be listed under `end.imagined`.
- The player's character is a witness. Nothing they do changes the event.
- Write for the ear: short, concrete, spoken. Give people wants, humour and fear. No preaching; the story does it.
- 8 to 12 minutes: 8 to 12 shots, 45 to 70 spoken lines, 5 to 8 acts/looks/walks, 2 to 4 choices. Never more
  than about 40 seconds without the player doing something.
- Period detail must be right. Violence happens off-frame or in silence. No gore.
