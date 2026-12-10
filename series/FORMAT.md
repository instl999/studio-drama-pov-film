# Series format

One presentation, any topic. This file is the craft spec: what the finished film looks and sounds like, how a shot is written, and how a clip is judged. `AGENTS.md` at the top of the repository is the operating manual and says what to run; `FILM.md` describes the film file.

**In this document "I", "me" and "my" mean the protagonist, 我: the person behind the camera.** The viewer sees through his eyes and never sees him.

**The aim:** a first-person short film in which ordinary people talk at the camera and small white lines of text understate what is happening. The topic changes from film to film; the presentation does not.

## 1. What is fixed and what a film supplies

| Fixed for every film | Supplied by the film |
|---|---|
| First-person camera; I am never seen, only my hands | The script, followed scene by scene at whatever length it needs |
| Full-frame vertical 9:16, 1080×1920, no bars | The premise: one or two short lines for the top of the frame |
| Shots of 5 seconds or more, about 10 on average, camera always moving (section 3) | The date line of each scene ("买入第一天", "2007年　买入第约2555天") |
| The text layers and where each sits (section 4) | The people, with one garment each that never changes |
| No voiceover and no music; narration is text only (section 5) | The places |
| One film file and one runner; shot list signed off before anything is generated; two covers (section 8) | A style sentence for the era and place; how my hands and cuffs look in each era |

The table above is the vertical form the series began with. **Every new film is now landscape**, as in section 1a. A vertical film (`"aspect": "9:16"`, and every film.json without the key) keeps everything in sections 2 to 5 unchanged.

## 1a. Landscape (16:9): the form of every new film

Learned from 60 reference shorts, frame by frame (`series/REFS.md`, 2026-12-06). All 42 first-person references are landscape, have a music bed, and put a visible payoff on screen within 15 s. `film.py intake` writes `"aspect": "16:9"` for every new film. A series locks `aspect` for all its episodes. Where these rules and sections 2 to 5 disagree, a 16:9 film follows these. **`check`** marks the rules that `film.py check` enforces. The rules bind a 16:9 film until it is `accepted`.

**Format and finish**
- 16:9, 1920×1080. Clips, place images and the preview are all landscape. The prompt's format line reads `横屏16:9画面`.
- Finish `720p_up` is the default. Takes are made at 720p, and every take that passes its look-through is upscaled to 1080p by Jimeng (`film.py upscale`). The final cut uses the upscaled takes.

**Story structure** (also in `DEVELOP.md`)
- **A payoff by 15 s, then one at least every 20 s** (`check`). Mark each shot where something visibly turns with `"payoff": "<what turns>"`, for example a crowd bowing, a contract signed or a car arriving.
- The viewer knows who I am and what is at stake inside 6 s. The public win comes early and the private return (a parent, an old friend) later. The ending calls back to the opening.
- **60 to 110 s in all** (`check`), aiming at 75 to 90. That is the cut's length: the edit then trims the silence around every line, so a plan near 60 s comes out under it. `check` fails a plan whose unmarked silent end stages alone take it under 60, and otherwise says how much it is sure to trim.

**Shots and pace**
- **Shots of 4 to 15 s** (`check`), about 6 to 9 on average. **At least three shots start in the first 15 s** (`check`), and inserts of a hand or prop may be short.
- Inside a scene, cut hard. A scene that changes the date line comes in on a **0.5 s dissolve**. A scene sets this itself with `"into"`: `"cut"`, `"dissolve"`, or `"match"`. A match is a hard cut on a matching object or gesture, so write the match into the end of one shot and the start of the next.
- **Dead air is cut.** The edit keeps 0.4 s of picture before the first word and after the last word of each shot (0.9 s where a dissolve overlaps). A shot whose first or last stage has no words is silent action: that end keeps 1.5 s, all of it when the stage is marked `"silent": "hook"` or `"payoff"`. `"hold": "head" | "tail" | "both"` keeps an end whole on purpose. **The film's first shot keeps its head** (it is the hook; film C's opening, the broken glass before the first line, was cut to 0.4 s and two of six blind judges said the plate is never shown); `"hold": "none"` lets it be trimmed. `film.py check` warns on any other shot that opens a scene on a first stage of more than 1.5 s with no line, no mark and no `"hold"`.

**Hands at work** (`check`)
- In every first-person shot my hands do something in at least one stage: take, give, press, sign, a handshake, being touched. A shot with idle hands says why in `"hands_none"`.
- Every scene has at least one physical interaction with a person, such as a handshake, something handed over or a hand on my shoulder. A scene without one says why in `"interaction_none"`.
- The words `check` reads as an interaction (`film.py` `TOUCH`): 握手 握住 接过 接住 递给 递过 递到 交到 交给 交还 还给 塞进 塞到 塞给 拍了拍 拍拍 拍在 扶住 扶起 搀 拉住 拉起 牵 搭在 搭上 碰了碰 碰到 抱住 按住 攥住 擦去 擦掉 戴上 披上; and something put into someone's arms or hand: 推/塞/放/递/交/搁 + 进/到/在/给 + …怀里/怀中/手里/手中/手心/掌心/手上 (把羊皮袄推进主人公怀里), or 往…怀里/手里 + 推/塞/放/递 (往他手里一塞). Bare 推进 is not one: it is the camera's push-in.

**The first-person lock.** Every first-person prompt carries `check_shots.POV_LOCK` as fixed text, so it does not count toward the floor. It says:
- everyone who speaks to me looks into the lens;
- my face, profile, back, back of the head and full body never appear, and nor do over-the-shoulder, third-person follow, selfie or aerial views;
- a camera move is me walking, and a turn is my head turning;
- numbers are spoken, never shown on a screen or paper.

**Look.** Warm and cinematic: low sun, backlight, a little flare at a payoff, clean detail, a natural slightly wide lens (`film.WARM_LOOK`, which intake writes as the `warm` style). Cold light is a short accent for a hard moment, not the base. Era looks stay in each film's `styles`.

**Staging power and crowds**
- Symmetric rows of people seen from behind or bowing.
- A crowd parting as I walk.
- Phones and cameras turned on the lens.
- Backlit masses in which no face needs to hold up close.
- Crowd faces kept at mid-distance.
- The person with the stakes is close, chest-up, talking into the lens. The numbers are in what they say.

**Text on screen**: locked in `text-styles.json`, `"wide"`, and checked by `text_lock.py` like the vertical layers.

| Layer | Carries | Where and when | Look |
|---|---|---|---|
| Notice | "AI 生成 · 虚构剧情" | Top right corner, the whole film | Small sans, 22 px |
| Premise | One or two second-person lines: "假如你…：", "当你…：" | **Left**, from x=96, top at y=520. **The first 3 seconds only** | Bold sans, 76 px, **yellow** #FFD83A, dark outline |
| Date line | A short time caption: "三年后", "1998年" | Under the premise, then alone where the premise was; 3 s each | Bold sans, 56 px, the same yellow |
| Subtitles | Every spoken line, one at a time; a line over 16 characters in parts | Centred on y=928, **no strip** | Bold white sans, 54 px, thin dark outline, soft shadow |
| Narration | **Off.** `"narration_lines": true` turns the text-only lines back on, in the subtitle look | | |

**Sound**
- **A music bed, on by default.** One track per stretch of the film comes from the owner's mood-tagged library ([`instl999/studio-drama-audio-library`](https://github.com/instl999/studio-drama-audio-library); set `FILM_MUSIC_DIR` to its clone). Each stretch names a mood in `"music": {"stretches": [{"from": "S01", "mood": "tense"}, {"from": "S06", "mood": "triumphant"}]}`.
- The bed sits 14 LU under the voices. It is ducked a further 10 dB under every line and comes up 4 dB under payoff shots, but never under a line: a line in a payoff shot is ducked 14 dB, so it nets the same 10 (film C: a soft one-word line in a payoff shot was stepped on). Stretches crossfade over 1 s. `"music": false` turns the bed off. The clips themselves are still generated without music.
- **Every cut is also written without the bed**, as `<name>.nomusic.mp4`, at the same loudness.
- **Mixed to −16 LUFS.**
- **The sound is measured, not judged by ear.** Compose writes `<name>.sound.json` and `check` reports it (`check`):
  - the loudness of both cuts is within ±1 LU of the target;
  - the bed is audible for at least 80% of the film when music is on;
  - the bed sits at least 10 dB under every line, so no line is stepped on.

**Judging.** `film.py sheet PROJECT` writes a shot sheet and transcript of the cut, in the same form as the reference study's. A blind reviewer compares it with a reference's, labelled X and Y.

## 2. Story

### The script is the owner's

The script is followed exactly: which scenes exist, their order, who says what, each line as written. Nothing is dropped, reordered, compressed or replaced, and no twist is added. `film.py check` compares every spoken line with the script.

- **The one exception is a real public figure's name.** It never goes into the film file, a prompt or a subtitle. Replace it with a description ("那个做聊天软件的") and list the change on the decision sheet for the owner.
- **Narration lines are additions**, not script: short status lines in the style below. They are listed on the decision sheet so the owner can cut them.
- Punctuation is the only thing touched in a line: exclamation marks and ellipses are dropped in subtitles, and a long line is shown in parts.

### How a scene runs

1. **The date line changes** when the time has moved on.
2. **A status line may open it**, text only: what I have come to do. "来买股票了.."
3. **Hands first, then the face.** The shot opens on my hands or what I am holding, then lifts to whoever is there.
4. **They talk at me.** I answer in a word or two, or not at all, exactly as the script has it.
5. **Someone's action ends it.** They walk out, take something away, hand something over. That action is the cut.
6. **An outcome line may close it**, text only. "女朋友走了.."

### The hook

The first three seconds: my hand does the thing that cannot be undone and someone is already reacting to it. The premise is on screen from the first frame.

**A cold open never replays.** A film may open on a moment taken out of order, but that footage does not come back later in the cut: a replay reads as the video restarting, and it shows any drift in a face twice (DEVELOP.md section 6, "A cold open never replays"). `film.py check` refuses two shots that play the same take (`take`), and `script-check` refuses an exchange of two lines heard in two scenes.

### Something new to look at, on the payoff clock

A visible payoff by 15 s, then at least every 20 s (`film.py check`, the 16:9 rule; section 1a). This used to read "something new every 9 to 12 seconds", which nothing checked and which would have failed film C: its longest gap between payoffs was 16 s (13 to 29 s), and it won "keep watching" in all six blind runs (2026-12-09). Between payoffs, a new place, person or thing to look at still helps. A shot that runs 15 seconds needs a second thing to look at inside it: a prop changing hands, someone in the background, a turn to another part of the room.

### Echoes

Where the script allows it, a line or gesture from someone's exit is answered when they return, and one object is carried through. In the first film the passbook slapped down in the first second is the thing the whole story hangs on; the friend who walks away along the river later bends over my chair with a glass.

## 3. Picture

### How a shot is built

1. **First person, always.** The lens is my eyes. Only my hands and forearms are ever seen. No image is made of my face.
2. **Three planes.** Foreground: my hands, entering from the bottom edge, holding or touching the thing that matters. Middle: the person. Background: the room, with a bright opening (a window, a doorway, the end of a corridor).
3. **People come in by turning or leaning toward the lens and leave by walking away.**
4. **One take, several actions.** A shot is one continuous take with three to five timed stages written into it, then a hard cut.
5. **Cuts are caused by something in the frame**: a door closing, an object handed over, a look down, my own turn or sitting down. No decorative transitions.
6. **Chest-up while someone speaks.** The video model only syncs a mouth reliably from the chest up. Wide to arrive and to leave.
7. **Keep the speaker on the centre line.** Two people share a frame in depth, not side by side at the same distance.
8. **A face stays about 1 m from the lens, and the eye is a standard lens.** Closer than that, a face bulges whatever the lens, and the wide view made every face near the lens bulge too: in the 2026-12-06 blind review, five of six reviewers marked a test film down on "visuals" for it ("action-cam distortion" against the reference's natural lens). A 16:9 film's prompt therefore says the eye sees like a standard lens of about 50 mm, not a wide one, and the default warm look says the same. `film.py check` refuses a shot not yet made that puts a person closer than 0.9 m (离镜头约八十公分, 离镜头不到一米, 脸离镜头很近); an object held close is an insert and is not counted. To come close, lean in to about 1 m and let the person grow in the frame; a vertical film keeps its old wording.
9. **No more than two hands touch at once.** A clasp of three or four hands (his two hands closing round my fist on the ruler) came out as one fused knot in every take, and all three reviewers of the finished test film named it the worst hand in it. Stage the moment as one hand over one fist, framed so the fingers separate: his right hand over my fist, his left hand let go or out of frame. `film.py check` refuses a shot not yet made that writes more than two hands touching in one clause (mine and someone else's: 双手, 两只手, 左手 and 右手 against 包住, 握住, 盖在, 托着…); a hand written as letting go (左手松开) is not counted.
10. **What the hands wear is written, and a change is a stage line.** Say in each era's `hands` whether there are gloves, a watch, a ring, a bandage. If nothing is said, the model adds what the work suggests: a work glove appeared on one hand in two 2006 shots of the test film and was gone in the next two, the same afternoon. A glove taken off, a watch put on, a sleeve rolled up happens in a stage, in the shot where it happens (主人公的右手把手套摘下来，塞进裤兜), and every later shot of the era says the new state. Every shot that shows my hands says what my sleeve is in its own words (`hands_note`: 主人公的袖口是素黑色粗布长衫的宽袖): the era block alone did not hold it in film B of the 2026-12-06 test, where S07–S10 came out with a bare forearm and a cream sleeve. `film.py check` refuses a shot not yet made that leaves it out, and the look-through checklist asks for the sleeve on the three large frames.
11. **A hand that touches a person is named, and its arm is in frame.** Every grip or touch says whose hand it is (她的左手, {{执法长老}}的右手, not 另一只手) and writes that person's arm into the frame in the same stage (她的左小臂从画面左边伸进来，整条小臂在画面里). In film B of the 2026-12-06 test the girl's "other hand" gripped my cuff with her arm out of frame, and it came out as a third hand, in S13 and again in S14, which chained from it; two of three blind judges named it. My own hands need no arm written: the camera is my arm. `film.py check` refuses a shot not yet made whose `must` or stage has a hand touching a person without a named owner, or with the owner's arm not written into the frame. If the arm can't be in the frame, don't stage the touch. The words it reads as a grip (`GRIP`): 攥住 攥着 抓住 抓着 拉住 拉着 拽住 拽着 握住 握着 扶住 按住 按在 牵住 牵着 搭在 拍了拍 拍在 碰到 碰了碰 覆在 盖在 捏住, followed by a person's sleeve, hand, wrist, arm, shoulder, clothes, collar or back. The hand is the last owner the sentence names before the grip. Something on its owner's own body is not a touch (钥匙躺在他的掌心里，红绳搭在他的手腕上).

### Dead air

A stage with no line is held short. Film B of the 2026-12-06 blind test opened almost every shot on a silent stage (a walk, a run, a rise, a thrust), so about 25 s of its 84.5 s had no line and it ran at 96 spoken characters a minute. All three blind judges gave it shot design, visuals and immersion, and all three gave "keep watching" to the reference, on the silences alone.

- **A stage with no line runs 1.5 s at most.** Write the walk-up as a step, the rise as a rise; let the line start in the stage that has the action. The exceptions are the hook and the payoff: mark that stage `"silent": "hook"` or `"silent": "payoff"`.
- **Stages with no line are at most 15% of the planned runtime**, marked ones included.
- **The plan is held to 132 spoken characters a minute** (DEVELOP.md §6). When the lines are too few for it, shorten the silent action until it holds; never pad a line in, and never stretch a line to fill a shot.
- `film.py check` refuses the first two in a shot not yet made and notes the third (in a film already part made, the share binds on the shots still to make, and the whole film's share is a note) with the seconds to cut, before any credit is spent. In the edit an unmarked silent first or last stage keeps only 1.5 s before the first word or after the last.

### Shown, not told

When a line announces the story's turn event (a bell, thunder, a summons, a death), the picture shows it happen. In film B of the 2026-12-06 test the elder said 天钟……九响 while the bell had one clause of a 1 s stage that also lifted the camera; it never read on screen, and all three blind judges of the final cut named it as their one change.

- **Give the event 2 s or more of picture with no line over it**, in a stage of its own, or in an **insert** cut in over the line (`"over"` in FILM.md): the insert's picture replaces part of the host shot while the host's sound and line run on, so showing the event costs no runtime and no density.
- **The object at rest is not the event.** The bell in the background of a wide is scenery; the bell swinging is the event.
- If the event stays off screen by design, say so and why in `"offscreen"`.
- `film.py check` warns, before any spend, when a line names a turn event (`TURN_EVENTS` in film.py) and no stage of 2 s or more without a line pictures it happening.

### The climax in one readable shot

The beat the story turns on plays as one continuous shot of 2 s or more that the viewer can read, not as fragments. In film B of the 2026-12-06 test the lamp stopping the blade was cut into three pieces of under a second each (#7–#9, 2.5 s in all), and every blind judge of the last round named it as their first note: they could not tell what happened.

- **Mark the climax shot** with `"climax"`, one line saying the beat, and give the beat a stage of its own of 2 s or more (mark it `"climax": true` if it is not the shot's longest stage).
- **Cut around it, not through it.** A `cut` on the climax shot keeps the beat's stretch of the take whole in one piece, and keeps every piece 1 s or longer.
- `film.py check` warns on each of these at plan time, and notes a film with payoffs but no climax marked.

### The turn stays on screen

The moment the story flips (the reveal, the reversal) stays in view long enough to read. In film C of the 2026-12-07 test the call that turns the story got a 1 s stage and then a cut. In the 60 references the time from the turn to the next cut runs a median 4.5 s, p25 1.9 s; they talk straight through the turn (a median 0.5 s before the next line), so what they hold is the picture, not a silence. (Measured on 59 turns marked by two blind agents in the reference films; the working files are on the machine that made the study, not in this repository.)

- **Mark the turn shot** with `"turn"`, one line saying what flips, and `"turn": true` on its stage if it is not the shot's first. A film has one turn; it can be the climax shot or come before it.
- **Keep 2 s or more from the turn's stage to the shot's end** as the edit plays it: up to a `cut`'s out-point, and with a silent last stage trimmed to 1.5 s unless it is marked `"silent": "payoff"` or the shot says `"hold"`.
- `film.py check` stops on a plan with no shot marked `"turn"`, and on a turn under 2 s in a shot not yet made (a made take is warned).

### Something new in every shot's framing

Three shots in a row that settle on the same size class (close, medium, wide) and the same angle (level, down, up) read as one shot. Film B's #4–#9 (the crowd, the swordsman centred, my fist and the lamp lower right, all level and medium) did. Change the size or the angle of one in the middle: an insert close on the prop, a wide from the step above. `film.py check` warns at plan time, reading the framing from each shot's `ending`, else the last size and angle word of its `camera`; it notes a shot that names neither, which it cannot see. The words it reads:

| class | words | what it frames |
|---|---|---|
| close | 特写, 大特写 | one face, one hand, or one object fills the frame |
| medium | 近景, 中近景, 中景, 胸口以上, 腰部以上, 肩膀以上, 半身 | a person from the waist or chest up, with what is within reach; 近景 (chest up) counts as medium, not close |
| wide | 全景, 远景, 全身 | whole bodies and the room around them |
| down | 俯视, 俯看, 俯拍, 往下看, 向下看 | looking down (略带俯视 counts) |
| up | 仰视, 仰拍, 仰望, 往上看 | looking up |
| level | 平视 | eye level |

### A line heard twice

When a line is said live and also carried by a phone or a speaker in the room (film C, S08: my 「到了。一号桌，正倒酒呢。」 in the room and in 主管's phone at her ear), the video model gives the voice to a mouth it can see. So:

- **The speaker is off screen.** In first person that is me; anyone else who says it is not in the shot's `people`.
- **The stage says the listener's lips stay closed and still for the whole line** (主管的嘴唇一直闭着不动), so nobody on screen mouths it.
- Name it in the shot: `"heard_through": {"一号桌，正倒酒呢。": "主管贴在耳边的手机"}`. `check` stops on a relayed line not named there, on a speaker in `people`, and on a stage that leaves the listener's lips free; the look-through checklist asks that no mouth moves on it. The speech check counts the echo as the same line, not extra speech.

### Shot length and camera movement

Every shot runs 5 seconds or longer, about 10 on average, and the camera moves far more than it rests.

- **A scene is one to four shots in a vertical film; in 16:9, as many as the shot lengths need** (4 to 15 s each, 6 to 9 on average, so a 76 s scene is about 10: film C). Cut on something I do or on a jump in time, never in the middle of someone's line.
- **Open a scene moving**: walking up to the counter, down a corridor, out of a door, along a river.
- **The head goes to whoever speaks**, and tilts with them when they stand, sit or come down a step.
- **Lean in while being talked at**; pull back when a crowd closes in.
- **Glance away mid-line** at the thing that matters (the glass in his hand, the car key in mine) and come back.
- **Follow exits**: watch them go, then take a step after them or turn to what is left.
- **Never a locked-off frame.** Even a held look has a slow drift.

`film.py check` refuses a shot that is not a whole number of seconds from 5 to 30 (4 to 15 in a 16:9 film, section 1a) and prints the shortest, the longest and the average.

### Light and height

- **Light says whose side someone is on.** A person against me stands in front of the light, half in silhouette. A person with me is lit softly from the front or side.
- **While I am losing, they stand over me. Once I have won, I stand and they bend or sit.**
- **One light source per place**, described the same way in every shot there.

### Look

- **Cold base, warm where life is.** A desaturated blue-grey base in the hard years; warm colour for what is alive or wanted, and for the scenes where things have come good.
- **Worn, specific surfaces** and two or three period objects in every shot.
- **The background is alive**: other people getting on with their own business, none of them looking at the lens.
- **No readable text inside the picture.** Signs, screens and papers are described as blank, as dots of light, or as plain colour; the model garbles anything longer than a few characters. No brand names or logos: describe the plain object ("a black saloon car of the period with no badge").
- **One garment per person never changes**, so they are the same person decades apart.
- **My hands age and dress with the story.** Cuff, wrist and what I hold change with the era: a frayed cotton cuff in 2001, a shirt cuff and a steel watch in 2018. The viewer reads how I am doing from my sleeve.

## 4. Text on screen

**These layers are locked for the whole series.** Their exact values (font, size, colour, outline, position, timing) are in `series/text-styles.json`, taken from the first finished film and checked against its frames; `series/text-styles.jpg` shows each one in place. `film.py check` fails if the composer drifts from them (`series/tools/tests/text_lock.py`, add `--render` to measure a drawn frame) or if a film tries to change the title timings. Change them only on the owner's word, for every film at once.

All text is white and centred, set in a bold serif (Songti SC Black). Nothing goes above y=150 or below y=1500 on the 1080×1920 frame; a phone app draws its own buttons there. `series/tools/compose_episode.py` draws all of it; nothing is ever written into a video prompt. Stills of the finished look are in `examples/nvidia-2001/stills/`.

| Layer | Carries | Where and when | Look |
|---|---|---|---|
| Notice | "AI 生成 · 虚构剧情" (for money topics add "· 不构成投资建议") | Top right corner, for the whole film | Small sans, 22 px |
| Premise | The film's one or two title lines | Top, from y=205. **The first 7 seconds only** | Bold serif, 84 px, dark outline |
| Date line | The date or day count of the scene | The first one sits under the premise and leaves with it. Each later one comes up alone at y=215 when it changes, with a soft click, and leaves after 4 seconds | Bold serif, 64 px, dark outline |
| Subtitles | Every spoken line, one at a time. No punctuation except a question mark where the words alone would not read as a question. A line over 10 characters is shown in parts | Low-centre: a full-width black strip 124 px high centred on y=1320, gone when nobody speaks | Bold white serif, 84 px, no outline |
| Narration | Status and outcome lines, text only | The same strip and look as a subtitle, while nobody is speaking | Bold white serif, 84 px |

Nothing stays on screen for the whole film except the notice.

## 5. Words and sound

### Narration

- **A narration line is a status line ending in two dots, two to seven characters**: "来买股票了..", "兄弟回来了..".
- **One size smaller than what happened.** Bought my father a luxury car: "给我爸买了辆车..". Met the ex outside the mall: "碰见个熟人..".
- **Keep one only where it earns its place**: a joke or an understatement the picture does not give by itself. A line that only says what is on screen goes. In the first film nine of eighteen drafted lines stayed.
- **A loss and its return use the same words turned round**: "兄弟也走了.." comes back as "兄弟回来了..".
- Narration is never spoken.

### Voices

- **No voiceover.** Nobody is heard who is not in the scene.
- **The script's lines are spoken, by the video model inside the clip**: other people with their lips in sync, me as a voice from behind the lens. Nothing is recorded or dubbed afterwards.
- **My voice is described the same way in every prompt**: `三十岁男声，低平，慢，像自言自语`. On the first film it held between 85 and 105 Hz across all scenes from that description alone; `film.py qc` measures it and names any shot that stands out.
- **Each other person has one voice description of twenty characters or fewer**, reused word for word.
- Everyday Mandarin unless the film is set somewhere that calls for something else.

### Sound

- **No music** in a vertical film. Clips are generated with music excluded, and none is added in the edit; the owner adds their own afterwards if they want it. A 16:9 film has a bed laid in the edit (section 1a).
- **One continuous room sound per place**, worded identically in every shot of that place, plus sounds tied to things seen happening: a door, a bowl, a palm on a counter.
- **Sound added in the edit**: a soft click when the date line changes (`scoreboard-click.mp3`), and at most a hit under the opening action if the clip's own sound is weak. Effects are your own files in `series/sfx/`; a missing file is skipped with a note.
- The finished mix is lifted to about −15 LUFS.

## 6. Truth and safety rules

- **No real public figure's name or likeness** in the film file, prompts, subtitles or covers.
- **Every film carries the AI-generated notice.** The platform's own AI mark is never cropped or covered.
- **A number shown on screen has a source**, in `"facts"` in film.json (figure as shown → where it comes from). `film.py check` fails a money figure, price, multiple or percentage in a title line, date line or narration line without one. A story's own running tally is sourced by how it is worked out; a real historical price by a dated source. A number a character says as a boast is dialogue, not a fact.
- **Brands and logos are generic in the picture.** A brand a character names in a scripted line is said as written.
- **Follow the platform's content review.** When a generation is refused, change how the beat is staged; do not hunt for wording that slips past the filter.
- **Reference videos you study are style references only**: never feed someone else's footage or a real person's face to the generator.

## 7. The owner decides, the agent proposes

The owner's script, the owner's money and the owner's sign-off are not the agent's to change. Everything else is craft and is the agent's job: where the camera goes, how a line is staged, which narration lines to propose, which take to keep. Make the call, write down what you chose and why in one line, and carry on.

## 8. Making a film

The aim: a rough script goes in and a finished video comes out, with two stops for the owner. Work is done with the `jimeng-novel` command, through `film.py`. The `jimeng-drama` skill installed with it is general short-drama advice (vertical, many episodes); what this series takes from its references is already written into this file, so nothing up to Stop 1 needs it, and where the two disagree this file wins. `dreamina-canvas` is also installed but is not used for this series: clips made outside `jimeng-novel` do not land on the project's canvas or in its price quotes.

### One file, one runner

- **`PROJECT/film.json` is the only place the film is written down**: the title lines, the notice, the styles, my hands by era, every person and place, and every scene and shot with its length, stages, lines and narration. The shot file (`shots/E01.md`), the line files, the image prompts and the edit plan are all generated from it. Edit `film.json`, never the generated files. (Before this, a shot's length lived in three files and drifted.) Every key is described in `series/FILM.md`.
- **`python3 series/tools/film.py <command> PROJECT` runs every step.** Tries, credits and verdicts are kept in `PROJECT/.film/state.json`, so a restart or a dropped connection loses nothing. `film.py status PROJECT` shows where every shot stands.

| Step | Command | What it does |
|---|---|---|
| 0 | `doctor` | Checks the machine: ffmpeg, fonts, `jimeng-novel`, login |
| 0a | `develop`, `script-check` | Only when the owner has an idea and no script: from the idea to an approved script (`series/DEVELOP.md`), with its own stop for the owner's yes |
| 1 | `intake SCRIPT PROJECT` | Splits the rough script (`.txt`, `.md` or `.docx`) into scenes and spoken lines (each scene starts 画面一：, 画面二： …). Writes a `film.json` skeleton and `DECISIONS.md`: lines whose speaker had to be guessed, brands, beats the platform may block, numbers and years, and the three finishes priced from the script's length |
| 2 | by hand | Read the script. Settle the marked lines, fill in the decision sheet (real names and what replaces them, the narration lines proposed, finish, credit cap) and write the film into `film.json`, shots in the two-layer form below |
| 3 | `check` | Validates `film.json`, writes the shot file and runs the gate: 3,000 characters of own writing a shot, stages add up, references exist, quoted words equal the lines. Also: every line of the script is in its scene's shots as written (`line_changes` lists the ones reworded on purpose), and a place still to be drawn has 3,000 characters of description |
| 4 | `budget` | What each finish costs against the cap, before anything is spent |
| | **Stop 1** | The written shot list goes to the owner for review: the decision sheet, `shots/E01.md` and the `cast/` prompt files of the images to be made. **Nothing is generated until they sign off** |
| 4a | `approve "their words"` | Records the sign-off. Without it `images --run`, `draft --run` and `preview` refuse. It is only ever run with words the owner actually said in reply to the shot list |
| 5 | `images --run` | Makes the images still missing. A place's first image is the upright view from where I stand |
| 6 | `preview` | Optional and free: a paper animatic from the place images with every title, date line, subtitle and narration line at its real time, to check length and reading speed. |
| 7 | `draft --run` | Generates the shots scene by scene. A later shot of a scene takes the earlier one's last frame. A chained shot does not open on a held picture: in film C (2026-12-09) all nine chained takes moved from their first frame. The edit's head trim does not guarantee it (it keeps 0.4 s before the first word, so S07's cut kept all but 0.04 s of its start); the model's own motion does. Each clip is checked as it lands (step 8). Stops at the cap; a shot gets three tries, then waits for a person |
| 8 | `qc`, then `review S05 pass` or `review S05 fail "why"` | Machine checks: length, every line spoken and nothing extra (speech recognition), the pitch of my voice against the other shots. Then a frame sheet and a checklist per shot in `.film/qc/`, looked through by eye against section 9 and the shot's own must and must-not lists. A failed shot: change only the layer that failed in `film.json`, then `draft --only S05 --run` |
| 9 | `compose` | Builds the edit plan and the cue file and renders `out/E01.draft.mp4` |
| | **Stop 2** | The owner watches the cut |
| 10 | `compose --final`, `cover` | Once the owner says the cut is clean, set `"accepted": true` in `film.json`. The finished film is `out/E01.mp4`; `cover` writes the two covers |

Without `--run`, `images` and `draft` only list what they would make and what it would cost.

What the sign-off covers: the shots in their order, each with its length, its lines and narration and its full prompt; the title and date lines; the prompt of every image still to be made. After it, a shot that has already had a take may be redone with changed wording or length (a fix to a failed take, reported afterwards). Everything else needs a new sign-off: a shot added, removed or moved, changed lines or narration, a changed title or date line, a rewritten shot that has not had a take yet, a new or changed image prompt.

### Finish

**The default for a new film is `720p_up`: 720p clips, and each take that passes its look-through upscaled to 1080p.** A film.json with no `"finish"` is made at `720p` and enlarged to the canvas in the edit. `"finish"` in `film.json` chooses the route:

| `finish` | Route | Credits a second |
|---|---|---|
| `720p` (a film.json with no `"finish"`) | `Seedance_2.5` at 720p, every shot generated straight at 720p; no 480p pass first, because a 720p clip is a fresh take whatever was drafted before | 20 |
| `sample` | `Seedance_2.5_draft` at 480p, enlarged in the edit. The first film was finished this way | 9 (14 with a reference video) |
| `1080p` | 480p drafts, then `jimeng-novel node finalize` on each approved draft. The export inherits the draft exactly and costs as much as generating 1080p directly. The runner prices this route but does not run the export; it is done by hand, within 7 days of the draft | 9 + 64 |
| `720p_up` (new films) | `Seedance_2.5` at 720p, as `720p`; once a shot has passed its look-through, `film.py upscale` enlarges that take to 1080p with Jimeng's fast upscaler and `compose --final` uses the 1080p takes. Failed takes are never upscaled. 1920×1080 is exactly the 16:9 canvas | 20, plus about 1 once per passed shot |
| `sample_up` | `Seedance_2.5_draft` at 480p; once a shot has passed its look-through, `film.py upscale` enlarges that take to 1080p with Jimeng's fast upscaler (`jimeng-novel upscale --to 1080p --mode fast`), and `compose --final` uses the 1080p takes. Failed takes are never upscaled. Used for a whole 16:9 film outside this series (2026-11-23), not yet on a film of this series: the draft model is lighter than the full one, so compare one shot against 720p on a pilot before choosing it for a run | 9, plus about 1 once per passed shot |

Images are 4 credits each (Seedream 5.5). `budget` adds 55% for re-rolls (`reroll_rate`, what `intake` writes; the example's 30% is the older rate). `"budget"` in `film.json` is the cap in credits; with no cap set, nothing is generated. Always price the whole job first: on the first film the 1080p export was quoted only after the drafts were made, and turned out to cost five times the drafts.

The full model takes an audio reference. If `lead_voice_sample` is set in `film.json`, every 720p shot in which I speak takes it as a reference for my voice. It is off unless set, and not yet tried on a real shot: on the first film my voice held steady across all scenes from its written description alone, so add the recording only if the pitch check shows drift.

### Two engines

A film is made with one of two engines, named in `film.json` as `"engine"`. Images, checks, the edit and the covers are the same for both; only the clips come from different places.

| | `jimeng` (default) | `h3` |
|---|---|---|
| Model | Seedance 2.5, through `jimeng-novel` | MiniMax H3 (open weights, released 2026-08-03), reference-to-video, in ComfyUI: autodl.art app 252, workflow U22 |
| Where it runs | Jimeng's service | A GPU rented by the minute on AutoDL Art (autodl.art), started and given back by the runner |
| Paid in | Credits: 20 a second at 720p, 200 for a 10-second clip | Yuan of GPU time: about 0.45 for a 10-second clip with U22 (PRO6000-96G at 8.36 an hour, 2026-11-13) |
| Prompt | Chinese, the drama skill's form, up to 15,000 characters | English, MiniMax's six-part form; its guide puts the description at 350 to 500 words |
| Clip | 4 to 30 s, 720p | 5 to 15 s, 832×1440 at 24 fps (U22), picture and sound in one pass |
| Floor per shot | 3,000 characters | **8,000**, hard rule |
| Tools | `film.py` | `film.py` with `h3.py` (prompt and gate), `comfy.py` (the workflow), `autodl.py` (the GPU) |

**How the 8,000 is counted.** Per shot, like the 3,000: the shot's Chinese layer (place block, setup, stages, ending, notes, must and must-not lists) plus its H3 summary and body, a Chinese character counting one and an English word one. The Chinese layer is the shooting script and storyboard; the H3 prompt is written from it. The model itself is given only the H3 prompt: MiniMax trained it on descriptions of 350 to 500 English words, so the extra depth goes into the planning the prompt is distilled from, into the look-through checklist, and into fixing a failed take, not into a longer model prompt.

**The GPU.** `autodl.py` holds at most one instance. It is never created without an hourly price and a cap in yuan (`h3.budget_yuan`). A watchdog process on your machine gives it back (power off, then release, so nothing keeps billing) after 15 idle minutes or at the cap, even if the runner has died; `film.py draft --run` gives it back itself when the batch ends unless `--keep` is passed. Every rental is a line in `~/.config/jimeng-series/autodl.ledger.jsonl`. The token is in `~/.config/jimeng-series/autodl.token` (mode 600), outside every project, and is sent only to autodl.art. `python3 series/tools/autodl.py status` shows what is held; `autodl.py down` gives it back now.

**What the H3 prompt looks like** is in `series/FILM.md`, "The H3 engine". The essentials, from MiniMax's own guides (read 2026-11-13): six parts in English (`subject_definitions`, `summary`, `retention_analysis`, `detailed_description`, `overall_soundscape`, `non_diegetic_music`); people and places are `<Subject N>` tied to `<Picture N>`; spoken lines stay in Chinese inside `<d>[Chinese] ...</d>` with speaker ids `(S1)`, `(S2)`; no negative prompt, so say what should be there; `N/A` for music.

**Licence.** H3's weights are under MiniMax's community licence. Comfy's documentation says commercial use of clips generated on your own or rented hardware needs a commercial licence from MiniMax (sold through Comfy). The licence text itself was not reviewed when this was written. Check it before publishing an H3-made film for money.

**Rehearsal.** `python3 series/tools/tests/rehearse_h3.py` runs the whole H3 path against local stand-ins for both services: the gates, the rental, the workflow, the download, the trim, the give-back. It rents nothing. Run it after changing any of the four tools.

### The default H3 setup: app 252, workflow U22

The H3 engine rents **autodl.art app 252, "MINIMAX-H3提速500高画质"** (application id `spcwDDc6XW`) and runs its saved workflow **U22, "MiniMaxH3 多参考生视频 优化版"** (by YZ金鱼). The app ships three files numbered U22; the runner uses `U22-MiniMaxH3-多参考生视频-优化版-YZ金鱼.json`, the complete multi-reference one: up to 9 reference images, a prompt, a length, then a first pass at 0.5 MP and a second pass at 1.5× (832×1440), with its own turbo and style LoRAs. `h3.app`, `h3.version` and `h3.workflow` in `film.json` override these.

How it is run: the runner downloads the workflow from the rented server once and keeps a copy on disk (fetched again if the server refuses it), converts it from the editor's saved form into a runnable graph (`series/tools/comfy_workflow.py`: Set/Get pairs, reroutes and bypassed slots resolved; widget values named from the server's own node definitions), switches on one image slot per reference, writes the shot's prompt, length, seed and the upright 9:16 size into it, and keeps the one video the workflow saves. A re-saved or updated U22 still works as long as it keeps its parts; if one is missing the run stops and names it. `tests/test_comfy_workflow.py` tests the conversion offline.

Measured on a PRO6000-96G, 2026-11-13, with the same prompt and references as the tests below:

| | Plain graph (`"workflow": ""`) | U22 |
|---|---|---|
| 10-second clip, GPU time | 652 s | **187 s** |
| 7-second clip, GPU time | 409 s (first run, models loading) | 163 s (first run) |
| Size | 768×1344 | 832×1440 |
| GPU cost of a 10-second clip | about ¥1.5 | **about ¥0.45** |

The first film's 15 shots would take about 1 hour 10 minutes of GPU time with U22, about ¥10 with 30% re-takes. Frame sheets of both U22 test clips are `series/h3-test/u22-7s-frames.jpg` and `u22-10s-frames.jpg`: same shot, both lines in their place, the girlfriend's reaction closer to the written disbelief than the plain graph gave. Watch the first frame: the protagonist's shoes showed at the bottom edge in one take.

### Smoothing, jerky movement and flat lines on H3 (2026-11-14, evening)

The owner's notes on the first H3 episode: the picture looks a little over-smoothed, people sometimes move erratically, and the lines lack emotional weight. What U22 does, read from its graph: the H3 model in int8 with the 4-step turbo LoRA at full strength, 12 steps in all (8 at 0.5 megapixels, then a latent upscale by 1.5 and 4 more), Euler, beta schedule, and a plain guider with no CFG. The H3 node gives positive conditioning only, so CFG cannot be added. Turbo and few steps are the usual cause of waxy skin and of motion that lurches; four refine steps at low noise cannot put back texture the latent upscale smoothed.

- **The voices never reached the model.** `people.voice` and `lead_voice` were Chinese and only used for Jimeng; the H3 prompt named `(S1)`, `(S2)` and nothing more, so the model invented every voice, the unseen lead's anew in every shot. Now every speaker has `voice_en`, the lead has `lead_voice_en` (the same words in every shot), and the runner writes "(S1) is the voice of <Subject 1>: ..." into the subject definitions. `check` refuses a voice it cannot place.
- **Fixed paragraphs in every prompt**: performance (feeling carried in the voice: breath, pause, a crack), movement (real-life speed, one action at a time, still between actions, the camera turning like a head) and texture (pores, fine lines, fabric weave, fine grain), plus a dialogue-mix sentence in the soundscape. They are the same in every shot and are not counted toward the 8,000.
- **A light finish on every H3 clip** (`h3.post`, default sharpen 0.5, grain 5) when it is fitted to length: smoothing reads as film. It adds no detail.
- **Two new U22 knobs**: `turbo` as a strength, and `upscaler`, the model between the passes; the server carries a sharpness-trained latent upscaler besides U22's own (a "clean film" one is listed but its weights do not fit the node).
- **The black end card is gone by default**, on both engines: `end_card` is `null`, the film ends on its last frame. `qc` also fails any clip that fades to black at its end (`tail`).

**The bench** (`films/bitcoin-2010/E01/h3bench2`, not committed): S03 (the mother's three lines at the dinner table, 12 s) and S02 (大刘 laughing and shouting across the café, 8 s), one fixed seed per shot so that takes differ only by the setting, ¥7.04 of GPU in two rentals. Every one of the 14 takes that rendered said every line word for word. Measured beside the eye: blur and edge density for sharpness, frame-to-frame change for jerky motion, loudness range (EBU R128 LRA) and the spread of voice pitch for how much a delivery moves. For scale, a Seedance 2.5 clip of the first film measured LRA 7.8 and a pitch spread of 19 semitones; the old H3 S03 take 4.9 and 13.

| Change | What it did | Kept |
|---|---|---|
| New prompt (voices, performance, movement, texture) | S03: pitch spread 13.1 → 17.1 semitones, the mother's face carries the hurt in the last lines; S02: loudness range 7.7 → 9.9, fewer sudden motion spikes, an arm that swung across the frame stayed out | yes |
| "Natural, undistorted 35mm lens" instead of "a wide field of view" | less stretching at the frame edges; S02 steadiest of all takes (jerk 0.069) with the widest range (11.8 LU) | yes |
| Sharpness-trained latent upscaler | a little crisper hair and knit, same GPU time (its apparent speed-up on the first round was ComfyUI reusing the cached first pass) | yes, default |
| 16 steps (10 + 6) | no visible gain, 35% more GPU | no |
| Turbo LoRA at 0.8, 16 steps | no texture gain, less pitch movement, more stop-start, 20-30% more GPU | no |
| "Clean film" latent upscaler | does not load in U22's upscale node | no |
| `h3.post` sharpen + grain | smoothing reads as film; no new detail | yes, default |

What is left of the gap: the skin is still smoother than Seedance's, because the turbo LoRA at 12 steps sets the look; the only setting that changed it was the full non-turbo run (`{"turbo": false, "steps": 24, "first_steps": 18}`, 1.6 times the GPU), worth it for a hero shot, not for a whole episode. Faces still bulge a little at the edges. Frame sheets: `series/h3-test/bench2/S03.jpg` and `S02.jpg`, one frame per eighth of the clip, rows top to bottom: old prompt, new prompt, new prompt with the sharp upscaler, and with the lens sentence as well (today's default).

### U22 without its style LoRA: the bench of 2026-11-14

U22 as saved adds a style LoRA (MysticXXX at 0.5). Four shots of the first film were each made three ways, U22 as saved, U22 without the style LoRA, and without it at 24 full steps, and set beside the Seedance 2.5 clips. With the LoRA the protagonist's knees and lap came into frame in two of four shots and the girlfriend's alarm was played as a grin; without it every shot kept to his hands and every acting beat landed, as well as at 24 steps but at 60% of the GPU time. So the default is **U22 without the style LoRA** (`h3.tuning` `{"style_lora": 0}`). All 12 takes spoke every line word for word, and every one staged its shot beat for beat as the 2.5 clip did; H3 is still a little wider and softer in faces. Sheets and numbers: `series/h3-test/README.md`. The knobs, should you want to try others (`style_lora`, `turbo`, `steps`, `first_steps`, `upscale`, `megapixels`, `sampler`, `scheduler`), are in `series/tools/comfy_workflow.py`, `TUNING`; `series/tools/h3_bench.py` compares settings the same way.

### The first whole episode on H3 (2026-11-14)

Episode 1 of the Bitcoin series (`examples/bitcoin-2010-develop`), 8 shots, 95 seconds, made start to finish on U22 without the style LoRA: 13 takes in all (S01, S02, S04 first time; S03, S05, S07, S08 second; S06 third), ¥13.42 of GPU time, 28 credits of reference images plus 4 for one remade. The same film on Seedance 2.5 at 720p would be about 2,470 credits with re-takes.

- **Every line word for word** in every passed take, and in 11 of 13 takes overall. The two misses: a last line cut off because the shot was too short for nine lines (S05, made 15 s), and a single-character reply (「嗯」) left out once (S06; said on the next take).
- **What failed, and the fix that worked**, in order of how often:
  - The protagonist's thighs at the bottom of the frame when he sits at a desk (S07, S08). The prompt had the view "lower with" a person sitting down. Fixed by keeping the view level and saying what fills the bottom edge: "the bottom edge of the frame is the front edge of the desk, with the keyboard and the protagonist's two hands on it."
  - A seated person standing up (S03, the mother). The prompt never said she stays seated. Fixed by saying so where she enters and again at her big beat.
  - Readable text: a doormat with a greeting on it, a liquor bottle given a famous red band. Fixed by naming neither: "a worn, solid plain red rug, one colour all over", "a tall, all-white glazed porcelain bottle, smooth and bare". The word "liquor" alone was enough to bring the band.
- **The lead's voice is not the same from shot to shot** (pitch 108 to 167 Hz across the episode). H3 makes a new voice for each clip, and the off-screen protagonist has no picture to anchor it. U22 has reference-audio inputs, but reports from people who tried them (2026-11) say the reference often plays through into the clip or garbles the silences, which would break the rule that every line is word for word; not tried here. It is the clearest remaining gap to Seedance 2.5.
- **Length**: H3 renders 17k+5 frames, up to 0.4 s more than asked, and fills them; a last word often falls in that overhang. The runner now fits the clip to its length by playing it up to 3% faster (pitch kept) instead of cutting, so the last word and the written last frame survive.

### What the first real H3 clips showed (2026-11-13)

Before U22 was the default: two test clips from the plain graph, 7 and 10 seconds, of the first film's opening: my hand on the passbook, tilt up to the teller, her line, my line from behind the camera, pan right to the girlfriend gripping my sleeve. The prompt and frame sheets are in `series/h3-test/`.

- **It followed the shot**: first person held, the tilt and the pan came in the written order, both people matched their sheets, and the hand, cuff and passbook were as described.
- **Both Chinese lines were spoken**, at the right moments, by the right voices, nothing extra (checked by speech recognition on the 7-second clip).
- **The acting was the weak part.** The girlfriend was written as disbelief with the last trace of a smile; both takes gave a plain smile.
- **It adds things**: posters with pseudo-text on a wall that should be bare, a desk calculator, an emblem on the passbook. There is no negative prompt, so describe the bare wall, the empty counter and the plain cover.
- **Things that had to be fixed to get there**: the instance API takes GET parameters in the query string although its docs show a body; 4 MB reference images time out on upload, so they are sent as JPEGs of 1536 pixels at most; the save node needs its format chosen explicitly.

### Third person (`"camera": "third"`)

The series is first person, but the pipeline can also shoot an ordinary drama: a script from the [story agent](https://github.com/instl999/studio-drama-pov-scriptwriter) (`export --to pov`), or any script in the series format whose lead is a named character. Set `"camera": "third"` in `film.json` (or `film.py intake SCRIPT P --camera third`; check the script with `film.py script-check SCRIPT --camera third`). What changes:

- **The lead is a person like any other**: in `people`, with `body`, `voice`, `images` (and `en`, `voice_en` on H3), named in `lines`. There is no `我`, no `hands`, no `lead_voice`; `check` refuses a line by `我`.
- **The camera** sentence of every prompt is a cinema camera at the characters' eye level, a natural 35mm view, framed between medium shots and close-ups, moving smoothly with the action, one continuous take. On H3 the English prompt says the same.
- **Places** are drawn from the main camera position (`vantage` says where the camera stands and what it faces), not from the protagonist's eyes.
- **The checklist** for each clip drops "the protagonist's body is never in frame"; everything else holds: every line word for word, no readable text, no music, no voiceover, the locked text layers, the 3,000 and 8,000 floors.
- **Writing shots**: the shot recipe (section 8) holds, with the camera free to frame the lead. Keep every person's description identical in every shot, the lead's above all, since it now has to stay the same face from shot to shot.

Not yet tried on a real film: the mode has been rehearsed offline (`tests/test_third.py`) on both engines; the first third-person episode will show what the prompts need.

### Two-layer prompts

A shot in `film.json` is written in two layers and the runner joins them:

- **The place block** (`places.<name>.block`): the space in every direction from where I stand, the light, the people in the background. It is repeated word for word in every shot set there, which is what keeps a room the same from shot to shot.
- **The shot itself**: `setup` (who is where and in what state as it starts, the props, the camera path in one paragraph), `track` (the emotional track), `stages`, `ending`, and the `must` / `must_not` lists used when the clip is checked.

Together they must reach 3,000 characters, and the shot's own layer at least 2,000, so the place block cannot carry a thin shot. The place block is exactly its three paragraphs; a place also has `detail`, used only in its image prompt, for everything else.

### A place is drawn from where I stand

The first image of a place (`master`) is in the film's aspect (landscape 16:9; upright 9:16 in a vertical film), seen from the spot and height my eyes are at in the scene, and every other view of the place is derived from it. On the first film the masters were wide establishing views, and the upright view of the mall kept facing the building through three tries because the master outweighed the words.

### Covers

`film.py cover PROJECT [--run]`, once the cut is approved. Two files: `out/E01.cover.3x4.jpg` (1440×1920) and `out/E01.cover.4x3.jpg` (1920×1440).

**A cover is generated key art with the title set on it, never a frame of the cut.** The first film's first covers were a 480p frame on a black band, and were rejected.

- **The picture** is made with the image model at 2K (6 credits a take), from prompts in `cover/E01.md`, sections `3x4` and `4x3`, each written out to the 3,000-character floor like any other visual prompt. It shows the film's premise in one first-person frame, with the people and place of the film attached as references so they match. On the first film: my hand on the passbook, the teller looking up behind the glass, the girlfriend turned to the lens with both hands on my sleeve.
- **Leave the top third calm** (plain wall, out of focus, no faces, no lamps): the title goes there. No text of any kind in the picture.
- **Matching pair**: the 3:4 is generated first, two takes, and one is chosen by eye; the 4:3 is then generated with the chosen 3:4 attached as "the same instant, recomposed", so people, clothes, light and moment are the same.
- **The title** is set by `cover_art.py`, top left on a soft dark veil that fades down from the top edge: Songti SC Black in warm white; the last line large, the line above it smaller and letter-spaced out to exactly the same width, so the two make one block (the widths are measured from the rendered ink; a run of digits such as 2001 stays together); a soft shadow, no outline, no second colour. The AI notice is small at the bottom right. Both covers use the same proportions.
- **In `film.json`**: `"cover": {"art": {"3x4": "cover/E01.3x4.a.png", "4x3": "cover/E01.4x3.a.png"}, "refs": {alias: image, ...}, "takes": 2, "budget": 40, "set": {"4x3": {"left": 176, "top": 84, "big": 150}}}`. `art` names the chosen takes; `set` moves or resizes the title on one cover when a head sits in its way. Run `cover --run` again after each choice: it does the next thing that is missing.
- The first film's pair cost 24 credits (two takes of each).

### The compose tool

`film.py compose` calls `make_cues.py` and `compose_episode.py`. To run the last by hand: `python3 series/tools/compose_episode.py post/E01.cues.json`; add `--check` to validate the cue file and print the timeline without rendering. The cue format is described at the top of the script.

- It needs an ffmpeg built with subtitle rendering (libass). Not every build has it; the stock Homebrew one may not. The tools look in `$FFMPEG`, `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin` and on PATH, use the first that has it, and stop with a plain message if there is none. `film.py doctor` shows which one was found.
- Fonts: Songti SC Black for everything except the notice, which is Hiragino Sans GB (the subtitle renderer cannot open macOS's PingFang). Both come with macOS. Elsewhere set `FILM_SERIF`, `FILM_SANS` and `FILM_SANS_BOLD` to installed Chinese fonts.
- In the full layout a line holds 10 characters at full size. A longer one is drawn smaller with a warning; split it into parts instead.
- Clips smaller than the canvas are enlarged with a Lanczos filter to cover it (1080×1920, or 1920×1080 in the `wide` layout of a 16:9 film).
- **The grade, on by default.** Every clip and flash still gets the series grade after it is scaled and before any text is drawn, so the locked text keeps its colours: a gentle S-curve that rolls the highlights off, warm highlights over slightly cool shadows, saturation down 6 % so skin stays natural, a light vignette (angle π/9) and a fine moving grain. The parameters are `GRADES["film"]` in `compose_episode.py`. Measured 2026-12-06 on a test film: the same cut lost "visuals" to a reference short 5 of 6 times ungraded, and won it 3 of 3 graded, with the ultra-wide faces still named as the main flaw. `"grade": "none"` in film.json (or the series) turns it off.
- **16:9 films** (`"layout": "wide"`): the edit cuts the silent heads and tails (`trim_silence`), joins scenes on 0.5 s dissolves where they say so, lays the music bed, and writes `<name>.nomusic.mp4` and `<name>.sound.json` beside the cut (section 1a). A line holds 16 characters at full size.
- **When a subtitle leaves.** The recogniser's end of a line often comes before a quiet last syllable, which took subtitles off while people were still talking (seen on 22 of 32 shots of a film outside this series). `make_cues.py` therefore follows each line on the clip's own sound until it stays quiet for 0.2 s (at most 0.9 s past the recogniser's end, never into the next line), holds 0.25 s, and closes any gap under 0.7 s between two lines so the strip does not blink off and on.
- **Reference pictures** are uploaded once per film as JPEGs of at most 1280 pixels and reused by asset id (`.film/state.json`, `assets`); sending the full PNGs with every request timed out on a long run. `FILM_REF_UPLOAD=0` turns this off.

### When the service misbehaves

`jimeng-novel` drops connections and stalls. The runner submits a generation once and after that only looks it up (`node result`); it never sends a job again whose outcome is unknown. Creating a node is retried only after checking that it is not already there. If the runner itself is killed, run the same command again: finished shots are skipped.

### Shot recipe: writing a shot

Where this comes from: the drama skill's own references, what the first film showed, and the blind tests of 2026-12. Where they disagree, this recipe wins.

0. **The shot file comes first and every shot is written out in full. This is a hard requirement.** `shots/E01.md` is sent to the owner before anything is generated.
   - **The length floor, stated once:** (a) a shot's whole prompt, meaning the place block plus the shot's own layer, is at least 3,000 Chinese characters; (b) the shot's own layer (`setup`, `track`, `stages`, `ending`) is at least 2,000 of them, so a long place block cannot carry a thin shot; (c) a place whose image is still to be made has at least 3,000 in `block` plus `detail`. On the H3 engine (a) is 8,000 and (b) is 5,334. `film.py check` counts all three.
   - What is counted is your writing: the prompt without the fixed sentences the runner adds (style sentence, reference lines, the no-music sentence, the first-person sentence and hands, the last line).
   - `film.py check` is the gate. It fails a shot under the floor, a shot whose stages do not add up to its length, a missing reference, and any quoted word that is not in the shot's lines. Nothing is generated from a film that fails.
   - What fills 3,000 characters without padding: the place in every direction from where I stand, with materials and wear; the light and where it falls; each background person and the one thing they are doing; each speaking person's state as the shot starts and what their hands are busy with; every prop with one fixed description; the camera path in one paragraph; then each stage with how the camera starts, what it follows, what changes it and where it ends, the acting beats in order, the line, and the sounds; the last frame; and the two or three things this shot must not do.
   - Tested on the first topic's opening shot: 3,275 characters against 1,515. Same price, all lines spoken, and the written-in props appeared (a pen on its string, an ink pad, a bystander who looks up). The model did not choke on the length.
   - The same floor holds for a new place's image prompt: 3,000 characters of the place's own description before the fixed layout block (`film.py check` counts `block` plus `detail`). This overrides the drama skill's 200 to 350. A relit or upright version of an existing place reuses that place's paragraph so it still matches its master. Character sheets are not scenes and stay at the length the skill's sheet template is built for.
1. **One clip per shot in `film.json`**, in whole seconds. Do not re-cut at prompt time.
2. **No reference video for the camera.** Tested on the first film's opening shot: with a grey-box clip of the camera move attached the take cost 140 credits, without it 90, and both takes followed the written camera path and spoke all five lines. A reference video adds about half again to the price and, with a shot written out in full, bought nothing visible. Write the camera path in words.
3. **The clip is one take.** The runner says so in every prompt (`全程第一人称主观视角单镜头、无剪辑；以下分镜是同一条连续镜头路径上的阶段，不是切镜。`), because numbered stages can otherwise be read as cuts, and a cut to a reverse angle would show me. Write your stages as phases of one continuous camera path, never as separate shots.
4. **Each stage has one job and a chain of cause**: something triggers, someone reacts, a body or a prop moves, the distance or framing changes, and it ends in a result or in movement still under way. Not a list of unrelated actions, and not a held pose.
5. **Write the camera in four parts**: how it starts (still, already moving, or carrying on from the last stage), what it follows, what makes it change, where it ends. One main move per stage, in the drama skill's own camera wording, with speed, distance and the framing at each end. "缓慢推进" alone is not enough.
6. **A spoken line has a before, a middle and an after.** Before: one small thing (a short breath in, a hand that stops). Middle: the line, word for word, in Chinese quotation marks, whole; name the stressed word, and the breath between two sentences. After: the look is held or slides away for half a second. A long line is said in several breaths, split only at the script's own punctuation, each piece in its own quotation marks with a small action between. A word quoted only to mark stress goes in corner brackets (「务实」), never in quotation marks, or the model and the skill's counter take it for another line.
7. **Acting is written as events, never as a feeling.** No "震惊", "尴尬", "后悔" on their own.
   - News lands, is weighed, then shows: the old expression lingers (the smile stays on the mouth while the eyes change first); say what happens inside the half-second freeze.
   - Two to four body signals a stage, three at most on the face, in order (先、随后、最后), at light strength. A small action happens once.
   - A forced smile is partial and lopsided: say which part is the mask and which part leaks (the mouth holds the smile, the eyes do not follow).
   - What the hands are busy with is the punctuation: chopsticks stop in mid-air, a glass hangs, a pen keeps writing.
   - Several people react like a ripple, one after another and differently, never together.
   - One line gives the clip's emotional track: `情绪轨迹：开心 → 笑容凝住 → 确认 → 质问`.
   - No muscle codes, no millimetres. A "do not" line is added only for a failure actually seen in a draft.
8. **Continuity between shots.**
   - The first stage restates where the last shot ended: positions, facing, posture, gaze, what my hands hold. Take it from the previous shot's `ending`.
   - The last stage states the final second in words, so the next clip can be written to match.
   - A cut lands on a visibly different frame and sits on something I do: standing up, turning, sitting down, looking down.
   - Shots in one place share one sentence saying where everyone is, word for word. A prop keeps one description. Each person keeps their side of me and their one garment. My cuff and wrist change only when the count has moved on.
   - Inside a scene every shot after the first takes the last frame of the one before it (`前段尾帧`); the runner extracts it and attaches it, and generates a scene's shots in order for that reason. Set `"chain": false` on a shot that starts somewhere new within the scene.
9. **The room behind me.** In a scene where I turn right round (the car behind me, the door behind me, from the window back into the room), the model has to know all four walls. The place block describes every direction from where I stand; add a second upright view of the place facing the other way (`extra_views` on the shot) for the turn.
10. **References are bound by name and bounded**: say what each one controls and what it does not. Do not describe again what the image already shows; text and image then fight. At most three people are described precisely in a clip; the rest are background doing something specific.
11. **Timings are whole seconds**, stages follow one another with no gaps.
12. **The person behind the lens is written 主人公, never “我” in quotation marks.** Chinese quotation marks are only for words spoken aloud.
13. **No music, no drawn subtitles.** The runner puts the no-music sentence at the start of every prompt and the fixed last line at the end. Do not describe music anywhere in a shot.
14. **Keep the style sentence short.** The acting and the camera need the weight.
15. **When a draft fails, change only the layer that failed** (camera, acting, the line, the look), not everything at once.
16. **A place image made as a wide room view outweighs the words about where I stand.** Draw the place from my spot in the first place (see "A place is drawn from where I stand").

**What you write and what the runner adds.** A prompt is assembled from `film.json` in this order; you write only the parts in the right-hand column. `shots/E01.md` shows the result for every shot.

| Part of the prompt | Comes from |
|---|---|
| `基础视觉风格：…` | `styles`, by the scene's `style` |
| The reference lines (`{{小红}} 是角色小红的形象参考…`, `{{场景}} 是场景参考…`, the previous last frame) | written by the runner from the shot's `people`, the scene's `place`, `extra_views` and `chain` |
| The no-music sentence; `本片段场景设定在：{{场景}}。…；<环境声>。整体电影感基调：…` | the scene's `when` and `tone`, the place's `sound` |
| The place: `空间：…` `光：…` `背景里的人：…` | the place's `block`, word for word in every shot there |
| The first-person sentence and my hands | written by the runner from `hands`, by the scene's era; `hands_note` adds what the hands hold in this shot |
| `人物的起始状态：…` `道具：…` `镜头路径：…` | the shot's `setup` |
| `情绪轨迹：…生成一个由以下N个分镜组成的视频。` | the shot's `track` |
| `分镜1：3秒：…` | the shot's `stages` |
| `画面最后停在：…` | the shot's `ending` |
| The last line (voices and sounds only, no BGM, no drawn subtitles) | written by the runner; it differs when I speak in the shot, which it knows from `lines` |

One stage, as you would write it in `stages[].text` (from the example's S01):

```
镜头向上摇，从台面和手抬到玻璃后面{{柜员}}的脸，停在她胸口以上的近景。她手里的圆珠笔还在单据上写，笔尖没有停；听见存折拍在台面上的声音，她先是笔停住，随后才抬眼，眉毛抬高一点，嘴还闭着。画外响起主人公的声音（三十岁男声，低平，慢，像自言自语）：“全买英伟达”她的目光从存折移到镜头，停了半秒，吸了一小口气后说：“确定？”重音落在「定」字上；说完嘴唇合拢，眼睛没有移开。
```

- A person or place of the shot is written `{{名字}}` the first time it appears in a stage, and by name or 她/他 after that.
- My own line, said to someone in the scene: `画外响起主人公的声音（<lead_voice 的原话>）：“<台词原文>”`.
- Every spoken word, and only spoken words, sits in Chinese quotation marks “ ”; taken together and in order they must equal the shot's `lines`. `film.py check` compares them.
- Narration lines never go in a stage: they are text added in the edit.

### What the first full film showed (2026-11-13)

The first topic at full length: 15 shots, 152 seconds, made in sample mode (480p) and accepted as finished.

- **Eleven of fifteen shots were usable on the first take.** The four re-drafts: my shoes in frame (fixed by removing every mention of shoes and saying legs and feet never enter), a real maker's badge on a car (fixed by describing a plain saloon of the year instead of naming a class of car), the wrong woman holding a prop (fixed by removing the other woman's reference image from that shot), a missing look back (fixed by giving that stage three seconds).
- **Prompts of 1,000 to 1,500 characters held the camera without the grey-box clip.** One shot redone at 3,275 characters cost the same and added the written-in small props.
- **My voice held between 85 and 105 Hz across all scenes from the description alone**; one shouted line came out an octave up. The runner now measures this.
- **Known flaws left in the accepted cut**: a shaped badge on the car in S05, the glass changes type between S09 and S10, my hand lifts a glass in S12, a waiter's face is cut by the top edge in S14, a face very close in S06.
- **A face-filling close-up is the risky shot.** An early take came back with a subtitle drawn by the model and the wrong room behind the face; attaching a frame of the same person from an earlier clip and naming what stands behind her fixed both.
- **Watch which side of things I am on.** In early takes the model put the lens on the far side of the counter. Say what lies beyond my hands in every shot.
- **Cost: 2,008 credits for this version** (drafts 1,499, re-drafts 369, images 140).

### Seedance 2.5 notes

From ByteDance's own prompt guides, read on 2026-11-12. Not all of these have been tested here.

- 2.5 honours whole-second timings; 2.0 ignores them. Do not mix the two models in one episode: they look visibly different.
- Attach references in the order the people first appear.
- A line re-quoted with tone notes after it leaks subtitles. Write each line once.
- Strong emotion words give glowing eyes; water, wave and echo words put bubbling or echo into the sound.
- A voice reference drifts unless the spoken lines stay close in tone to the recording; recordings of 5–10 seconds are the most stable.
- Characters with more than one reading can be mispronounced; 行 is one. If recognition shows a misreading, swap in a homophone.
- A first frame can be attached as an ordinary reference by writing that it is the first frame; other references stay attached.
- Reference images with real human faces are rejected; faces generated on the same account are accepted.

## 9. Judging a clip and a cut

Look at every clip's frame sheet (`.film/qc/<shot>.png`, one frame a second) and its three large frames (`.film/qc/<shot>.big.jpg`) next to its checklist (`.film/qc/<shot>.md`) before recording `review <shot> pass`. Look at the frames themselves; do not pass a clip because its machine checks passed.

**Reject a clip outright if any of these is true:**

- my face, body, legs or feet appear, or the camera drifts into third person;
- my sleeve or cuff is not the one the era's hands describe on any of the three large frames (`.film/qc/<shot>.big.jpg`): a bare forearm, another colour, another cut;
- a hand of mine is malformed: count the fingers on the large frames (`.film/qc/<shot>.big.jpg`, start, middle and end). Five fingers on each hand, a natural grip that bears the weight it holds, no fused, missing, extra or impossibly bent fingers. Hands are in every first-person shot, so this is looked at on every one;
- a prop, drawing, screen or label carries readable digits, characters or pseudo-characters in the delivered frame: look at `.film/qc/<shot>.full.jpg` (written for every shot that has one), never only at the sheet. A close-up of a drawing or document is generated with room around it and punched in during the edit to its clean part; prompt framing alone does not keep text out;
- a speaker's mouth does not move with their line, or someone speaks who should be silent;
- a line is missing, changed or added (the machine check says so);
- the model has drawn subtitles or added music;
- readable text or a real brand's mark is in the picture;
- a person does not match their reference image, or the place does not match the other shots of the scene;
- the wrong person holds or does the thing the shot is about;
- the last frame is not the ending the shot describes (the next shot starts from it).

When a clip fails, change only the layer that failed (the camera, the acting, the line, the look) in `film.json` and redo that shot. A shot gets three tries; after that, describe the problem to the owner instead of spending more.

**Then, for the whole cut:**

- [ ] Is every scene of the script there, in order, with every line as written?
- [ ] Am I never seen, and does each scene open on my hands or a move before a face?
- [ ] Is every shot 5 seconds or longer, the average near 10 (16:9: 4 to 15 s, an average of 6 to 9), and is the camera moving in each one?
- [ ] Does a visible payoff land by 15 s and then at least every 20 s (`check` holds the plan to it; look for it in the cut)?
- [ ] Does each cut land on something that happens in the frame, onto a visibly different frame?
- [ ] Do my cuff and wrist match the era of the scene?
- [ ] Does each person keep their garment, their face and their side of me across shots?
- [ ] Is every spoken line a subtitle (on the strip in a vertical film; no strip in 16:9), and every narration line text only, never over a subtitle?
- [ ] Is each narration line smaller than what the picture shows, and is every one of them worth keeping?
- [ ] Is the premise gone after 7 seconds (3 in 16:9), each date line up for 4 (3 in 16:9), and the notice there throughout?
- [ ] Is there no music in the clips (16:9: only the bed, 10 dB under every line, per the sound report), and no sound from anyone who is not in the scene?
- [ ] Is every number on screen sourced?

Tell the owner what is still wrong in the cut you hand over. A short list of known flaws is part of the delivery.

## 10. Known limits and untested paths

| Item | State |
|---|---|
| H3: a whole film | One whole episode made on H3 (section 8, "The first whole episode on H3", 2026-11-14). Open: whether the 4-step turbo is good enough, whether a cheaper 32 GB card has the memory for 10-second clips, the commercial licence |
| The 720p Jimeng route on real shots | Used: the 2026-12 study's films were generated at 720p through `film.py draft --run`, and film C's takes upscaled with `film.py upscale` (Jimeng's upscale became members-only partway through) |
| A recording as my voice reference | Supported on the 720p route by setting `lead_voice_sample`; off by default and untried. The written description alone held on the first film |
| The 1080p route | Priced by `budget`; the export step (`jimeng-novel node finalize` on each approved draft) is not automated |
| The `sample_up` route | Wired (`film.py upscale`); the upscaler was used on a whole film outside this series, not yet on one of this series |
| A series run | `film.py series` rehearsed offline (`tests/test_series.py`); no run has gone through it for real. Make the first episode alone first |
| Fonts outside macOS | The edit uses macOS's Songti SC and Hiragino Sans GB. Elsewhere set `FILM_SERIF`, `FILM_SANS`, `FILM_SANS_BOLD`; untested |
| Script intake | Tried on one script. It marks every line whose speaker it had to guess; read the script yourself |
