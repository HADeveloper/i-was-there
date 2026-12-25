# Sound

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

## Music (35)

| id | what was asked for | made with | s | stories |
|---|---|---|---|---|
| `ashes` | Kamancheh, low strings: An old man in sackcloth weeping at a palace gate | SA3 medium | 54 | esther |
| `awe` | Duduk, Lyre, low strings, soft choir: Standing small in front of something huge | SA3 medium | 68 | hills, jericho, gideon |
| `baal_drums` | Frame drum, Darbuka, Tambourine, big goatskin drums: Frenzied pagan ritual drumming at noon, many hand drums pounding and accelerating, wild and circling, harsh reed drone, no melody | SA3 medium | 47 | carmel |
| `banquet` | Santur, Oud, Ney flute, Riq: Elegant dinner music in a rich Persian room, soft santur and oud, light riq, smiling on top with an uneasy low note underneath | SA3 medium | 59 | esther |
| `court` | Santur, Harp, Oud, Frame drum: An ancient Persian palace in the morning | SA3 medium | 62.5 | star, esther |
| `dread` | low strings, Frame drum, bowed bass: An army waiting before a fight it cannot win | SA3 medium | 58.5 | star, gideon, elah |
| `drought` | Ney flute, Rebab, low strings: Three years without rain | SA3 medium | 52 | carmel |
| `esther` | Lyre, solo cello, Ney flute: A young queen decides to risk her life | SA3 medium | 68 | esther |
| `fire_glory` | low strings, wordless choir, deep drums: After fire has fallen from heaven | SA3 medium | 52 | carmel |
| `galilee` | Oud, Reed flute, Lyre, Frame drum: A bright morning in a lakeside village | SA3 medium | 65 | hills, roof, loaves |
| `glory` | wordless choir, strings, organ: An immense warm bright bloom of light | SA3 medium | 63 | shepherd, joanna |
| `harbour` | Oud, Frame drum, reed flute: A small harbour at dawn | SA3 medium | 66.5 | jonah |
| `host` | vast wordless choir, strings, harp: A sky full of voices | SA3 medium | 75.5 | shepherd |
| `hush` | Duduk, low strings: A held breath after danger | SA3 medium | 62 | hills, jericho, gideon, elah |
| `joy` | Oud, Ney flute, Riq tambourine, Frame drum, Lyre: Gladness at sunrise | SA3 medium | 66 | shepherd, gideon, elah, esther, roof, joanna |
| `library` | Lyre, soft Oud: Alone in an old library at night, curious about what is inside the books | SA3 medium | 66 | shepherd |
| `lots` | Frame drum, low strings, Oud: Casting lots among frightened sailors | SA3 medium | 67 | jonah |
| `manger` | Lyre harp, solo cello, breath: The smallest tenderest lullaby | SA3 medium | 52 | shepherd, hills, road, star, loaves, joanna |
| `march` | Frame drum, low drums, low strings: Marching in silence around a city wall | SA3 medium | 62.5 | jericho |
| `night` | Ney flute, Oud, low strings: An ancient Judean hillside at night | SA3 medium | 54.5 | shepherd, road, star, jericho, joanna |
| `parade` | Zurna reed, Davul drum, Frame drum, Tambourine: A royal parade through a Persian city street, comic and pompous | SA3 medium | 56 | esther |
| `rain_joy` | Oud, Riq, Frame drum, Ney flute, Strings: The rain has come at last | SA3 medium | 49.5 | carmel |
| `road` | Oud, Lyre, Frame drum: A shepherd boy walking a dusty road in the morning | SA3 medium | 58.5 | hills, road, elah |
| `run` | Frame drum, Oud, Daf, low strings: Running in the dark with breathless hope | SA3 medium | 46.5 | shepherd, gideon, carmel, joanna |
| `sceptre` | high strings, Lyre, low strings: Mercy | SA3 medium | 54 | esther |
| `sea_road` | Lyre, Strings, Oud, Frame drum: A trading ship sets out over open sea | SA3 medium | 56 | jonah |
| `small_cloud` | Lyre, Ney flute, high strings: A cloud as small as a hand far out over the sea | SA3 medium | 68 | carmel |
| `sorrow` | Duduk, solo cello, low strings: The evening after a burial | SA3 medium | 68 | joanna |
| `stones` | Oud, solo cello, Frame drum: Rebuilding an old altar, stone by stone | SA3 medium | 53 | carmel |
| `storm` | low strings, big frame drums, bowed bass: A violent storm at sea | SA3 medium | 58 | jonah |
| `tension` | low strings, Frame drum, Oud: Hiding in the dark holding your breath | SA3 medium | 66.5 | jericho, gideon |
| `unmasked` | low strings, bowed bass, Frame drum: A villain is named at the table | SA3 medium | 63.5 | esther |
| `vow` | Duduk, solo cello, Lyre: A sailor gives thanks after the sea goes quiet | SA3 medium | 68 | jonah |
| `waiting` | Oud, Ney flute: Climbing and looking at an empty sky again and again | SA3 medium + our synth low strings | 52 | road, carmel |
| `wonder` | Lyre, Ney flute, soft strings: Something impossible has just happened quietly in front of you | SA3 medium | 64 | hills, road, star, roof, loaves, joanna |

## Places (57)

| id | what was asked for | made with | s | stories |
|---|---|---|---|---|
| `after_fall` | after a collapse, dust settling, small stones and grit trickling, light wind, distant faint smoke crackle, empty and still | our synth: room tone + after_fall | 26 | jericho |
| `army_near` | a large army standing waiting on a ridge, restless men murmuring, leather and metal gear shifting and clinking softly, wind | SA3 medium | 26 | elah |
| `banquet` | a small rich dinner at evening, soft lamps, quiet cups and dishes, low pleasant murmur of a few people | SA3 medium | 26 | esther |
| `camp_day` | a large ancient army camp in daytime, distant men talking, wooden tools, tents flapping, a few donkeys far away | SA3 medium | 26 | gideon, elah |
| `camp_evening` | an army camp in the evening, small campfires crackling, distant low talk of tired men, crickets starting | SA3 small sfx | 26 | elah |
| `city_crowd` | a city street lined with a big excited crowd watching a procession, cheering and chattering, horse walking | SA3 medium | 26 | esther |
| `city_dusk` | an ancient walled town at dusk heard from a rooftop, distant murmur of people, far off dogs, swifts, soft wind | SA3 medium | 26 | road, jericho |
| `city_joy` | a whole city celebrating outdoors, thousands of people cheering, laughing and clapping, joyful | SA3 small sfx | 26 | esther |
| `city_square` | a wide ancient city square in daytime, many people walking and talking far away, donkeys, carts, pigeons | SA3 small sfx | 26 | esther |
| `crowd_far` | a very large crowd of people spread over a mountainside, distant low murmur, outdoors | SA3 medium | 26 | carmel |
| `crowd_outside` | a tight crowd of people pressing around the door of a house, many voices murmuring outdoors | SA3 medium | 26 | roof |
| `dawn_birds` | the first birds before sunrise in a rocky garden with olive trees, sparse dawn chorus, cool still air | SA3 medium | 26 | joanna |
| `drips` | water dripping slowly from ropes and sails onto a wet wooden deck after a storm, sparse soft drips | SA3 small sfx | 26 | jonah |
| `drums_far` | ancient hand drums beating steadily far away across a mountaintop, muffled and hypnotic, faint wind | SA3 small sfx | 26 | carmel |
| `enemy_camp_night` | a huge sleeping army camp in a valley at night, distant low voices, far campfires crackling, camels shifting, night insects | SA3 small sfx | 26 | gideon |
| `evening_hill` | a grassy hillside above a lake at dusk, first crickets, soft evening breeze, a few distant voices going home | SA3 medium | 26 | loaves |
| `fire_great` | a gigantic roaring bonfire, deep powerful flames, intense heat, continuous roar and crackle | SA3 medium | 26 | carmel |
| `fire_small` | small campfire of thorn twigs crackling gently, close, soft low flames, at night | SA3 medium | 26 | shepherd, road, gideon |
| `glory` | a hushed hum with a shimmer above it | our synth | 26 | shepherd, hills, road, joanna |
| `great_hall` | the empty air of a vast stone columned hall, deep soft room tone, faint echoing murmurs far away | our synth: room tone + crowd_far set far back | 26 | star, esther |
| `gulls` | a few seagulls calling far off over a quiet sea shore, light surf | SA3 medium | 26 | jonah |
| `harbour` | a small ancient harbour at dawn, gentle water lapping on stone and wooden hulls, ropes creaking, distant dock workers | SA3 medium | 26 | jonah |
| `hill_crowd` | thousands of people sitting on a grassy hillside, a wide soft murmur, children far away, larks, breeze in grass | SA3 small sfx | 26 | loaves |
| `hill_quiet` | a grassy hillside where a huge crowd has gone silent, soft breeze in tall grass, a lark far away | SA3 medium | 26 | loaves |
| `hold_storm` | deep inside the dark hold of a wooden ship during a storm, muffled waves booming on the hull, timbers creaking, bilge water sloshing | SA3 small sfx | 26 | jonah |
| `lake_shore` | small waves lapping on a pebble shore of a wide lake, spring birds, light breeze | SA3 medium | 26 | loaves |
| `lamp_quiet` | near silence in a small room, only the tiny flutter of oil lamp flames, tense still air | our synth: room tone, lamp flutter | 26 | hills, esther |
| `library` | a quiet old library at night, low soft room tone of a big wooden room, a faint distant fireplace, a very rare soft creak of old wood | our synth: room tone + fire_small set far back, two faint creaks | 26 | shepherd |
| `march_far` | a long column of thousands of soldiers marching in step on dry earth far away, heard from a high wall, low steady tramping, no voices | SA3 medium | 26 | jericho |
| `market` | an ancient open air market by a harbour, busy crowd of people talking and bargaining, baskets and pots | SA3 medium | 26 | jonah |
| `morning` | early morning in green countryside hills, gentle birdsong, light breeze, fresh and peaceful | SA3 medium | 26 | shepherd, hills, road, gideon, roof, joanna |
| `night` | quiet night in dry open hills, soft crickets chirping, faint warm breeze, very calm | SA3 medium | 26 | shepherd, road, star, jericho, gideon, joanna |
| `palace_night` | a great palace asleep at night, still air in a big stone room, distant crickets in a garden, faint fountain | our synth: room tone + night, palace_room set far back | 26 | star, esther |
| `palace_room` | a large airy palace chamber, a small fountain trickling somewhere in a courtyard, soft breeze in curtains, very quiet | SA3 small sfx | 26 | esther |
| `rain_heavy` | heavy rain pouring down on dry earth and rocks, dense steady downpour | SA3 small sfx | 26 | carmel |
| `roof_wind` | a light breeze on a flat rooftop, sparrows, faint muffled murmur of people below | SA3 medium | 26 | roof |
| `room_crowd` | a small room packed with quiet people, low murmurs, shifting, breathing, cloth rustling | SA3 small sfx | 26 | road, jericho, roof, joanna |
| `room_night` | the inside of a small mud brick room at night, near silence, very soft air, a tiny oil lamp flame flutter, faint night outside | our synth: room tone, lamp flutter + night set far back | 26 | jericho, joanna |
| `room_quiet` | a small shuttered stone room by day, near silence, soft air, muffled sparrows outside | our synth: room tone + room_quiet set far back | 26 | star, joanna |
| `sea_calm` | open sea on a fair day seen from a sailing ship, soft water rushing along a wooden hull, light wind in the sail | SA3 small sfx | 26 | jonah |
| `sea_still` | a perfectly flat windless sea, near silence, tiny ripples touching a wooden hull | SA3 medium | 26 | jonah |
| `sea_storm` | a violent storm at sea, huge waves, howling wind, driving rain and spray, continuous roar | SA3 medium | 26 | jonah |
| `sheep` | a flock of resting sheep in a stone fold at night, quiet breathing, shuffling, chewing, occasional very soft low bleat | our synth: room tone + sheep, night | 26 | shepherd |
| `ship_creak` | the timbers and ropes of an old wooden sailing ship creaking slowly and rhythmically in a gentle swell | SA3 small sfx | 26 | jonah |
| `ship_groan` | an old wooden ship groaning and straining in a heavy storm, deep timber groans, creaking planks and masts | our synth: room tone + hold_storm, ship_groan | 26 | jonah |
| `stable` | the inside of a small stone stable at night, animals breathing slowly, hay rustling softly, a donkey and an ox chewing, warm and close | our synth: room tone + stable, stable set far back | 26 | shepherd, road |
| `stream` | a small clear shallow brook running over pebbles, gentle babbling water | SA3 medium | 26 | gideon, elah |
| `tent` | the inside of a big heavy goat hair tent, thick cloth moving and flapping slowly in the wind, ropes creaking softly, muffled camp outside | SA3 medium | 26 | elah |
| `tomb` | the inside of a small rock-cut chamber, dead still cool air, very low soft hollow resonance, no drips | our synth: room tone | 26 | joanna |
| `torches` | many burning torches roaring softly in the night air, fluttering flames, close | SA3 small sfx | 26 | gideon |
| `village_day` | a small lakeside village in the morning, chickens, sparrows, distant voices, someone grinding grain far off | SA3 small sfx | 26 | hills, roof, loaves |
| `village_night` | a small sleeping stone village at night, still air, faint distant crickets, light wind between houses | SA3 medium | 26 | shepherd, road, star, loaves |
| `water_drip` | water dripping and trickling from soaked wood and stones into a small trench, light wind | SA3 medium | 26 | carmel |
| `wind` | steady soft wind blowing over an open hillside, low and airy, no whistling | SA3 medium | 26 | shepherd, road, star, jericho, gideon, elah, joanna |
| `wind_dry` | hot dry wind over a bare rocky mountaintop, sandy hiss in dead thorn bushes, empty and thirsty | SA3 medium | 26 | carmel |
| `wind_sea` | steady onshore wind on a high headland above the sea, faint surf far below | SA3 medium | 26 | carmel |
| `wind_storm` | strong howling storm wind before heavy rain, powerful gusting air over a mountain slope | SA3 medium | 26 | carmel |

## Sounds (89)

| id | what was asked for | made with | s | stories |
|---|---|---|---|---|
| `armor_clank` | metal armor clanking | SA3 medium | 1.4 | elah |
| `armor_drop` | metal armor dropped on the ground | SA3 small sfx | 2 | elah |
| `ash_touch` | a hand brushing through sand | SA3 small sfx | 1.8 | carmel |
| `bar_lift` | heavy wooden bar sliding off a door | SA3 medium | 2.2 | jericho |
| `basket_set` | a wicker basket put down | SA3 small sfx | 0.78 | hills, star, elah |
| `battle_cry` | a large crowd of men roaring a battle cry | SA3 small sfx | 5.5 | elah |
| `bread_break` | tearing crusty bread | SA3 small sfx | 1 | jericho, elah, loaves |
| `bread_soft` | tearing soft bread | SA3 small sfx | 0.8 | hills, loaves |
| `breath` | a person breathing heavily | SA3 small sfx | 3 | carmel |
| `camel_grunt` | a camel groaning | SA3 small sfx | 2.5 | star, gideon |
| `camp_panic` | a crowd of people screaming in panic | SA3 medium | 6 | gideon |
| `climb_step` | a footstep on loose rocks | SA3 medium | 0.7 | carmel, roof |
| `cloth_shake` | cloth rustling | SA3 small sfx | 0.8 | jonah |
| `cloth_tear` | tearing cloth | SA3 medium | 1.2 | road |
| `cloth_wipe` | wiping a board with a cloth | SA3 small sfx | 0.64 | hills |
| `coals` | embers crackling softly | SA3 medium | 3.5 | jonah |
| `cord_tie` | fabric being pulled and tied into a knot | SA3 medium | 1.5 | jericho, loaves |
| `count_tap` | a wooden stick tapping | SA3 small sfx | 0.2 | gideon |
| `court_step` | a footstep on a stone floor | SA3 medium | 0.36 | esther |
| `crowd_gasp` | a crowd gasping | SA3 medium | 1.19 | roof |
| `crowd_hush` | a crowd murmuring and going quiet | SA3 small sfx | 5 | carmel |
| `cup_fall` | a metal cup falling and rolling on the floor | SA3 medium | 2.6 | esther |
| `deep_water` | water lapping against a boat hull | SA3 medium | 5 | jonah |
| `dish` | a ceramic dish placed on a table | SA3 small sfx | 0.68 | joanna |
| `door` | a wooden door opening | SA3 small sfx | 2.62 | shepherd |
| `door_creak` | an old wooden door creaking | SA3 small sfx | 2.5 | jericho |
| `door_pound` | pounding on a wooden door | SA3 medium | 2.4 | jericho |
| `drums_wild` | the prophets' drums breaking loose | SA3 medium (drums take), cut from a longer take | 5.8 | carmel |
| `feet_land` | a person landing on dirt with a thud | SA3 medium | 0.92 | jericho |
| `fire_fall` | a huge explosion of fire roaring | SA3 small sfx | 6 | carmel |
| `flax_rustle` | rustling dry straw | SA3 small sfx | 1.6 | jericho |
| `footstep` | a footstep on dirt | SA3 medium | 0.5 | shepherd, roof, loaves, joanna |
| `gate_shut` | a huge wooden gate slamming shut | SA3 small sfx | 3.81 | jericho |
| `giant_fall` | a heavy body in metal armor crashing to the ground | SA3 medium | 2.41 | elah |
| `glory_hit` | light arriving: a low warm note and a choir opening | our synth | 6 | shepherd, hills, joanna |
| `goat` | a goat bleating | SA3 medium | 1.3 | roof |
| `grass_crawl` | moving through dry grass | SA3 medium | 1.2 | gideon |
| `great_doors` | giant doors creaking open in a large hall | SA3 medium | 5 | esther |
| `great_shout` | a whole people shouting at once | SA3 medium (roar take), 4 pitch-shifted copies and a low rumble | 5.5 | jericho, elah |
| `grind` | grinding with a mortar and pestle | SA3 small sfx | 1.3 | hills, joanna |
| `guard_steps` | slow footsteps on gravel | SA3 medium | 3.81 | gideon |
| `hall_step` | a footstep echoing in a large hall | SA3 small sfx | 0.96 | esther |
| `heartbeat` | three heartbeats, 2.6 s, so repeated plays keep the pulse | our synth | 2.75 | star, gideon, elah |
| `horn_long` | the seven horns held in one long blast | SA3 medium (shofar take), 2 takes together, a little apart in pitch | 5.51 | jericho |
| `horn_one` | one ram's horn at night, answered by the valley | SA3 medium (shofar take), with valley echo | 3.6 | gideon |
| `horn_ram` | your own ram's horn, close and raw | SA3 medium (shofar take), dry | 2.78 | gideon |
| `horns_all` | three hundred horns, ragged, from three sides | SA3 medium (shofar take), 14 short blasts from 2 takes, each at its own pitch, time and place | 5.25 | gideon |
| `horns_far` | seven horns heard from the wall, far below | SA3 medium (shofar take), 7 short blasts from 2 takes, each at its own pitch and time, darkened | 5.2 | jericho |
| `jar_break` | pottery smashing | SA3 small sfx | 1.74 | gideon |
| `jar_clink` | clay pots clinking | SA3 medium | 0.33 | gideon |
| `jug_set` | a metal jug placed on a table | SA3 small sfx | 0.26 | esther |
| `knife_notch` | a knife cutting into wood | SA3 small sfx | 0.25 | elah |
| `knock` | knocking on a wooden door | SA3 medium | 1.96 | shepherd, hills, jericho |
| `lamb` | a lamb bleating | SA3 medium | 1.47 | shepherd |
| `lamb_soft` | a baby lamb bleating softly | SA3 medium | 1.45 | shepherd |
| `many_feet` | many people walking on gravel | SA3 medium | 6 | gideon |
| `mud_fall` | dirt and debris falling | SA3 small sfx | 2.8 | roof |
| `mud_scrape` | scraping and digging dry earth | SA3 medium | 1.2 | roof |
| `newborn_cry` | a newborn baby crying | SA3 medium | 4 | road |
| `oar_snap` | thick wood cracking and breaking | SA3 medium | 1.09 | jonah |
| `oar_stroke` | rowing a boat with a wooden oar | SA3 small sfx | 1.8 | jonah |
| `pebbles` | small stones rattling | SA3 small sfx | 1.2 | jonah |
| `rain_hands` | raindrops starting to fall | SA3 medium | 4 | carmel |
| `rope_creak` | a rope creaking under strain | SA3 medium | 1.5 | jericho, roof |
| `rope_haul` | a rope pulled through a creaking wooden pulley | SA3 medium | 1.4 | jonah |
| `run_step` | a single footstep on gravel | SA3 medium | 0.31 | shepherd, elah, carmel, loaves, joanna |
| `sail_haul` | a canvas sail flapping | SA3 medium | 1.54 | jonah |
| `scratch` | scratching stone on a plaster wall | SA3 small sfx | 0.3 | jericho |
| `scroll` | unrolling a parchment scroll | SA3 small sfx | 1.4 | esther |
| `silver` | coins clinking in a hand | SA3 medium | 1.3 | jonah |
| `sling_whirl` | rhythmic whooshing of something swung in circles | SA3 small sfx | 2.97 | elah |
| `soldiers_run` | many people running footsteps with armor jangling | SA3 small sfx | 5 | jericho |
| `splash_big` | a big splash in water | SA3 medium | 1.55 | jonah |
| `splash_man` | a person falling into water | SA3 medium | 2.6 | jonah |
| `stick_snap` | a dry stick snapping | SA3 small sfx | 0.16 | road, elah, roof |
| `stomach` | a stomach growling | SA3 medium | 1.8 | loaves |
| `stone_roll` | a heavy stone rolling and grinding | SA3 medium | 2.6 | roof, joanna |
| `stone_set` | a heavy stone placed on stone | SA3 small sfx | 0.37 | carmel |
| `strap_pull` | leather strap creaking and tightening | SA3 medium | 1 | elah |
| `street_shouts` | men shouting in the street in the distance | SA3 small sfx | 5 | jericho |
| `thunder` | thunder | SA3 medium | 6 | shepherd, carmel, jonah |
| `torch_roar` | a torch flame roaring | SA3 medium | 3 | gideon |
| `tumult_far` | a distant crowd in panic | SA3 small sfx | 6 | jericho |
| `ui_find` | a soft short plucked string | SA3 medium | 0.7 | shepherd |
| `wall_fall` | a building collapsing, rubble and rumble | SA3 small sfx, made longer by tools/audio/wall_long.py | 15.5 | jericho |
| `water_pour` | pouring a lot of water | SA3 medium | 3.5 | road, carmel |
| `water_scoop` | scooping water by hand with a splash | SA3 small sfx | 1.8 | gideon |
| `wave_crash` | a huge wave crashing | SA3 medium | 5 | jonah |
| `wine_pour` | pouring wine into a cup | SA3 medium | 2.8 | esther |
