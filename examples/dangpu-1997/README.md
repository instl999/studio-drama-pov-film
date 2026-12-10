# Worked example: 当铺小学徒 (a 16:9 plan that passes check)

A 63 s first-person short, planned up to the first spend and never generated: two scenes (1997 and 2007, winter), eight shots, one pawnshop counter. The apprentice behind the counter is the camera. A girl pawns her grandmother's jade bracelet for school fees, and he quietly adds 100 yuan of his own. Ten years later she comes back to redeem it, and the boss says it was sold long ago. The turn (S07): the apprentice unfolds a handkerchief from his own drawer, and the bracelet is in it. He had bought it back himself.

It was written on 2026-12-09 by an agent working from this repository's docs alone (a fresh-clone rehearsal), then revised against every rule `film.py check` holds. It is the example to read for **the current 16:9 form**. `examples/nvidia-2001` is the older vertical form, finished and delivered.

| File | What to learn from it |
|---|---|
| `source/script.txt` | The script, in the series' scene format, with the 片头 line |
| `DECISIONS.md` | The decision sheet. Its last section lists what was changed after check, and why |
| `film.json` | The whole plan, 16:9: payoffs on the clock, the turn marked (S07, stage 3), music stretches, every shot over the 3,000-character floor without repeated sentences |
| `shots/E01.md` | The shot list `check` writes from it, which is what the owner signs off |
| `cast/*.md` | The prompts of the reference images still to be made |

`python3 series/tools/film.py check examples/dangpu-1997` ends with `check: 0 failed` and prints no warning (it needs `FILM_MUSIC_DIR` for the music stretches). `film.py budget` puts it at about 2,040 credits at `720p_up` with 55% for re-takes.

What check does not judge, and a reader should: whether the turn lands for a viewer (the reveal is planted once, in S03's hand hesitating over the drawer, and answered in S07), whether eight shots at one counter hold for 63 s, and whether the stages are too busy for the image model (`qc` records each stage's action count for that).
