# What the reference shorts do (study of 2026-12-05)

The bar for this series: 60 Douyin AI shorts the owner chose as references, 98 minutes in all. 42 are first-person ("假如你… / 当你…") shorts, which are the bar. The other 18 (third-person dramas and sketches, a brand film, a framed vertical biography, two making-of videos, and an 11-minute maker documentary) were read for what they teach, and weighted less.

This page has the measurements, what the strongest films do on screen, the ten that set the bar, and how far this pipeline was from them (the delta). The rules that came out of it are written into `FORMAT.md`, `AGENTS.md` and `FILM.md` and enforced by `film.py check`, so a new agent gets them without reading this page. Read it when you want to know *why* a rule is there.

**Learn the craft, never copy the works.** No reference's story, characters or look are reused one to one. Several references show real politicians, athletes or business people; they were studied for staging only. Our films use invented characters, as `FORMAT.md` section 6 says.

## How it was measured

Nothing here is an impression unless it says so.

- **Cuts**: ffmpeg's per-frame scene score (a cut is a score of 0.32 or more, or 0.18 or more and four times its neighbours), plus soft transitions (dissolves and morphs) found from 2 fps frames whose picture and colour histogram both jump with no hard cut nearby. The detector was checked by eye on frame sheets. It still undercounts long dissolves: in the 西游 pieces the reviewers counted about twice the detected shots. Shots under 1 s are mostly the middle of a dissolve or a flash, and are reported separately.
- **Camera movement**: phase correlation and pixel change between consecutive 2 fps frames inside a shot. "Moving" means a global shift of 1/96 of the frame or more, or a large picture change.
- **Speech**: the pipeline's own recogniser (`jimeng-novel transcribe`, 0 credits a call). 59 of 60 were transcribed; the 11-minute documentary timed out.
- **Text on screen**: macOS Vision text recognition on one frame a second, giving position and height for each piece of text.
- **Music**: no off-the-shelf classifier was available, so this is a proxy. It is the strength of a regular beat in the percussive part of the sound (the autocorrelation peak of onset strength at 0.3 to 1.2 s), measured per second and taken at the median. On six generated drama clips known to have no music it read 0.15 to 0.28. A film reading 0.33 or more is counted as "rhythmic music likely". Treat it as an estimate, not a fact. The making-of video says outright that its film had BGM added in the edit.
- **Loudness**: EBU R128 integrated loudness of the sound track.
- **Shot design, POV grammar, visuals, structure and scores** come from four reviewers. Each read every shot sheet (each shot's start, middle and end frame) and the transcript and on-screen text of 15 or 16 references, and wrote a note per film with frame references. These are judgments, made from frames, and scored 1 to 10.

The working files (frames, sheets, transcripts, per-film notes, scripts) are in `~/first-pov-study/` on the machine that made the study. They are not in the repository; this page carries everything the pipeline needs.

## The numbers

First-person references (42), with the top ten in brackets where they differ:

| | p25 | median | p75 |
|---|---|---|---|
| Length, s | 74 | **90** | 108 |
| Aspect | 42 of 42 landscape 16:9 (all 60 but two) | | |
| Source resolution | 4K: 38% (top ten 50%); 1440p: about 20%; the rest 1080p | | |
| Average shot length, s | 4.1 | **5.0** (6.1) | 6.4 |
| Shot length, s, shots of 1 s or more | | **5.2** (5.9) | |
| Shots of 8 s or more | 31% of shots, **59% of screen time** | | |
| Longest shots (p90) | 13 s: one generated clip, used whole | | |
| Detected shots under 1 s (dissolve stubs, flashes) | 30% (34%) | | |
| Soft transitions a minute | 2.5 | **6.2** (7.4) | 8.5 |
| Average shot, first 15 s | 3.0 | 5.0 (**3.75**) | 5.0 |
| Average shot, middle | 3.7 | 4.6 (5.6) | 5.9 |
| Camera moving, share of frame pairs | 0.66 | **0.76** | 0.84 |
| Camera still | | 0.09 | |
| Speech, share of running time | 0.63 | **0.74** | 0.82 |
| Spoken characters a minute | 154 | **190** (178) | 238 |
| Text on screen, share of seconds | 0.52 | 0.61 | 0.71 |
| Text in the lower third, share of seconds | 0.49 | **0.58** | 0.66 |
| Text at the top, share of seconds | 0 | **0** | 0.07 |
| Subtitle box height, share of frame height | 0.07 | **0.08** | 0.08 |
| Integrated loudness, LUFS | −19.4 | **−18.1** | −16.3 |
| Rhythmic music likely (beat 0.33 or more) | **69%** of first-person films (top ten 80%); 22% of the others | | |

For comparison, the series' worked example (`examples/nvidia-2001`) is 152 s long and vertical, with shots averaging 10.1 s, 154 spoken characters a minute, a black subtitle strip, the premise at the top for 7 s, and no music.

**Reading these numbers.** The first-person shorts are not fast-cut. Most of their screen time is long, moving takes of 8 to 15 s, each of which is one generated clip used nearly whole, so the grammar is close to ours. What differs is everything around the takes. Takes are joined by quick dissolves or morphs (about six a minute), the opening 15 s are cut faster, and inserts of a hand or prop run 1 to 3 s. Dialogue runs almost the whole length, at about 190 characters a minute, and most of it is said by other people into the lens. The non-first-person references cut twice as fast (average shot 2.8 s, a median shot of 2.3 s) and are not the model for this series.

## What the strongest films do

### Format
- **Landscape 16:9**, full frame. The two vertical references are the weakest of their kind: one puts the picture inside a decorated 9:16 frame, which makes it small on a phone.
- **90 seconds** is the centre (74 to 108). The longest first-person short is 155 s.
- **Sharp**: half of the top ten were delivered at 4K and the rest at 1080p or 1440p. Nothing looks enlarged from 720p.

### Hook (first 3 seconds)
Every top-ten film puts one of these in the first frame, together with the premise caption:
- **A prop pushed at the lens**: a contract shoved at you on a rooftop in the rain, a ring left on the table, a list of bride-price demands slid across, an assistant thrusting a deal at you while you fish.
- **The impossible thing already happening**: a milk bottle floating over a newborn's cot, a sword lifting off its stand toward a servant's broom, light cracking through a testing stone under your palm.
- **An insult or a block aimed into the lens**: "你爸穷了一辈子 / 你还能有啥出息" said straight at you; a guard's palm on the lens, "staff only".
- **A look down at your own body**: your boots on the pitch, a baby's belly with an eight-pack. This tells you who "you" are before a word is said.

The weak openings start on pretty B-roll or a static medium shot and wait.

### Structure
- **Underestimation, then recognition, inside 6 s**: "Sir, staff only" becomes "孙总 您怎么还在这"; "挤什么挤" becomes "董事长 到您上台领奖了". The making-of's prompt writes this beat out as its 爽点 sentence.
- **The first payoff (爽点) lands by 5 to 15 s**, then one every 6 to 15 s. A payoff is a visible turn: someone kneels, a door opens, a number is said, a rival goes quiet. Middle stretches of 20 to 30 s without one are where the weaker films sag.
- **Escalation on a ladder**: scale (milk bottle → crane → mothership → galaxy), rank (each new rival kneels), or status (each place defers more than the last).
- **Public win early, private return late.** The two best (国足, 上市回村) put the public triumph at 15 to 25 s and spend the back half on people from the hero's past speaking into the lens.
- **End on a small human beat and a callback**, not the biggest effect: hands washing at the sink with the medal in it, "总不能我一个人走出去", a hand on grandma's shoulder, the villain of the opening calling to beg. No call to action.
- **Sponsor scenes kill the middle.** Four references stall for 10 to 23 s on a product. We have none; keep it that way.

### Shot design and POV grammar
- **The hands work in every scene.** In the best films hands are in 60 to 80% of shots, and they always do something: shake, sign, take the keys, press the button, flick, point at empty land, rest on a shoulder. In the weak ones the camera sits and listens to talk. The making-of's prompt requires three named physical interactions per segment (the lens blocked, a handshake, pressing the button) "to lock the first person".
- **The sleeve is the hero's face.** One fixed cuff or sleeve is in every hand shot (a red kasaya, a black embroidered cuff, a suit cuff with a watch, servant grey that never upgrades), and it changes to mark a time skip or a rise.
- **Everyone talks into the lens, and the hero says little.** His strongest lines are two to four characters ("让他们等", "说完了吗", "明天"). Others carry the exposition and the stakes, and the numbers.
- **People touch you**: they grab your wrist, put a cup in your hand, lean in to open your door. Touch is the cheapest proof of a body behind the lens.
- **The camera walks**: into a hall, through a parting crowd, up to a door. It turns its head to whoever speaks and looks down at what is handed over. 76% of frame pairs move.
- **No mirrors.** None of the 42 uses a mirror or reflection reveal; the sleeve does that work.
- **POV breaks hurt.** A third-person "poster" shot of the hero's back, a rival given the close-ups the hero never gets, the hero absent from his own triumph: each was marked down. The making-of names "it turned into third person" as the model's most common failure.
- **Lens**: a natural to slightly wide lens at eye height. People are framed chest-up while they speak and crowds are wide, with a shallow background in close-ups.

### Reveals and power
- **Power is social, not an effect**: rows of bowed backs in a symmetric hall, a crowd parting to both sides, an empty hall after an off-screen blast, villagers crowding the car window, photographers turning their cameras on you.
- **Effects only where scale is the joke**: a twig against a blood-red sword, a palm against lightning.
- **Light**: low warm sun, backlight and flare at the payoff. The top films are graded warm and golden even in hard times; the drop to cold is brief and local.

### Scene changes and time
- **Within a scene, hard cuts** on an action or a turn of the head.
- **Between scenes and across time, a quick dissolve or morph** (about 0.5 s; roughly six a minute): a fist on an old table becomes a fist in a suit cuff on a car armrest; a certificate in your hand becomes the same certificate in your mother's; one era's street morphs into the next while the camera keeps walking.
- **Time is told by things**: sleeves, props, a clock, a line of dialogue with a number. When a card is used it is short: "三年后", or a second-person caption ("六年前，你15岁：").

### Visuals: what reads premium and what reads cheap
Premium: high resolution and clean detail; warm golden-hour or practical light with real depth; composed crowds in symmetric rows, seen from behind or backlit; worn, specific sets; one consistent grade across eras.

Cheap AI tells the reviewers marked: pseudo-text on LED walls, plaques and banners ("Reot Reaks"); mushy or cloned faces at the edges of crowds; generic "AI beauty" faces; the time of day changing between angles of one scene; letterbox bars drifting in a climax; long static dialogue takes with no camera behaviour; raw 13 to 15 s takes left uncut when nothing happens in them.

### Text on screen
- **Premise caption**: the second-person premise ("假如你…：", "当你…："), in bold yellow with a dark outline, on the **left**, in the middle or lower third (top of the text 0.40 to 0.65 of the frame height, about 0.09 to 0.10 high). It is up for **2 to 3 s** from the first frame. No premise at the top of the frame, and no title card.
- **Subtitles**: white, sans-serif, with a thin dark outline or shadow and **no strip**. They are centred low (centre at about 0.83 to 0.88 of the frame height), the box about 0.07 to 0.08 of the frame height (the glyphs about 5%, about 54 px on 1080). One line at a time, in the lower third for **58%** of the running time.
- **Time captions**: short, the same family as the premise caption, or a small date card.
- **Nothing else**: no narration lines, no persistent title. Some carry a small "AI 虚构演绎" mark top right.

### Sound
- **Dialogue inside the clip**, spoken to the lens, for three quarters of the running time.
- **A music bed is the norm**: rhythmic music is likely in 69% of the first-person films and 80% of the top ten, against 22% of the others. The making-of's workflow is to generate clips with no automatic BGM and add ambience and BGM in the edit.
- Mixed to about **−18 LUFS** integrated (−19 to −16).

## The workflow the two making-of videos describe

**《上市回村》拆解教程 (7692066638880060873, for the 6-million-play 7691333086151755914)**
- The story is split into segments, and a chat model drafts each segment's prompt from the plot, shots and requirements. The prompts are revised against what comes back.
- The generator was Seedance 2.5 on an infinite canvas, at **16:9, 720p**, with 5 s set on the clip shown.
- Each shot is generated several times, and the most normal take is kept.
- In 剪映 the failed shots are removed, **"人物之间没必要的停顿压掉"** (pauses between people's lines are cut out), and subtitles, ambience and BGM are added.
- **The prompt pages it shows:**
  - A global block: format and look ("16:9横屏，写实真人电影风格，…纪录片质感，真实、高级、震撼，节奏紧凑"), and **【核心要求：严格第一人称POV】**. That block says: the camera is his eyes; no other man stands in for him; no front face, profile, back, back of the head or full body; no third-person follow, over-the-shoulder, selfie or aerial; a camera move is him walking and a camera turn is him turning his head; **everyone who talks to him looks into the lens**; he is only hands and cuffs from the bottom edge; no subtitles, title, watermark or automatic BGM; and a whitelist of the sounds to keep.
  - A cast block that fixes the crowd's make-up by percentage.
  - Time-coded beats (0–5 s, 5–10 s …) with the lines in quotation marks and the **爽点 sentence written out**.
  - A closing **【最终强制要求】**: one hero only, and that is the camera; the first frame is specified; everyone who says his name looks into the lens; **three named physical POV interactions**; numbers said in dialogue, never on screens ("不要依赖屏幕生成准确数字").
- **The failures it shows**: the shot turns third person; a car drives backwards; the camera gets out of the car before "I" do; a handshake that never lets go; the crowd turns all foreign; celebrity-like faces.

**即梦短剧工作室 promo (7702035048614221222)** is a sponsored remake of the 迈巴赫回村 short (7689105825985860270). Its claims match what this pipeline already has: build the characters, vehicle and places once as assets and reuse them; write "no hero face, no bystander view" into every shot; block complex shots on a 3D stage; check continuity in a pre-visualisation; test at 480p or 样片 and upscale once satisfied. The remade clips are clean first person, but the video never reaches a payoff.

## The bar: the ten strongest

Ranked by the reviewers' six scores (hook, shot design, visuals, POV immersion, payoff, keep watching) and checked by eye on their sheets. Across groups the scores are only roughly comparable, so the ten were also chosen to cover the genres the series will make.

| # | Reference | Genre | Why it is the bar |
|---|---|---|---|
| 1 | 7690932973700632947 假如你是国足队长 | sports | Opens on a look down at your own boots plus "只要这球进". The trophy comes at 16 s, then a back half of people from your past. It ends with hands at the kitchen sink and the medal in it. The camera is physical and varied, with no dead air in 76 s |
| 2 | 7715758770210884955 假如你天生超能力 | modern fantasy | Hands tell the story in about 70% of shots, and the sleeve marks each age. The scale doubles at every beat. Effects are premium and consistent, and it ends on a quiet "你没事吧" to the lens |
| 3 | 7712804829478882595 若你出身杂役却为混沌剑体 | 修仙 | The premise, a hand and a miracle are all in frame 1. Seven vignettes in 85 s, each a mundane prop beating a spectacular threat. The humble sleeve is a running joke, and it ends on a comic anticlimax |
| 4 | 7711320586181446921 如果一个人经历了古今 | eras / time | One long walking take per era, each morphing into the next under one warm grade. Hands are busy in every era, the hero is laconic, and each era's people state the stakes. The closest model for a film that crosses decades |
| 5 | 7691333086151755914 假如你27岁，公司上市后回村 | 回村 | Blocked and then recognised in 3 s. Long walking takes, handshakes and a phone call from home as the hinge, and a moral last line. Its prompt is documented in the making-of. Flaw: pseudo-text on its LED walls |
| 6 | 7689105825985860270 当你开着迈巴赫回村 | 回村 | The template the genre copies (the 即梦 promo remakes it). The car door opens onto a village that has waited all morning, the walk is unbroken from group to group, a payoff comes every 6 to 10 s, the hero barely speaks, and the loyal poor friend is rewarded |
| 7 | 7706125293643349224 假如你被亲戚瞧不起，15年后衣锦还乡 | 回村 / time skip | The insult is said into the lens in second 1, and a fist match cut covers 15 years by 7 s. Every hand insert is a story beat, and a late flashback recolours the opening |
| 8 | 7698740547137129737 《我的仙帝父亲》 | 修仙 | The most complete POV grammar: hands in about 80% of shots, and power by minimum effort (a one-finger flick at 31 s). A sleeve change marks the time skip, and it ends looking down a symmetric hall of bowing figures |
| 9 | 7713128151378906368 若重来一世 | rebirth / time travel | The best structure. Death and rebirth inside 5 s; knowing the future is staged as pointing at empty land; the rooftop villain comes back as a begging phone call. Flaw: a sponsor stretch of about 20 s |
| 10 | 7702438472941948169 如果和大圣开始就认识 | 西游 | The most physical POV: a rescue grip as the hook, a friend's shoulder kept in frame, scene changes by plunging through a waterfall and a whirlpool, and loyalty as the payoff |

**Held out for judging.** The blind reviews in the proving rounds compare our films with one of 7713128151378906368 (modern and time travel), 7712804829478882595 (修仙), 7690932973700632947 (modern) and 7702438472941948169 (西游). None of these four is used as a worked example in the docs, and a film is never tuned against the reference it is judged by.

## The delta: what the references do that this pipeline did not

Measured against `FORMAT.md` and `AGENTS.md` as they stood on 2026-12-05 (commit 568516a), ranked by how much it shows on screen.

| # | Where we were | What the references do | Shows on screen |
|---|---|---|---|
| 1 | Vertical 9:16, 1080×1920 | Landscape 16:9 in 42 of 42 first-person shorts | Every frame |
| 2 | Clips made at 720p and enlarged to the canvas in the edit | 1080p to 4K, sharp (half the top ten at 4K) | Every frame |
| 3 | Subtitles in an 84 px bold serif on a full-width black strip; premise at the top for 7 s; date lines; text-only narration lines | White sans subtitles about 5% of the frame high, thin outline, **no strip**, low centre; a yellow second-person premise caption on the left for 2 to 3 s; short time captions; no narration lines | Most seconds of the film |
| 4 | No music | A music bed in about 70% (top ten 80%), added in the edit, over ambience | Every second, by ear |
| 5 | "Cold base, warm where life is": a desaturated blue-grey base in hard years | Warm cinematic grade with low sun, backlight and flare, cold only briefly; clean high detail | Every frame |
| 6 | Hands open a scene, then lift to a face | Hands in 60 to 80% of shots and always doing a story verb; at least one physical interaction a scene (handshake, take, sign, press, being touched) | Most shots |
| 7 | "Something new every 9 to 12 s" | A visible payoff (爽点) by 15 s, then every 6 to 15 s on a ladder; recognition inside 6 s; public win early, private return, a callback ending | Whether people keep watching |
| 8 | Hard cuts only, "no decorative transitions" | Hard cuts inside a scene; a quick dissolve or morph (about 0.5 s) between scenes and across time, often on a matching object or gesture (about six a minute) | Every scene change |
| 9 | Shots of 5 to 30 s, average about 10; clips used whole; 152 s film | Long walking takes (59% of screen time in takes of 8 s or more) plus 1 to 3 s inserts; faster first 15 s (average shot 3.75 s); dead air cut out; about 90 s | Pace |
| 10 | First-person sentence and hands in the prompt | A POV lock: everyone who speaks to the hero looks into the lens, three named physical interactions a segment, and an explicit list of banned views | Fewer POV breaks |
| 11 | Crowds and scale described scene by scene | A vocabulary for power: symmetric rows of bowed backs, a crowd parting, cameras turned on you, backlit masses that hide weak faces; numbers spoken, never on screens | The payoff shots |
| 12 | 154 spoken characters a minute; the hero answers in a word or two | 190 a minute; the hero still says little, others carry the stakes and the numbers | Density |
| 13 | Finished mix about −15 LUFS | About −18 (−19 to −16) | Loudness only |

What we already do as the references do, and keep: first person throughout, people talking at the lens, the sleeve and cuff changing with the era, one continuous take per generated clip with the camera always moving, no readable text in the picture, no sponsor scenes, a reference image per person and place, several takes and the cleanest kept.

## Step 2: the change list (implemented on branch refs-tighten, 2026-12-06)

Each change goes into `FORMAT.md`, `AGENTS.md`, `FILM.md` or `DEVELOP.md`. Where it can be checked, `film.py check` enforces it.

1. **Landscape is the default.** `aspect` is a key of the series and of the film: `"16:9"` (the default for new films) or `"9:16"`. In a series it is locked by the series. It sets the clip and image ratio, the place masters (a landscape view from where I stand), the prompt's format line, the preview, the edit canvas (1920×1080) and the text layout. Vertical films keep their old layout unchanged.
2. **The 16:9 text layout**, locked in `text-styles.json` and drawn by `compose_episode.py`:
   - Subtitles: a white bold sans with a thin dark outline and soft shadow, no strip, centred low.
   - The premise: a yellow second-person caption on the left, up from the first frame for 3 s.
   - Time captions in the same style.
   - The AI notice top right.

   Narration lines are off in 16:9 films unless the film asks for them. `text_lock.py` checks both layouts.
3. **Finish `720p_up`, the new default.** Shots are generated at 720p. Each shot that passes its look-through is upscaled to 1080p with Jimeng's upscaler, and the final cut is built from those takes. `film.py upscale` already did this for `sample_up`; the 720p route now shares it.
4. **A music bed.** It is laid in the edit from the owner's mood-tagged library (`instl999/studio-drama-audio-library`; its path is set in `FILM_MUSIC_DIR`), one track per stretch of the film chosen by mood in `film.json`. It is ducked under speech and lifted at the payoff shots. Clips are still generated with no music. `"music": false` turns it off.
5. **Look.** The series' default look is warm and cinematic: low sun, backlight, clean detail, a natural slightly wide lens. Cold light is an accent for a hard moment, not the base. Era looks stay in each film's `styles`.
6. **Hands at work.** Every shot must give the protagonist's hands an action in at least one stage, and every scene must have at least one physical interaction with a person (taking, giving, a handshake, a touch). `check` fails a shot with idle hands unless it says why in `hands_none`.
7. **Payoffs on a clock.** Shots that carry a payoff are marked `payoff` in `film.json` with one line saying what turns. `check` fails a film whose first payoff starts after 15 s, or that goes more than 20 s between payoffs. `DEVELOP.md` and the series bible write the structure into the script stage: hook types, recognition inside 6 s, the ladder, the public win early and the private return, the callback ending, 60 to 110 s.
8. **Transitions.** Each scene says how it comes in: `cut` (the default inside a stretch of time), `dissolve` (0.5 s; the default when the date line or era changes) or `match` (a hard cut on a matching object or gesture, written into both shots' endings and starts).
9. **Pace.** Shots run 4 to 15 s, aiming at an average of 6 to 9. The opening scene must have at least three shots in its first 15 s, with inserts allowed. The edit trims silent heads and tails from each clip: at most 0.4 s of picture is kept before the first word and after the last, unless the shot's `ending` is an action. Films aim at 60 to 110 s.
10. **The POV lock in every prompt.** The runner adds the making-of's rules as fixed text:
    - everyone who speaks to the protagonist looks into the lens;
    - the views that never appear (face, profile, back, back of the head, full body, over-the-shoulder, third-person follow, selfie, aerial);
    - a camera move is him walking, a camera turn is him turning his head;
    - numbers only in dialogue, never on screens.

    Each shot's `must` lists its physical interactions.
11. **Staging vocabulary for power and crowds** in the shot recipe: rows of backs, a parting crowd, cameras turned on the lens, backlit masses, and crowd faces kept at mid-distance.
12. **Mix to −16 LUFS.**
13. **Judging kit.** `film.py sheet P` writes a shot sheet and transcript of the cut, in the same form as this study's, for a blind review against a reference.

## Step 3: how it is proved (the test plan)

- **Two films, 60 to 90 s each, Seedance 2.5 at 720p and upscaled, 16:9.**
  - Film A is modern, with a time skip; it is judged against 7713128151378906368.
  - Film B is fantasy (修仙 or 古装); it is judged against 7712804829478882595.
  - Each script is written fresh by the pipeline's own idea-to-script stage (`DEVELOP.md`), on a topic the story agent chooses that is not any reference's story.
- **Round 0, a probe** (about 550 credits): two shots of film A, generated and upscaled. This checks the landscape framing, the new look, the POV lock and the text layout before a whole film is spent.
- **Each round**: both films, each blind-reviewed by a fresh reviewer. The reviewer gets two shot sheets and transcripts labelled X and Y in random order, without knowing which is ours. It answers four questions with "wins / ties / loses" for X, with reasons and frame references:
  - Would you rather keep watching?
  - Shot design?
  - Visuals: the look, and premium or cheap?
  - POV immersion?

  The fixes go in at the step that failed, and the next round uses new scripts.
- **Done** when both films win or tie on all four questions against a reference they were not tuned on.
- **Credits** (Seedance 2.5 at 720p is 20 a second at 16:9, quoted by `jimeng-novel credit estimate` on 2026-12-05):

  | | Credits |
  |---|---|
  | Round 0 probe | about 550 |
  | One round (two films of about 75 s: 3,000 clips, 900 re-takes at 30%, about 100 images, about 150 upscale) | about 4,150 |
  | Day 1 (probe and round 1) | about 4,700 of the 8,000 daily cap |
  | Three rounds at most | about 13,000 over three days |

  Every spend is logged in `~/first-pov-study/SPEND.md` and in each film's ledger.

## Appendix A: every reference, measured

Sorted: first person by the reviewers' total score, then the others. ★ marks the top ten. `ASL` is the average shot length in seconds. `first 15 s` is the average shot length in the opening 15 s. `moving` is the share of frame pairs with camera movement, `speech` the share of running time with speech, and `text` the share of seconds with text on screen. `beat` is the music proxy (0.33 or more: rhythmic music likely). `keep-watching` is the reviewer's score out of 10.

| id | title (shortened) | kind | size | s | shots | ASL | first 15 s | moving | speech | chars/min | text | beat | LUFS | keep-watching |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 7690932973700632947 | 假如你是国足队长，带领中国队夺得了世界杯 | POV ★ | 4K | 76 | 31 | 2.4 | 1.67 | 0.61 | 0.70 | 147 | 0.41 | 0.47 | -18.9 | 9 |
| 7715758770210884955 | 假如你天生超能力，能有多强？ | POV ★ | 4K | 141 | 49 | 2.9 | 3.0 | 0.82 | 0.50 | 92 | 0.21 | 0.45 | -19.4 | 9 |
| 7712804829478882595 | 若你出身杂役却为混沌剑体： | POV ★ | 1080p | 85 | 13 | 6.5 | 5.0 | 0.66 | 0.69 | 167 | 0.51 | 0.28 | -15.2 | 9 |
| 7711320586181446921 | 如果一个人经历了古今是什么体验？ | POV ★ | 1080p | 105 | 15 | 7.0 | 7.5 | 0.89 | 0.73 | 189 | 0.66 | 0.36 | -15.5 | 9 |
| 7710631925132024730 | 假如你天生神力，能有多强？ | POV | 4K | 116 | 33 | 3.5 | 5.0 | 0.73 | 0.60 | 154 | 0.38 | 0.44 | -21.7 | 8 |
| 7698740547137129737 | 《我的仙帝父亲》 | POV ★ | 4K | 86 | 12 | 7.1 | 15.0 | 0.53 | 0.63 | 154 | 0.49 | 0.35 | -20.0 | 8 |
| 7696865267623775528 | 一分钟速通都市男频短剧： | POV | 4K | 82 | 22 | 3.7 | 2.5 | 0.86 | 0.63 | 161 | 0.55 | 0.46 | -19.3 | 9 |
| 7692751002139296474 | 假如全村凑钱送你上大学，后来你公司上市了 上一期 | POV | 4K | 120 | 20 | 6.0 | 3.0 | 0.69 | 0.82 | 238 | 0.67 | 0.47 | -19.2 | 8 |
| 7689105825985860270 | 当你开着迈巴赫回村，所有人的态度都变了 | POV ★ | 4K | 79 | 10 | 7.9 | 3.75 | 0.81 | 0.79 | 279 | 0.75 | 0.42 | -19.0 | 9 |
| 7702438472941948169 | 如果和大圣开始就认识是什么体验？ | POV ★ | 1080p | 85 | 26 | 3.3 | 1.67 | 0.94 | 0.75 | 159 | 0.54 | 0.23 | -16.4 | 8 |
| 7691333086151755914 | 假如你27岁，公司上市后第一件事是回村 | POV ★ | 4K | 95 | 16 | 5.9 | 5.0 | 0.83 | 0.80 | 249 | 0.66 | 0.47 | -18.8 | 9 |
| 7706125293643349224 | 假如你被亲戚瞧不起，15年后衣锦还乡 | POV ★ | 4K | 108 | 17 | 6.3 | 3.75 | 0.68 | 0.77 | 192 | 0.62 | 0.45 | -18.7 | 8 |
| 7685718799731618505 | 假如18岁高中状元，会有多爽？ | POV | 4K | 65 | 13 | 5.0 | 3.75 | 0.86 | 0.70 | 132 | 0.45 | 0.40 | -21.6 | 8 |
| 7713128151378906368 | 若重来一世，你能抓住风口吗？ | POV ★ | 1080p | 104 | 21 | 5.0 | 2.14 | 0.63 | 0.89 | 315 | 0.83 | 0.34 | -14.6 | 8 |
| 7705047210194846579 | 假如你是孙悟空，第一次上天当官…… | POV | 4K | 120 | 27 | 4.4 | 15.0 | 0.79 | 0.71 | 132 | 0.57 | 0.35 | -19.9 | 8 |
| 7708364623623343387 | 我也想跟陛下结婚啊，可惜我不是唐僧┭┮﹏┭┮ | POV | 1080p | 108 | 21 | 5.1 | 7.5 | 0.65 | 0.75 | 181 | 0.88 | 0.32 | -16.6 | 8 |
| 7693870274404265947 | 假如所有人都觉得你这辈子翻不了身 | POV | 4K | 84 | 18 | 4.7 | 3.0 | 0.67 | 0.88 | 276 | 0.71 | 0.39 | -18.2 | 8 |
| 7703857336145808703 | 妖猴！你二人作恶多端！ | POV | 1080p | 74 | 18 | 4.1 | 3.75 | 0.75 | 0.55 | 145 | 0.50 | 0.17 | -15.5 | 8 |
| 7692725280653282560 | 当你捡到了万魂幡： | POV | 4K | 61 | 17 | 3.6 | 3.75 | 0.87 | 0.73 | 162 | 0.64 | 0.26 | -17.9 | 8 |
| 7710825748923239680 | 当你成为天庭三大反骨仔的兄弟： | POV | 1080p | 92 | 14 | 6.5 | 5.0 | 0.81 | 0.83 | 212 | 0.64 | 0.35 | -15.4 | 8 |
| 7690588024891034921 | 当你刚入宗门就测出先天道体： | POV | 4K | 61 | 28 | 2.2 | 1.5 | 0.86 | 0.84 | 284 | 0.80 | 0.33 | -15.3 | 8 |
| 7690145473088294190 | 假如28岁就官拜丞相…… | POV | 1080p | 45 | 5 | 9.0 | 7.5 | 0.26 | 0.85 | 167 | 0.71 | 0.29 | -17.3 | 7 |
| 7696841640639751282 | 假如你是世界首富，你的一天会怎样度过？ | POV | 1080p | 98 | 35 | 2.8 | 2.14 | 0.76 | 0.50 | 337 | 0.39 | 0.49 | -21.4 | 7 |
| 7690960855332097289 | 当你21岁就当上了军团长： | POV | 4K | 87 | 23 | 3.8 | 3.75 | 0.74 | 0.67 | 194 | 0.64 | 0.33 | -17.4 | 8 |
| 7694251716828466466 | 当你成为天命之子： | POV | 4K | 71 | 15 | 4.8 | 3.75 | 0.79 | 0.49 | 90 | 0.61 | 0.43 | -21.0 | 8 |
| 7707259379854183695 | 曹操：未卜先知怎么玩儿？【本视频由LibTV制作 | POV | 1080p | 89 | 14 | 6.4 | 7.5 | 0.79 | 0.74 | 205 | 0.92 | 0.24 | -16.6 | 8 |
| 7714659448278486308 | 我就是你素未谋面的朋友啊┭┮﹏┭┮ | POV | 1080p | 96 | 17 | 5.7 | 5.0 | 0.75 | 0.84 | 268 | 0.79 | 0.40 | -14.2 | 8 |
| 7715782813340962099 | 假如你穿越为牛魔王： | POV | 1080p | 105 | 15 | 7.0 | 5.0 | 0.93 | 0.82 | 196 | 0.71 | 0.18 | -14.7 | 7 |
| 7706519846380440847 | 孙悟空：这师傅带着不烧心。[本视频由libtv制 | POV | 1080p | 94 | 15 | 6.2 | 5.0 | 0.85 | 0.83 | 231 | 0.65 | 0.38 | -17.1 | 7 |
| 7697633047084109082 | 当你成为了书中的反派圣子： | POV | 4K | 155 | 25 | 6.2 | 5.0 | 0.70 | 0.82 | 210 | 0.68 | 0.24 | -17.5 | 7 |
| 7701680295665306931 | 当你成为教廷骑士belike： | POV | 1080p | 85 | 9 | 9.4 | 5.0 | 0.95 | 0.62 | 135 | 0.55 | 0.35 | -16.7 | 6 |
| 7693165980867988755 | 成为传说中的光之巨人吧： | POV | 1080p | 68 | 14 | 4.9 | 2.5 | 0.71 | 0.41 | 138 | 0.59 | 0.37 | -18.5 | 7 |
| 7691339599347469609 | 当你真的成为了合欢宗宗主： | POV | 4K | 66 | 27 | 2.4 | 1.88 | 0.88 | 0.79 | 240 | 0.71 | 0.21 | -15.6 | 7 |
| 7705755417388911914 | （本视频由OiiOii AI制作） 穿越成不一样 | POV | 4K | 70 | 9 | 7.8 | 5.0 | 0.84 | 0.87 | 247 | 0.52 | 0.39 | -16.3 | 6 |
| 7694214550446752219 | 假如你是董事长，员工被欺负了 | POV | 1080p | 120 | 12 | 10.0 | 5.0 | 0.33 | 0.78 | 223 | 0.63 | 0.39 | -18.5 | 7 |
| 7715356795639696667 | 当你成为17年的计算机应届生： | POV | 1080p | 106 | 25 | 4.2 | 5.0 | 0.79 | 0.90 | 341 | 0.75 | 0.31 | -14.2 | 7 |
| 7701604799574686363 | 假如当年因为没钱被嫌弃，多年后你回村了… | POV | 4K | 105 | 22 | 4.8 | 3.0 | 0.70 | 0.74 | 226 | 0.57 | 0.41 | -19.7 | 6 |
| 7714688754728830054 | 假如2001年你买了2万英伟达，如今回村 | POV | 1080p | 119 | 24 | 5.0 | 2.14 | 0.53 | 0.66 | 165 | 0.45 | 0.48 | -19.8 | 7 |
| 7707633314065357990 | 假如你被自己创办的公司踢出局 | POV | 4K | 117 | 23 | 5.1 | 15.0 | 0.30 | 0.59 | 163 | 0.56 | 0.37 | -20.9 | 7 |
| 7705381187170931337 | 假如你成为亿万富翁，却能听见女友的心声… | POV | 1080p | 128 | 28 | 4.6 | 15.0 | 0.59 | 0.74 | 211 | 0.54 | 0.23 | -18.2 | 6 |
| 7703544626715682994 | 假如你回村用AI拍邯郸，大爷竟要跟你打赌 | POV | 4K | 69 | 14 | 4.9 | 5.0 | 0.76 | 0.84 | 162 | 0.52 | 0.46 | -20.1 | 6 |
| 7687233007946502062 | 假如你考上中央选调，身边的人突然都变了 | POV | 4K | 71 | 12 | 5.9 | 15.0 | 0.31 | 0.58 | 133 | 0.61 | 0.25 | -17.2 | 6 |
| 7687180462323063899 | 一觉醒来，明天就是高考 青春回来了，知识没回来。 | other | 4K | 29 | 15 | 1.9 | 1.5 | 0.40 | 0.88 | 314 | 0.86 | 0.17 | -17.3 | 8 |
| 7707280111951629030 | 这一背，才是十八岁最好的成人礼 | other | 4K | 95 | 34 | 2.8 | 1.36 | 0.83 | 0.52 | 100 | 0.32 | 0.51 | -21.9 | 7 |
| 7699787857691707254 | 从一根绣花针，到中国饰品女王 16 岁走出大山， | other | 4K 9:16 | 131 | 6 | 21.8 | 5.0 | 0.42 | 0.52 | 125 | 1.00 | 0.46 | -21.1 | 6 |
| 7700587949070585131 | 第1集 / 没有出息没关系，至少还有气息。 | other | 1080p | 134 | 54 | 2.5 | 3.0 | 0.75 | 0.89 | 259 | 0.87 | 0.18 | -15.0 | 7 |
| 7684973123208837363 | 年轻人不是不听劝，是看你怎么劝 | other | 1080p | 58 | 21 | 2.7 | 1.88 | 0.34 | 0.89 | 357 | 0.81 | 0.28 | -18.1 | 8 |
| 7684476652269147018 | 别让孩子输在起跑线上，可谁又在拖着他跑？ | other | 4K | 27 | 10 | 2.7 | 1.88 | 0.73 | 0.44 | 134 | 0.64 | 0.15 | -19.4 | 7 |
| 7690095039070188979 | 这场面试，越聊越不对劲 | other | 4K | 110 | 50 | 2.2 | 1.67 | 0.59 | 0.70 | 170 | 0.43 | 0.19 | -16.6 | 8 |
| 7681525457531712753 | 我们总以为还有下一次 很多遗憾，都从一句“等一下 | other | 4K | 56 | 37 | 1.5 | 1.25 | 0.62 | 0.42 | 104 | 0.36 | 0.23 | -23.5 | 7 |
| 7690551322991920586 | 小时候的梦想，长大后都实现了吗？ | other | 4K | 88 | 29 | 3.0 | 5.0 | 0.48 | 0.69 | 184 | 0.56 | 0.48 | -21.4 | 7 |
| 7683482049194539641 | 那天谁都没回头，后来也真的没再见。 有些话说出口 | other | 4K | 14 | 2 | 7.0 | 7.05 | 0.44 | 0.82 | 94 | 0.21 | 0.32 | -12.9 | 6 |
| 7684608781271942566 | 本来想找朋友诉苦，结果发现大家都“挺好” | other | 1080p | 29 | 5 | 5.7 | 3.0 | 0.64 | 0.71 | 195 | 0.66 | 0.23 | -16.1 | 7 |
| 7663026642133978422 | 同志，你好像遇到了一些麻烦啊…… | other | 1080p | 24 | 6 | 4.0 | 3.75 | 0.67 | 0.33 | 84 | 0.08 | 0.27 | -11.9 | 7 |
| 7700968866779860250 | 我用AI体验过很多人生，这次拍我自己 过去几个月 | other | 1080p | 684 | 259 | 2.6 | 1.15 | 0.60 | 0.00 | 0 | 0.79 | 0.17 | -18.8 | 6 |
| 7714290363306409638 | 原来雪王是这样长大的 | other | 4K | 172 | 95 | 1.8 | 1.67 | 0.75 | 0.70 | 103 | 0.58 | 0.58 | -24.5 | 6 |
| 7702035048614221222 | 500万播放的第一人称AI短剧怎么做？ 即梦短剧 | other | 4K | 141 | 30 | 4.7 | 5.0 | 0.29 | 0.97 | 336 | 0.87 | 0.18 | -19.4 | 4 |
| 7684859617420216306 | 当她跪下那一刻，全场沸腾 后来才知道，他们其实早 | other | 4K | 24 | 6 | 4.1 | 7.5 | 1.00 | 0.60 | 64 | 0.16 | 0.21 | -12.2 | 6 |
| 7662661128530447666 | 他说：“世界是你们的！” | other | 1080p 9:16 | 51 | 31 | 1.6 | 1.5 | 0.73 | 0.54 | 111 | 0.59 | 0.22 | -14.1 | 5 |
| 7692066638880060873 | 600万播放《上市回村》拆解教程来了！ | other | 4K | 108 | 19 | 5.7 | 5.0 | 0.54 | 0.97 | 367 | 0.87 | 0.17 | -17.3 | 7 |

## Appendix B: the first-person references, hook and lesson

One line each from the reviewers' notes, best first.

- **7690932973700632947** ★ — Looking straight down at your own gold boots and red socks on the grass (#1), VO "只要这球进 / 中国队就是世界冠军"; then the camera lifts to the goal and keeper (#2). Body-first framin *Lesson:* Start with a look down at the hero's own feet/hands in costume; it sets identity and stakes before a word is said.
- **7715758770210884955** ★ — Baby POV from a hospital cot: tiny hand reaches up, a milk bottle floats in mid-air between a doctor and a nurse; nurse: "医生 您快看" (y0.83). An "AI虚构演绎" mark top right. *Lesson:* Give the hero's hands a job in almost every shot, and let the sleeve change to mark age, rank or time.
- **7712804829478882595** ★ — POV holding a broom handle while an ornate ancient sword lifts off its stand toward you over leaf-strewn temple flagstones; disciples in white sweep in the background (f3 *Lesson:* Give the POV hero one mundane prop per scene and let it beat a spectacular threat; foreground small vs background huge.
- **7711320586181446921** ★ — POV on a yacht holding a fishing rod (both hands in frame), an assistant thrusts a contract at the lens: "老板 300亿" (f3); yellow-outlined title "假如你长生不老：" mid-left (y0.61, *Lesson:* In an era-hopping POV film, give each era one long moving take and morph into the next while still moving.
- **7710631925132024730** — Newborn POV looking down at its own belly: a doctor lifts the blanket, nurse and doctor lean in, the baby has an eight-pack; nurse "医生这孩子怎么有八块腹肌" (y0.83). Funny and visua *Lesson:* Open on the hero's own body doing the impossible (look-down POV), with a witness saying it out loud.
- **7698740547137129737** ★ — father leans into the lens grinning and punching toward camera, mother behind holding a pill jar out (frame 4); yellow hook caption 当你是顶级世家的仙二代： (y0.72) and dialogue 放手去打 *Lesson:* Show power as minimum effort: one finger or one raised palm from the POV beats any big VFX attack.
- **7696865267623775528** — POV across an executive desk; a cold woman in a cream suit, arms crossed, skyline windows (f4); yellow title "一分钟速通都市男频：" mid-left (y0.42, h0.09); sub "记住我们只是名义上的夫妻 / 不许碰 *Lesson:* A "speed-run" frame lets you stack 6+ payoffs in 80 s; announce it in the title so the audience expects the jumps.
- **7692751002139296474** — fisheye-ish wide POV through half-open doors into a trading-floor hall; a security man's palm shoves at the lens, sub "这个不能进 / 先生停一下" (f4). Visual conflict (being blocked *Lesson:* Make the first second a physical interaction with the lens (a hand blocking, a hand offered) — it proves POV instantly.
- **7689105825985860270** ★ — Inside the dark Maybach rear cabin, the door swings open onto a bright village yard; the secretary in black bends in: "他们从上午就在这等着了 / 要不要让他们先散？"; then your arm and wristwa *Lesson:* Open 回村 inside the car: dark cabin, door opens onto a crowd that has been waiting, one line from the secretary, one from the hero.
- **7702438472941948169** ★ — POV arm reaching out over a storm sea from a raft; a furred hand grabs your wrist (0-3 s, 0.5 s flicker cuts as waves crash); title in yellow brush font with dark outline *Lesson:* Open with the hero's hand being grabbed and pulled (rescue/handshake) — touch is the fastest POV embodiment.
- **7691333086151755914** ★ — #1 glass doors open on a blue LED trading hall packed with photographers; a foreign staffer walks straight at the lens, palm up: "先生，这里不能进 / Sir, staff only." (bilingual  *Lesson:* Pair the public triumph with a private return; the phone call from home is the hinge between the two halves.
- **7706125293643349224** ★ — frontal medium of a smirking uncle across a battered wooden table in a dim brick room, eyeline straight into lens, sub "你爸穷了一辈子 / 你还能有啥出息" (f4). Then at 4.9 s a POV fist  *Lesson:* Tell a time skip with the same POV hand gesture in old vs new sleeves — no title card needed.
- **7685718799731618505** — POV behind a crowd facing the 金榜 board with 状元 in a red vertical strip (f2) — the board's own lettering ("金榜", "状元") does the title work; at ~4 s a man spins round and ja *Lesson:* Let the in-world sign be the title (a board, a banner) instead of an overlay.
- **7713128151378906368** ★ — Night rooftop in rain, a boss in a wet suit flanked by two bodyguards shoves a contract at the lens: "签了字这8,000万黑锅你替我背". Yellow caption left-mid "假如你能重来一生：" (y0.55, h0.08 *Lesson:* Open a rebirth story with the death in first person (threat to lens, push, fall, white flash) inside 5 s, then wake in a smaller body.
- **7705047210194846579** — POV at a white horse's flank, furry monkey hand in left foreground, two smirking heavenly officials framed in a glowing doorway with clouds behind (f3); sub "哎！俺老孙问你们" th *Lesson:* For a famous character, the hands and sleeves ARE the casting — show them in the first frame.
- **7708364623623343387** — POV holding the red marriage document (frame 2) with the queen soft-focus behind it; big yellow-white hook line 当你穿越为唐僧： at y0.62 (h0.106) and chapter tag top-left 第54-55 *Lesson:* Give the POV hero one costume cue (a sleeve colour) visible in every hands shot so identity reads without a face.
- **7693870274404265947** — POV across a bare wooden table: the fiancée and her mother face the lens, an engagement ring lies alone on the table between them (frame 2); 连县城首付都拿不出来 / 这婚我不结了 / 你这辈子还能翻 *Lesson:* Let one prop on a table state the humiliation (a returned ring) before any line is spoken.
- **7703857336145808703** — POV beside Wukong (his shoulder fur in left foreground) facing heaven's army in a vortex of cloud, a general hovering above (frame 3); yellow hook caption 当你成为大圣的兄弟： (y0. *Lesson:* For a companion story, frame the star beside the POV (shoulder in foreground) not across from it — it reads as "we".
- **7692725280653282560** — POV looking down at rubble in a grim courtyard; your hand grips the shaft of a tattered black-red banner (frame 3), someone sweeping behind sneers "捡的什么破旗". Yellow captio *Lesson:* Introduce each new rival with a large vertical name card beside them, then make them kneel; it turns a list into a power ladder.
- **7710825748923239680** — Wukong in close-up hands a hair into the lens (POV palm open, frame 3): 拿着这毫毛 / 遇到危险叫俺老孙即可嘿嘿. Yellow hook caption 当你成为三大反骨仔的兄弟： at mid-left (y0.48–0.54). Iconic character *Lesson:* Open with a famous character handing an object to the lens — a gift to "you" is both hook and setup.
- **7690588024891034921** — POV palm pressed on a black testing boulder, smirking disciples beside it (frame 2), yellow hook caption 当你入宗当天检测出先天道体： (y0.24 top) — then light cracks through the stone  *Lesson:* Get the first payoff inside 4 s: the POV touches something and it reacts with light.
- **7690145473088294190** — POV with both brocade sleeves extended, palms up, receiving a yellow imperial edict held by an official before a palace hall, old ministers watching on both sides (f4); y *Lesson:* For power scenes, shoot crowds as bowed backs in symmetric lines: scale without face artefacts.
- **7696841640639751282** — #1 inside a private-jet cabin, clouds through oval windows, an assistant in a cream suit faces the lens with a tablet: "埃隆您有三个紧急来电 / 特斯拉 SpaceX 和白宫". Bilingual subtitles. *Lesson:* Put one "look down at your own body" shot early (legs on stairs, feet in a footwell) to lock embodiment before any dialogue.
- **7690960855332097289** — POV standing at the back of a dim hall, officers in long coats lined up either side, a lamplit committee table under a map, low sun through windows (frame 5). Yellow capt *Lesson:* Show rapid promotion by re-using one locked ceremonial composition and changing only the title line; repetition is the escalation.
- **7694251716828466466** — POV hands at a black table slide a folded paper (the marriage contract) forward in front of a woman in red and seated elders (#1); yellow outlined caption mid-left "当你成为天 *Lesson:* Make the hero's status arc visible on the sleeves in frame (grey cotton → purple-gold brocade).
- **7707259379854183695** — POV hands raise a wine bowl at the peach-blossom table, Liu/Guan/Zhang across from you; yellow outlined line "当你参加了桃园结义" mid-left, chapter card top-left "第一回｜桃园四杰结金兰"; Zh *Lesson:* Use a persistent chapter card (第N回｜event) as the time-skip device for episodic POV; viewers track progress without narration.
- **7714659448278486308** — POV across an HR desk at golden hour, interviewer smiling into lens (frame 4); yellow hook line 当你入职了一家"正常"的公司： mid-frame (y0.57, h≈0.10, scare quotes do the joke); dialo *Lesson:* Structure a short as a chain of 5–8 setup/answer micro-payoffs, each ≤10 s, with the first by second 7.
- **7715782813340962099** — Extreme close POV: six clay wine cups clink in the centre, your own dark-nailed hand holding one (frame 0.5 s); yellow brush-font title "假如你成为了平天大圣：" lower-left. At 2-4 s *Lesson:* Give the POV hands one signature object per scene (cup, pearl, ledger, gourd, scroll) so each scene has a physical action, not just talk.
- **7706519846380440847** — Forest, close on 悟空 grinning as the monk's red-sleeved hands hold out a gold-embroidered cap toward him (frame 6). Yellow brush-style caption left-mid "当你穿越成为唐僧：" (y0.54, *Lesson:* For famous stories, flip one known decision per scene and announce the scene with the source's own chapter title.
- **7697633047084109082** — seated POV in a lamp-lit hall; 萧冰 in white in left foreground, the angry 李凡 standing right; yellow title "当你穿越成为反派圣子：" mid-frame (y0.57, h0.09); dialogue sub "萧冰我说了". No  *Lesson:* Give the POV hero one fixed wardrobe tell (cuff, ring) and show it in every hand insert so viewers always know whose eyes these are.
- **7701680295665306931** — Gothic cathedral, a white-and-gold pope lays a sword on your shoulder; your armoured gauntlets fill the bottom corners (frame 4). Yellow caption left-mid "当你成为教廷骑士：" (y0. *Lesson:* A role's armour or sleeves in both lower corners, symmetrical, is the cheapest strong POV anchor; keep it in every frame.
- **7693165980867988755** — POV hand raising a white transformation stick in a crowded Tokyo street, a dark kaiju silhouette looming between towers behind the gawking faces (frame 3.5 s); caption ye *Lesson:* Show a transformation only through the hero's own changing hands/arms and a change of eye height.
- **7691339599347469609** — Black flash-in to the view from a gilded throne high above a hall of hundreds of kneeling disciples in pastel robes, a senior beauty at your right shoulder (frame 6); yel *Lesson:* Throne POV: show the armrests in the lower corners and the hall in perfect symmetry below; height alone says rank.
- **7705755417388911914** — POV in a sunlit doorway; 武松 (tall, muscular) steps in close, low sun flaring behind the eaves (f4); yellow title "当你成为不一样的武大郎：" mid-left (y0.47, h0.10); sub "哥哥晚出早归". The *Lesson:* Use camera height as character information (a "different" 武大郎 sees 武松 at eye level).
- **7694214550446752219** — #1 backstage at an awards show, a heavy man filming on his phone blocks the lens and snaps "挤什么挤 / 后面等着" straight into camera; your aide: "你知道这是谁吗". Classic underestimati *Lesson:* Open with a stranger disrespecting the lens, and flip it within 6 s with one line from an aide.
- **7715356795639696667** — POV walking into a campus job fair; a smiling recruiter holds out a clipboard toward the lens, your hand reaches for it, more recruiters converge from both sides. Yellow  *Lesson:* A "当你是X年的Y" list format works with no plot: one perk per take, each a small 爽点, from the first second.
- **7701604799574686363** — POV across a wooden table; the girlfriend's mother leans in and slides a 彩礼 list toward the lens next to a red envelope (frame 3); subtitle 彩礼再加20万. Instant humiliation,  *Lesson:* Open on a person sliding a humiliating object toward the lens (bill, list, envelope): prop + direct address = instant stake.
- **7714688754728830054** — Handheld POV rushing across a 2001 brokerage hall (red-green ticker boards, counter), hero's voice "快快快 两万块全买英伟达". Title top-left from 0 s, white with the key words in ye *Lesson:* Put the "假如" premise as a two-colour title in the top-left from frame 1, with the number highlighted.
- **7707633314065357990** — #1 locked POV seated across a long boardroom table, four directors face the lens: "董事会全票通过 / 你被免去CEO职务". Humiliation stated as text in second 1; a paper lies on the table *Lesson:* Bookend with the same prop in the same POV hand (access card given up → card reissued) so the reversal reads in one image.
- **7705381187170931337** — Glamorous girlfriend in a red dress in front of a mansion and a Maybach, dangling the Mercedes key at the lens, smiling: "亲爱的就算你没钱 / 我也一样爱你" — then her inner voice "没钱谁跟你 *Lesson:* When the hook is a hidden thought, show it as a contrast within the first two lines and mark inner voice in a different subtitle style.
- **7703544626715682994** — POV in a limo rear seat holding a phone with an incoming call from 妈妈 (frame 3); subtitle 儿子 村里人都等着看你笑话呢. Phone-call hook = instant stakes + one-line setup, no faces need *Lesson:* A phone call in the POV hand is a cheap, strong 3-second hook: name the caller on screen, one line of stakes.
- **7687233007946502062** — POV seated at the back of a classroom; a teacher at the front door calls "名单出来了", the boy in front turns round to you (frame 10 area): "你进了 / 公示名单里有你". No title card, no  *Lesson:* Quiet realism can work, but put the decisive line ("你进了") inside the first 2 s and add one visual cue to read it without sound.
