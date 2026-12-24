# The Christmas book

One book, four chapters, each seen by someone nearby. Out first, because it is Christmas. Chapter files are normal
stories (`docs/STORY_FORMAT.md`) with `"book": "christmas", "part": n, "order": 7`, played one after another.

| Part | id, file | Title | Passage | You are |
|---|---|---|---|---|
| 1 | `hills`, `07a-hills.json` | The Hill Country | Luke 1:5-25 (heard about), 26-56 | Dinah, a neighbour's daughter who helps in Elizabeth's house (imagined; Luke 1:58 has neighbours) |
| 2 | `road`, `07b-road.json` | No Room | Matthew 1:18-25, Luke 2:1-7 | Micah, Joseph's young cousin, on the road from Nazareth to be counted (imagined) |
| 3 | `shepherd`, `07-shepherd.json` | Keeping Watch by Night | Luke 2:8-20 | Asa, the youngest shepherd (done; read it first) |
| 4 | `star`, `07c-star.json` | The Star | Matthew 2:1-15 | Daro, who looks after the travellers' camels (imagined) |

## Rules for these three new chapters, on top of STORY_FORMAT.md

- **Shorter than a full story:** 7 to 9 shots, 24 to 38 spoken lines, 4 to 6 acts/looks/walks, 2 choices, about 4 to 5 minutes. No more than about 90 words between things to do.
- **People who appear in more than one chapter:** copy `narr`, `mary` and `joseph` (voice and look) letter for letter from `07-shepherd.json`, so faces and voices match. Mary is always an adult. An angel has id `angel`, plain white linen, no wings, and speaks only quoted words.
- **Mary and Joseph speak mostly quoted words.** Joseph has no spoken words in the Bible: keep his lines small and practical and list them under `imagined`. What the angel told each of them is heard as it happened: cut to a picture of that moment and let `angel` say the quoted words.
- **No modesty problems, no labour scene:** the birth is a closed door, waiting, then a newborn's cry.
- **The traditional extras that Scripture doesn't say** (an innkeeper, a stable, three kings, a donkey ride) either stay out or go under `imagined`. The wise men came later, to a house, to a child. Their number isn't given.
- Herod's killing of the boys (Matthew 2:16) is not shown; one quoted or plain line at most, and Joseph taking the Child to Egypt by night is enough danger.
- The last shot of each chapter should lead into the next; each chapter still has its own `end`.
- `music` and `amb`/`sfx` ids: use ids that already exist in other stories or in docs/STORY_FORMAT.md's stories wherever one fits (grep them); at most three new ids per chapter.
- Prompts describe only what the camera sees: one clear moment, at most three or four main people, ancient setting, no readable writing, hands kept simple. First-person shots show only your own forearms.
