#!/usr/bin/env python3
"""film.py: one runner for one film in the series, from a rough script to the finished cut.

    python3 film.py doctor                          is this machine ready: ffmpeg, fonts, jimeng-novel, login
    python3 film.py develop SERIES ["idea"] [--test "why"] [--approve "words"]
                                                    from a vague idea to a script (series/DEVELOP.md)
    python3 film.py script-check SCRIPT [--camera third]   is a script written in the series format ready for intake
    python3 film.py intake  SCRIPT PROJECT [--like OTHER_PROJECT] [--camera third]
                                                    script (.txt, .md or .docx) -> film.json skeleton + DECISIONS.md;
                                                    --like copies the look and cast of an earlier episode
    python3 film.py check   PROJECT                 validate film.json, write the shot file, run the gate
    python3 film.py budget  PROJECT                 what each finish costs, against the cap
    python3 film.py approve PROJECT "their words"   record the owner's sign-off on the shot list
    python3 film.py build   PROJECT                 shot file, line files, prompt files for missing images
    python3 film.py preview PROJECT                 free paper animatic from the place images (optional)
    python3 film.py images  PROJECT [--run]         the images still missing; --run generates them
    python3 film.py draft   PROJECT [--only S01,S02] [--run] [--keep]
                                                    generate shots scene by scene, chained; dry run without --run
                                                    (--keep: on the H3 engine, hold the GPU for the next 15 minutes)
    python3 film.py qc      PROJECT [--only S01]    lines, length, the lead's pitch, a frame sheet and checklist
    python3 film.py review  PROJECT S05 pass|fail ["why"]   record the look-through of a shot's frame sheet
    python3 film.py upscale PROJECT [--run]         finishes "720p_up" and "sample_up": every passed shot enlarged to 1080p by Jimeng
    python3 film.py compose PROJECT [--final] [--out NAME]  edit plan -> cues -> video (and NAME.nomusic.mp4 when it has music)
    python3 film.py sheet   PROJECT [--cut FILE] [--out DIR]   a shot sheet and transcript of the cut, for a blind review
    python3 film.py cover   PROJECT [--run]         3:4 and 4:3 covers: generated key art with the title set on it
    python3 film.py status  PROJECT                 every shot: state, tries, credits; total against the cap
    python3 film.py series  SERIES [intake|check|budget|approve|run|compose|cover]
                                                    a run of scripts made into films that share one locked look
                                                    (series.py; SERIES/series.json is the look and the run's cap)

PROJECT/film.json is the single source for the film: titles, people, places, props, and every scene
and shot with its length, stages, lines and narration. Everything else is generated from it:
shots/<episode>.md, post/lines/, the edit plan, the prompt files for images. Edit film.json, never
the generated files. State (tries, credits, verdicts) is kept in PROJECT/.film/state.json, so a
restart loses nothing.

Two engines make the clips; a film names one in "engine": "jimeng" (the default: Seedance 2.5 through
jimeng-novel, paid in credits) or "h3" (MiniMax H3 in ComfyUI on a rented AutoDL Art GPU, paid in yuan
by the minute; see h3.py, comfy.py, autodl.py). Images, checks, the edit and covers are the same.

A film is "aspect": "16:9" (landscape; what intake writes for every new film) or "9:16" (the vertical films made
before the reference study, series/REFS.md). The aspect sets the clip and image ratio, the prompt's format line, the
edit canvas and the text layout. A 16:9 film that is not finished is also held to the study's rules: shots of 4 to
15 s, a hand action in every first-person shot, a payoff by 15 s and then at least every 20 s, 60 to 110 s in all,
and a music bed unless "music": false.

Rules the runner enforces (see series/FORMAT.md):
  - the written shot list goes to the owner first: no image, clip or preview is made until their
    sign-off is recorded with `approve`, and anything they have not seen needs a new sign-off;
  - every shot's own writing is 3,000 characters or more (check_shots.py), and 8,000 or more when
    the film is made with MiniMax H3 (h3.py); nothing is generated from a film that fails the gate;
  - spending stops at the film's "budget"; a shot gets at most three tries;
  - shots of one scene are generated in order, and a later shot takes the earlier one's last frame;
  - a submission whose outcome is unknown is looked up, never sent again.
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import check_shots as gate  # noqa: E402  (the fixed blocks live there, once)
import env                  # noqa: E402  (where ffmpeg, the skill and the sound effects are)

PRICE = {"image": 4, "draft": 9, "draft_with_video_ref": 14, "720p": 20, "1080p": 64, "upscale": 1}   # credits; video per second
MODELS = {"sample": "Seedance_2.5_draft", "720p": "Seedance_2.5", "1080p": "Seedance_2.5_draft", "sample_up": "Seedance_2.5_draft",
          "720p_up": "Seedance_2.5"}
UPSCALED = "up"                 # out/<episode>/up/<shot>.mp4: a passed take enlarged to 1080p by Jimeng (finishes "720p_up", "sample_up")
UPSCALE_FINISHES = ("720p_up", "sample_up")
NEW_FINISH = "720p_up"          # what intake writes for a new film: 720p takes, the passed ones upscaled to 1080p
ASPECTS = ("16:9", "9:16")
TITLES = {"9:16": {"premise_seconds": 7, "date_seconds": 4}, "16:9": {"premise_seconds": 3, "date_seconds": 3}}   # locked, by aspect
LOUDNESS = {"9:16": -15, "16:9": -16}       # LUFS of the finished mix
SECONDS = {"9:16": (5, 30), "16:9": (4, 15)}   # a shot's length, by aspect (the vertical floor of 5 s is the owner's)
INTO = ("cut", "dissolve", "match")         # how a scene comes in (16:9)
DISSOLVE = 0.5                              # seconds
TRIM_PAD = 0.4                              # seconds of picture kept before the first word and after the last
# Dead air (refs-tighten round 1, film B, 2026-12-06): every shot opened on a silent stage, so a quarter of the film
# had no line and all three blind judges gave "keep watching" to the reference. A stage with no line is held short.
SILENT_STAGE_MAX = 1.5                      # seconds a stage with no line may run, unless marked "silent": hook / payoff
SILENT_SHARE_MAX = 0.15                     # the share of the planned runtime that may be silent stages
SILENT_MARKS = ("hook", "payoff")
MIN_CHARS_PER_MIN = 132                     # spoken characters a minute of the plan (DEVELOP.md §6, the density rule)
SPEECH = re.compile(r"“[^”]+”")
# Shown, not told (film B, 2026-12-06): a line said 天钟……九响, the bell got one clause of a 1 s stage that also lifted
# the camera, and all three blind judges asked to see it ring. A turn event a line announces is shown on its own:
# SHOW_MIN s or more of picture with no line over it (a stage, or an insert cut in over the line, "over").
SHOW_MIN = 2
TURN_EVENTS = [                             # (name, a line that announces it, a picture of it happening); sound is not shown,
    ("钟", r"钟", r"钟[^，。；]{0,8}?(?:荡|摆|晃|震|撞)|撞钟|敲钟"),        # and the object at rest in the background is not either
    ("雷", r"雷|闪电", r"闪电|雷[^，。；]{0,6}?(?:劈|炸)"),
    ("鼓", r"(?<!打)鼓(?![励起掌劲足])", r"鼓槌|擂鼓|敲鼓|击鼓|鼓面[^，。；]{0,6}?(?:震|颤)"),
    ("号角", r"号角", r"吹[^，。；]{0,4}?号角|号角[^，。；]{0,6}?(?:举|吹)"),
    ("圣旨", r"圣旨|诏书|传召|召见|宣召", r"(?:展开|捧着|宣读|举着)[^，。；]{0,6}?(?:圣旨|诏书)|信使|使者[^，。；]{0,6}?(?:进|到|跑|下马)"),
    ("死", r"死了|去世|过世|断气|咽气|驾崩", r"尸|遗体|断气|咽气|闭上了?眼|合上了?眼|灵堂|蒙上白布"),
    ("枪", r"枪响|开枪|枪声|中枪", r"扣下扳机|开枪|枪口[^，。；]{0,6}?(?:火光|冒烟|喷)"),
    ("爆炸", r"爆炸|炸了|炸开", r"爆炸|炸开|火球|火光冲天"),
    ("火", r"着火|失火|走水|烧起来", r"火舌|烈火|火海|浓烟"),
    ("地震", r"地震", r"地震|地面裂开|房梁晃"),
]
# The same framing (film B, #4-#9: the crowd, the swordsman centred, my fist and the lamp lower right, read as one
# shot). Size class and angle of the frame a shot settles on: its ending, else the last word of its camera line.
SIZES = [("close", r"大?特写"), ("medium", r"中近景|近景|中景|胸口以上|腰部以上|肩膀以上|半身"), ("wide", r"全景|远景|全身")]
ANGLES = [("down", r"俯视|俯看|俯拍|往下看|向下看"), ("up", r"仰视|仰拍|仰望|往上看"), ("level", r"平视")]
SAME_FRAMING_RUN = 3                        # this many shots in a row on one size class and angle is a warning
# The climax as one readable beat (film B's last judges, every one: the lamp stopping the blade came out as three
# fragments of 1.2, 0.8 and 0.5 s, because the edit kept the lunge and the frost and cut the stop between them).
CLIMAX_MIN = 2.0                            # seconds of one continuous stage the climax gets, kept whole by the cut
# The turn stays on screen (film C, 2026-12-07: the call that turns the story got a 1 s stage, then a cut). In the 60
# references the time from the turn to the next cut runs p25 1.9 s, median 4.5 s (59 marked; the 32 clearest p25 1.7 s),
# and its shot p25 4.4 s, median 7.4 s: they keep it in view, though they talk straight through it (no silent beat:
# median 0.5 s to the next line). Stages are whole seconds, so 2 s.
TURN_SHOW_MIN = 2.0
# What the edit keeps of a 16:9 shot's silent ends ("hold"). The film's first shot is the hook: it keeps its head unless
# it says otherwise (film C, 2026-12-09: the broken glass that opens the film was trimmed to 0.4 s before the first word,
# and two of six blind judges said the plate is never shown).
HOLDS = ("head", "tail", "both", "none")
FRAGMENT = 1.0                              # a piece of the climax shot shorter than this reads as a fragment
HAND = re.compile(r"我的?(?:左手|右手|双手|两只手|手掌|手指|指尖|手)|(?:左手|右手|双手|手掌|手指|指尖)(?!机)|我(?:伸手|抬手|用手|把手|握|攥|捏|摸|按|推|拉|接过|递|拍|扶|捧|拿|抓|翻|掀|拧|敲|拎|撕|签)")
# a person's distance from the lens, as a shot writes it: 离镜头约八十公分, 离镜头不到一米, 离镜头约零点六米, 离镜头约半米
NEAR = re.compile(r"离镜头[^，。；、]{0,4}?(不到|约|大约|只有|仅)?(半|[零〇一二两三四五六七八九十点\d.]+)\s*(公分|厘米|米)")
NEAR_WORDS = re.compile(r"(?<![不没别])(?:离镜头很近|离镜头极近|贴着镜头|贴近镜头|贴到镜头|凑到镜头前|几乎贴到镜头|几乎贴着镜头)")   # close, no number
NEAR_FACE = 0.9                                         # metres: a face closer than this bulges, whatever the lens
# hands touching in one moment: mine, and someone else's (a hand of theirs that lets go is out)
MY_TWO = re.compile(r"主人公的?(?:双手|两只手)")
MY_ONE = re.compile(r"主人公的?[^，。；：]{0,6}?(?:右手|左手|手掌|手背|手心|手腕|手指|拳头|手)")
THEIR_OWNER = re.compile(r"(?:他|她|\}\})(?:的|用)?[^，。；：主]{0,8}?(?:双手|两只手|右手|左手|手掌|手指)")
CLASP = re.compile(r"包住|包在里面|包着|夹在中间|叠在一起|握住|握着|盖在|覆在|托着|托住|托在|捂在|按在|按住|攥住|压着|压在|搭在")
LET_GO = re.compile(r"(?:双手|两只手|右手|左手)(?:随即|随后|也|就|才)?(?:松开|放开|离开|收回|垂下)")
# a hand that grips or touches a person: whose hand, and is its arm in frame (S13/S14 of the refs test: an unnamed hand
# gripping my cuff came out as a third hand with no arm)
GRIP = re.compile(r"攥住|攥着|抓住|抓着|拉住|拉着|拽住|拽着|握住|握着|扶住|按住|按在|牵住|牵着|搭在|拍了拍|拍在|碰到|碰了碰|覆在|盖在|捏住")
GRIPPED = re.compile(r"^(?:了|一下)?(?P<whom>主人公|我|他|她|\{\{[^}]+\}\})的?[^，。；：]{0,5}?(?:袖|手|腕|胳膊|臂|肩|衣|领|背)")
NO_OWNER = re.compile(r"另一只手|一只手|有只手|有一只手|谁的手|有人")
OWNER = re.compile(r"(他|她|\{\{[^}]+\}\})")
WHO = re.compile(r"另一只手|一只手|有只手|有一只手|有人|主人公|我(?![们])|(?:他|她|\{\{[^}]+\}\})(?=的?[^，。；：]{0,6}?(?:手|指|掌|拳)|[^，。；：]{0,4}?(?:攥|抓|拉|拽|握|扶|按|牵|搭|拍|碰|覆|盖|捏))")
ARM_IN = re.compile(r"(?:手臂|胳膊|小臂|前臂)[^，。；]{0,14}?(?:在画面里|在画面中|入画|看得见|看得到|看得清|伸进画面|伸进来)")
# something handed into someone's arms or hand counts too: 推进主人公怀里, 往他手里一塞, 放到她掌心 (film D's P02: a coat
# pushed into my arms was read as no interaction). Bare 推进 is the camera's push-in, so the arms or hand must be named.
HANDED = r"(?:推|塞|放|递|交|搁)(?:进|到|在|给)[^，。；]{0,10}?(?:怀里|怀中|手里|手中|手心|掌心|手上)|往[^，。；]{0,10}?(?:怀里|手里|手心|掌心)[^，。；]{0,3}?(?:推|塞|放|递)|接住|还给|交还"
TOUCH = re.compile(r"握手|握住|接过|递给|递过|递到|交到|交给|塞进|塞到|拍了拍|拍拍|拍在|扶住|扶起|搀|拉住|拉起|牵|搭在|搭上|碰了碰|碰到|抱住|按住|攥住|擦去|擦掉|戴上|披上|塞给|" + HANDED)
MAX_TRIES = 3
ENGINES = ("jimeng", "h3")      # Seedance 2.5 through jimeng-novel; MiniMax H3 in ComfyUI on a rented GPU (h3.py)
DEFAULT_FINISH = "720p"        # a film.json with no "finish": generated at 720p, enlarged to the canvas in the edit
SKILL = env.skill()
FFMPEG = env.ffmpeg()
FFPROBE = env.ffprobe()
REF_PERSON = "{{%s}} 是角色%s的形象参考（长相、发型、服装以此为准）。"
REF_PLACE = "{{%s}} 是场景参考（空间结构、陈设、光线以此为准）。"
REF_PROP = "{{%s}} 是道具参考（形状、材质、颜色、磨损以此为准；片中出现的这件东西就是它）。"
PROP_FIXED = ("【道具参考图】单件道具的产品参考图：中性灰色无缝背景，柔和均匀的影棚光，道具完整地放在画面正中，"
              "从斜上方约四十五度看过去，看得清形状、材质和磨损；画面里没有手、没有人、没有别的东西，没有任何文字、数字、水印和标志。")
REF_MATCH = ("{{匹配帧}}：本段第一帧的构图与它完全一致：手在画面里的位置、角度和大小，道具的摆放，景别和机位都照它；"
             "只有这一段文字写明要变的东西（年代、袖口、手、光线、背景）按文字改变。")
REF_TAIL = "{{前段尾帧}}：作为本段之前的画面状态，只承接空间状态、人物站位、服装与光线，不锁构图。"
REF_PREVIS = "{{预演}}：仅参考镜头运动轨迹、景别变化与节奏，不继承其画面、人物造型、颜色和文字。"
REF_VOICE = "{{主人公的声音}}：仅参考音色与语速，不继承内容。"
LEAD = "我"
# the series' default look for a 16:9 film (series/REFS.md, change 5); an era or a hard moment changes it in "styles"
WARM_LOOK = ("写实真人电影质感，暖调电影级调色，低角度的暖色阳光或真实光源，逆光勾出人物和物件的轮廓，偶有自然的镜头光晕；"
             "画面干净、细节清晰、景深真实，和人眼一样的标准镜头视角；冷色只在难熬的时刻短暂出现。")
# the style sentence of the people and place reference images (styles.asset): a clean, neutral reference look
ASSET_LOOK = "真人实拍的写实照片质感，当代电影级画质，柔和的自然光，色调略暖，肤色自然，皮肤和布料的细节清晰"
NOISE = ("哼", "哈", "嗯", "啊", "呵", "唉", "哦", "嘿")
MEDIA = "整张画面是真人实拍的写实照片质感。"


def die(msg):
    sys.exit("film: " + msg)


# ------------------------------------------------------------------ the film file
class Film:
    def __init__(self, project):
        self.project = os.path.abspath(project)
        path = os.path.join(self.project, "film.json")
        if not os.path.isfile(path):
            die("no film.json in %s (start with: film.py intake SCRIPT.txt PROJECT)" % self.project)
        with open(path, encoding="utf-8") as handle:
            self.d = json.load(handle)
        self.series_drift = []
        if self.d.get("series"):                        # an episode of a series: the locked look comes from series.json
            import series
            series.apply(self)
        self.episode = self.d.get("episode", "E01")
        self.state_path = os.path.join(self.project, ".film", "state.json")
        self.state = {"shots": {}, "images": {}, "spent": 0}
        self.position_found = {}                         # shot id -> measured position findings, for qc's notes
        if os.path.isfile(self.state_path):
            with open(self.state_path, encoding="utf-8") as handle:
                self.state.update(json.load(handle))

    def path(self, *parts):
        return os.path.join(self.project, *parts)

    def save_state(self):
        os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
        try:                                            # a verdict recorded by `review` while a batch runs is kept,
            with open(self.state_path, encoding="utf-8") as handle:   # unless the batch has since made a new take
                disk = json.load(handle).get("shots", {})
        except (OSError, ValueError):
            disk = {}
        for sid, there in disk.items():
            here = self.state["shots"].get(sid)
            if here is not None and there.get("reviewed_at", 0) > here.get("reviewed_at", 0) and there.get("tries") == here.get("tries"):
                here["reviewed_at"], here["status"] = there["reviewed_at"], there.get("status", here.get("status"))
                here.setdefault("checks", {})["look"] = there.get("checks", {}).get("look")
        with open(self.state_path, "w", encoding="utf-8") as handle:
            json.dump(self.state, handle, ensure_ascii=False, indent=1)

    @property
    def engine(self):
        return self.d.get("engine", "jimeng")

    @property
    def camera(self):
        """"first": the camera is the protagonist's eyes (the series' own form); "third": an ordinary drama."""
        return self.d.get("camera", "first")

    @property
    def aspect(self):
        """"16:9" (landscape, written by intake for every new film) or "9:16" (the vertical films made before it)."""
        return self.d.get("aspect", "9:16")

    @property
    def wide(self):
        return self.aspect == "16:9"

    @property
    def test(self):
        """A film made to test the pipeline says so in "test" (one line: what it tests); every command shows it."""
        return self.d.get("test") or ""

    def study_rules(self):
        """The rules learned from the reference study (series/REFS.md) bind a 16:9 film that is not finished."""
        return self.wide and not self.d.get("accepted")

    def music_on(self):
        return self.wide and self.d.get("music", True) is not False

    def floor(self):
        """Characters of own writing a shot needs: 3,000, or 8,000 when it is made with MiniMax H3."""
        import h3
        return max(h3.FLOOR, self.d.get("floor", h3.FLOOR)) if self.engine == "h3" else self.d.get("floor", 3000)

    def shots(self):
        """-> [(scene, shot, index in scene)] in film order."""
        return [(sc, sh, n) for sc in self.d["scenes"] for n, sh in enumerate(sc.get("shots", []))]

    def shot_state(self, sid):
        return self.state["shots"].setdefault(sid, {"status": "pending", "tries": 0, "credits": 0})

    # ---- validation ---------------------------------------------------------------
    def problems(self):
        d, out, seen = self.d, ["series: " + line for line in self.series_drift], set()
        for key in ("title", "premise", "scenes", "people", "places"):
            if key not in d:
                out.append("film.json has no \"%s\"" % key)
        if any(line.startswith("film.json has no") for line in out):
            return out
        if d.get("finish", DEFAULT_FINISH) not in MODELS:
            out.append("finish must be one of %s" % ", ".join(MODELS))
        if self.engine not in ENGINES:
            out.append("engine must be one of %s" % ", ".join(ENGINES))
        if self.aspect not in ASPECTS:
            out.append("aspect must be \"16:9\" (landscape) or \"9:16\" (vertical)")
            return out
        if self.wide and self.engine == "h3":
            out.append("the H3 engine is set up for vertical films only (its workflow makes 9:16); make a 16:9 film with \"engine\": \"jimeng\"")
        low, high = SECONDS[self.aspect]
        if self.wide and d.get("narration_lines") not in (None, True, False):
            out.append("film.json: \"narration_lines\" is true (draw the text-only narration lines) or false (the default in 16:9)")
        music = d.get("music")
        if music is not None and music is not False:
            if not self.wide:
                out.append("film.json: \"music\" is for 16:9 films; a vertical film has no music bed")
            elif not (isinstance(music, dict) and isinstance(music.get("stretches"), list) and music["stretches"]):
                out.append("film.json: \"music\" is false, or {\"stretches\": [{\"from\": \"S01\", \"mood\": \"suspense\"}, ...]}")
            else:
                ids = [sh.get("id") for sc in d["scenes"] for sh in sc.get("shots", [])]
                at = [ids.index(st.get("from")) if st.get("from") in ids else None for st in music["stretches"]]
                if None in at or at != sorted(at) or len(set(at)) != len(at) or at[0] != 0:
                    out.append("film.json: music stretches start at shots of the film, in order, the first at %s" % (ids[0] if ids else "the first shot"))
                for st in music["stretches"]:
                    if not st.get("mood") and not st.get("track"):
                        out.append("film.json: music stretch from %s has no \"mood\" (a folder of the library's bgm/) or \"track\"" % st.get("from"))
        hosts = []                                      # shots so far that an insert may be cut in over
        for sc in d["scenes"]:
            where = sc.get("id", "?")
            if "into" in sc and (not self.wide or sc["into"] not in INTO):
                out.append("%s: \"into\" is one of %s, in a 16:9 film" % (where, ", ".join(INTO)))
            if sc.get("place") not in d["places"]:
                out.append("%s: place %r is not in places" % (where, sc.get("place")))
            for owner, table, full in [(where + " blocking", sc.get("blocking"), True)] + \
                    [("%s state_after" % sh.get("id"), sh.get("state_after"), False) for sh in sc.get("shots", [])]:
                if table is None:
                    continue
                if not isinstance(table, dict):
                    out.append("%s: {\"<person>\": {\"spot\": …, \"at\": …, \"side\": \"左|中|右\"}}" % owner)
                    continue
                for who, entry in table.items():
                    if who not in d.get("people", {}):
                        out.append("%s: %r is not in people" % (owner, who))
                    elif not isinstance(entry, dict) or set(entry) - {"spot", "at", "side"} or (full and not {"spot", "at", "side"} <= set(entry)) \
                            or not entry or ("side" in entry and entry["side"] not in SIDES):
                        out.append("%s.%s: \"spot\" (where they stand, by the place's fixtures, from where I stand), \"at\" (the "
                                   "fixture words the shot's opening uses for it) and \"side\" (左, 中 or 右: the side of the frame "
                                   "they keep while I face the scene's view)%s" % (owner, who, "" if full else "; any of them"))
            if not sc.get("shots"):
                out.append("%s: no shots yet" % where)
            for sh in sc.get("shots", []):
                sid = sh.get("id", "?")
                if sid in seen:
                    out.append("%s: shot id used twice" % sid)
                seen.add(sid)
                secs = sh.get("seconds")
                if not isinstance(secs, int) or not low <= secs <= high:
                    out.append("%s: seconds must be a whole number from %d to %d%s" % (sid, low, high, " (the owner's floor is 5)" if low == 5 else ""))
                relay = sh.get("heard_through")
                if "heard_through" in sh and not (isinstance(relay, dict) and relay and all(
                        isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip() for k, v in relay.items())):
                    out.append("%s: \"heard_through\" is {\"<the line>\": \"<what carries it, e.g. 主管贴在耳边的手机>\"}" % sid)
                if "climax" in sh and not (isinstance(sh["climax"], str) and sh["climax"].strip()):
                    out.append("%s: \"climax\" is one line saying the beat the story turns on" % sid)
                for key in ("payoff", "hands_none"):
                    if key in sh and not (isinstance(sh[key], str) and sh[key].strip()):
                        out.append("%s: \"%s\" is one line saying %s" % (sid, key, "what turns in this shot" if key == "payoff" else "why my hands do nothing"))
                if "hold" in sh and sh["hold"] not in HOLDS:
                    out.append("%s: \"hold\" is head, tail, both or none (the silent picture kept before the first word or after "
                               "the last; none lets the film's first shot be trimmed too)" % sid)
                for said, places in repeated_sentences(sh):
                    out.append("%s: 「%s」 is written word for word in %s; say it once, or say it differently where the "
                               "state has to be restated (AGENTS rule 5: never repeat sentences; a repeat adds nothing "
                               "for the model and only pads the floor)" % (sid, said if len(said) <= 30 else said[:30] + "…",
                                                                          " and ".join(places)))
                if "cut" in sh:                         # a post-only in/out point on the take, in its own seconds
                    pieces = cut_pieces(sh)
                    num = (int, float)
                    ok = bool(pieces) and isinstance(sh.get("cut_why"), str) and bool(sh["cut_why"].strip())
                    for k, (a, b) in enumerate(pieces or []):
                        last = k + 1 == len(pieces)
                        ok = ok and isinstance(a, num) and 0 <= a < (secs or 0) and (b is None and last or isinstance(b, num) and
                             a + (1.5 if len(pieces) == 1 else 0.5) <= b <= (secs or 0) + 1) and (k == 0 or a >= pieces[k - 1][1])
                    if not ok:
                        out.append("%s: \"cut\" is [in, out] in the take's seconds (out may be null for the end, at least 1.5 s kept), "
                                   "or a list of such pieces in order ([[0.4, 1.6], [4.4, null]], each at least 0.5 s), with "
                                   "\"cut_why\" saying what it cuts away" % sid)
                if "over" in sh:                        # an insert: its picture over part of a host shot, the host's sound on
                    over = sh["over"]
                    host = next((x for x in hosts if x["id"] == over.get("shot")), None) if isinstance(over, dict) else None
                    if not host or not isinstance(over.get("at"), (int, float)) or not 0 <= over["at"] < host.get("seconds", 0):
                        out.append("%s: \"over\" is {\"shot\": an earlier shot that is not an insert, \"at\": where in that "
                                   "shot's take (seconds) this picture comes in}" % sid)
                    if sh.get("lines"):
                        out.append("%s: an insert has no lines of its own; the host's line runs on under it" % sid)
                    if len(cut_pieces(sh) or [[0, None]]) > 1:
                        out.append("%s: an insert's \"cut\" is one piece, [in, out]" % sid)
                if not is_insert(sh):
                    hosts.append(sh)
                for alias, look in sh.get("people", {}).items():
                    if alias not in d["people"]:
                        out.append("%s: %r is not in people" % (sid, alias))
                    elif look not in d["people"][alias].get("images", {}):
                        out.append("%s: person %s has no look %r in its images" % (sid, alias, look))
                for line in sh.get("lines", []):
                    if not (isinstance(line, list) and len(line) == 2 and isinstance(line[0], str)):
                        out.append("%s: every entry of \"lines\" is [speaker, words], for example [\"我\", \"先放着\"]" % sid)
                    elif self.camera == "third" and line[0] == LEAD:
                        out.append("%s: a third-person film has no \"我\"; the lead is a person in people, named in lines" % sid)
                if "raw" not in sh:
                    for key in ("setup", "track", "ending"):
                        if not sh.get(key):
                            out.append("%s: no \"%s\"" % (sid, key))
                    if sc.get("style") not in d.get("styles", {}):
                        out.append("%s: the scene's style %r is not in styles" % (sid, sc.get("style")))
                    if self.camera == "first" and sh.get("hands_visible", True) and sc.get("hands") not in d.get("hands", {}):
                        out.append("%s: the scene's hands %r is not in hands (or set \"hands_visible\": false on the shot)" % (sid, sc.get("hands")))
                    for key in ("when", "tone", "date"):
                        if key not in sc:
                            out.append("%s: the scene has no \"%s\"" % (sid, key))
                if "raw" not in sh:
                    stages = sh.get("stages", [])
                    if not stages:
                        out.append("%s: no stages" % sid)
                    elif sum(s["seconds"] for s in stages) != secs:
                        out.append("%s: stages add up to %d s, the shot is %s s" % (sid, sum(s["seconds"] for s in stages), secs))
                view = sh.get("view") or d["places"].get(sc.get("place"), {}).get("master")
                if sc.get("place") in d["places"] and view not in d["places"][sc["place"]].get("views", {}):
                    out.append("%s: place view %r is not in places.%s.views" % (sid, view, sc.get("place")))
        if d.get("camera", "first") not in ("first", "third"):
            out.append("film.json: \"camera\" is \"first\" (the protagonist's eyes) or \"third\" (an ordinary drama)")
        for key in ("premise", "notice", "styles") + (("hands",) if self.camera == "first" else ()):
            if not d.get(key):
                out.append("film.json: \"%s\" is empty" % key)
        to_draw = [a for a, p in d["people"].items() if any(not os.path.isfile(self.path(x)) for x in p.get("images", {}).values())]
        to_draw += [a for a, p in d["places"].items() if any(not os.path.isfile(self.path(v.get("image", ""))) for v in p.get("views", {}).values())]
        to_draw += [a for a, p in (d.get("props") or {}).items() if p.get("image") and not os.path.isfile(self.path(p["image"]))]
        if to_draw and not (d.get("styles") or {}).get("asset", "").strip():
            out.append("film.json: styles.asset is empty, but %s still need reference images: it is the style sentence of every people and place image "
                       "(intake writes film.ASSET_LOOK)" % "、".join(to_draw))
        for alias, person in d["people"].items():
            if not person.get("images"):
                out.append("person %s: no \"images\" (for example {\"默认\": \"cast/%s.默认.png\"})" % (alias, alias))
            elif "默认" not in person["images"]:
                out.append("person %s: \"images\" needs a \"默认\" look, the base the other looks are drawn from (looks now: %s)"
                           % (alias, "、".join(person["images"])))
            for look, path in person.get("images", {}).items():
                if not os.path.isfile(self.path(path)):
                    if path != "cast/%s.%s.png" % (alias, look):
                        out.append("person %s, look %s: an image still to be made must be named cast/%s.%s.png" % (alias, look, alias, look))
                    if not person.get("body"):
                        out.append("person %s: its image is still to be made, so it needs a \"body\" description" % alias)
        for alias, prop in (d.get("props") or {}).items():
            if not prop.get("image"):
                out.append("prop %s: no \"image\" (for example \"cast/%s.png\")" % (alias, alias))
            elif not os.path.isfile(self.path(prop["image"])):
                if prop["image"] != "cast/%s.png" % alias:
                    out.append("prop %s: an image still to be made must be named cast/%s.png" % (alias, alias))
                if not prop.get("body"):
                    out.append("prop %s: its image is still to be made, so it needs a \"body\" description" % alias)
        earlier = []
        for sc in d["scenes"]:
            for sh in sc.get("shots", []):
                if sh.get("match_from") and sh["match_from"] not in earlier:
                    out.append("%s: \"match_from\" must name an earlier shot (its last frame is the match)" % sh.get("id"))
                earlier.append(sh.get("id"))
                for alias in sh.get("props", []):
                    if alias not in (d.get("props") or {}):
                        out.append("%s: prop %s is not in \"props\"" % (sh.get("id"), alias))
        for alias, place in d["places"].items():
            if place.get("master") not in place.get("views", {}):
                out.append("place %s: \"master\" must name one of its views" % alias)
            block = place.get("block", [])
            written_new = any("raw" not in sh for sc in d["scenes"] if sc.get("place") == alias for sh in sc.get("shots", []))
            if written_new and not (len(block) == 3 and block[0].startswith("空间：") and block[1].startswith("光：") and block[2].startswith("背景里的人：")):
                out.append("place %s: \"block\" must be three paragraphs starting 空间：, 光：, 背景里的人：" % alias)
            if not place.get("sound"):
                out.append("place %s: no \"sound\" (its continuous room sound, in angle brackets)" % alias)
            for view, spec in place.get("views", {}).items():
                if not os.path.isfile(self.path(spec.get("image", ""))) and spec.get("image") != "cast/%s.%s.png" % (alias, view):
                    out.append("place %s, view %s: an image still to be made must be named cast/%s.%s.png" % (alias, view, alias, view))
                if not os.path.isfile(self.path(spec.get("image", ""))) and not spec.get("vantage"):
                    out.append("place %s, view %s: its image is still to be made, so it needs a \"vantage\" (where my eyes are and what they face)" % (alias, view))
        if self.engine == "h3" and not out:
            import h3
            out += h3.problems(self)
        return out

    # ---- references ---------------------------------------------------------------
    def refs(self, sc, sh, n, model):
        """-> [(alias, path relative to the project, reference line)] in prompt order."""
        d, out = self.d, []
        for alias, look in sh.get("people", {}).items():
            out.append((alias, d["people"][alias]["images"][look], REF_PERSON % (alias, alias)))
        place = d["places"][sc["place"]]
        view = sh.get("view") or place.get("master")
        out.append((sc["place"], place["views"][view]["image"], REF_PLACE % sc["place"]))
        for extra in sh.get("extra_views", []):
            out.append((extra["alias"], place["views"][extra["view"]]["image"],
                        "{{%s}} 是场景参考（%s）。" % (extra["alias"], extra["says"])))
        for alias in sh.get("props", []):
            out.append((alias, d["props"][alias]["image"], REF_PROP % alias))
        if sh.get("match_from"):
            out.append(("匹配帧", "out/%s/%s.last.png" % (self.episode, sh["match_from"]), REF_MATCH))
        prev = chain_source(sc, n)
        if sh.get("chain", not is_insert(sh)) and prev:
            out.append(("前段尾帧", "out/%s/%s.last.png" % (self.episode, prev), REF_TAIL))
        if sh.get("previs"):
            out.append(("预演", "previs/%s/ref/%s.mp4" % (self.episode, sh["id"]), REF_PREVIS))
        if self.lead_speaks(sh) and d.get("lead_voice_sample") and not model.endswith("_draft"):
            out.append(("主人公的声音", d["lead_voice_sample"], REF_VOICE))
        return out

    @staticmethod
    def lead_speaks(sh):
        if "lines" in sh:
            return any(speaker == LEAD for speaker, _ in sh["lines"])
        return "画外响起主人公的声音" in sh.get("raw", "")

    # ---- the prompt ---------------------------------------------------------------
    def prompt(self, sc, sh, n, model=None):
        d = self.d
        model = model or MODELS[d.get("finish", DEFAULT_FINISH)]
        if "raw" in sh:                                 # a shot written before the two-layer form
            return sh["raw"].strip()
        place = d["places"][sc["place"]]
        lines = ["基础视觉风格：" + d["styles"][sc.get("style", "default")], "", "画面具体需要展示的内容："]
        lines += [line for _, _, line in self.refs(sc, sh, n, model)]
        lines.append("%s本片段场景设定在：{{%s}}。%s；%s。整体电影感基调：%s"
                     % (gate.NO_MUSIC, sc["place"], sc["when"], place["sound"], sc["tone"]))
        lines += [""] + place["block"] + [""]            # the place, word for word in every shot there
        if self.camera == "third":
            lines.append(gate.third(self.aspect))
        else:
            hands = d["hands"][sc["hands"]]
            pov = gate.pov(self.aspect) + (gate.POV_TAILS[0] + hands if sh.get("hands_visible", True) else gate.POV_TAILS[1])
            lines.append(pov + sh.get("hands_note", ""))
            if self.wide:
                lines.append(gate.POV_LOCK)
        lines += [""] + sh.get("setup", []) + blocking_lines(sc, sh) + [""]
        track = re.sub(r"^\s*情绪轨迹\s*[：:]\s*", "", sh["track"]).strip()     # the label is added here; a track that repeats it is not doubled
        lines.append("情绪轨迹：%s%s生成一个由以下%d个分镜组成的视频。" % (track, "" if re.search(r"[。！？…]$", track) else "。", len(sh["stages"])))
        for i, stage in enumerate(sh["stages"], 1):
            lines.append("分镜%d：%d秒：%s" % (i, stage["seconds"], stage["text"]))
        if sh.get("ending"):
            lines.append(sh["ending"])
        speaks = self.lead_speaks(sh)
        if self.camera == "third":
            lines.append(gate.TAILS[2])
        else:
            lines.append(gate.TAILS[1] if speaks else gate.TAILS[0] + gate.TAILS[2])
        text = "\n".join(lines)
        return re.sub(r"\n{3,}", "\n\n", text).strip()

    def subtitle_parts(self, sh):
        if "lines" in sh:
            return [part for _, parts in sh["lines"] for part in ([parts] if isinstance(parts, str) else parts)]
        return []


# ------------------------------------------------------------------ build
def cmd_build(film, quiet=False):
    d, ep = film.d, film.episode
    model = MODELS[d.get("finish", DEFAULT_FINISH)]
    os.makedirs(film.path("shots"), exist_ok=True)
    os.makedirs(film.path("post", "lines"), exist_ok=True)
    rows, sections, total = [], [], 0
    for sc, sh, n in film.shots():
        refs = film.refs(sc, sh, n, model)
        narr = sh.get("narration", {})
        told = "　".join(x for x in ("开：" + narr["open"]["text"] if narr.get("open") else "",
                                    "收：" + narr["close"]["text"] if narr.get("close") else "") if x) or "无"
        rows.append("| %s | %s | %ds | %s | %s | %s |" % (sh["id"], sc.get("title", sc["id"]), sh["seconds"], sh.get("camera", ""),
                                                        "；".join("%s=%s" % (a, p) for a, p, _ in refs), told))
        section = "## %s\n\n%s\n" % (sh["id"], film.prompt(sc, sh, n, model))
        if film.engine == "h3":
            import h3
            section += "\n### %s · 发给 MiniMax H3 的提示词（英文，由上面的分镜稿写成）\n\n```text\n%s\n```\n" % (sh["id"], h3.prompt(film, sc, sh, n)[0])
        sections.append(section)
        total += 0 if is_insert(sh) else sh["seconds"]     # an insert plays over its host
        with open(film.path("post", "lines", sh["id"] + ".txt"), "w", encoding="utf-8") as handle:
            handle.write("\n".join(film.subtitle_parts(sh)) + "\n")
    head = ("# %s 分镜（由 film.json 生成，不要直接改这个文件）\n\n"
            "模型 %s，比例 %s；每个镜头是一条连续的%s长镜头，时长是整秒。台词逐字照原稿；"
            "只出字的旁白、顶部大字和日期行在合成时加，不写进提示词。\n\n"
            "| 段 | 画面 | 时长 | 主运镜 | 参考（别名=路径） | 只出字的旁白 |\n|---|---|---|---|---|---|\n%s\n\n"
            "合计 %d 秒（%d 分 %02d 秒），%d 个镜头。\n\n" % (ep, model, film.aspect, "第一人称" if film.camera == "first" else "跟拍", "\n".join(rows), total,
                                                          total // 60, total % 60, len(rows)))
    with open(film.path("shots", ep + ".md"), "w", encoding="utf-8") as handle:
        handle.write(head + "\n".join(sections))
    made = write_image_prompts(film)
    if not quiet:
        print("wrote shots/%s.md (%d shots, %d s), post/lines/, %d image prompt file(s)" % (ep, len(rows), total, made))


def skill_blocks(aspect="9:16"):
    if not SKILL:
        die("the jimeng-drama skill was not found; it comes with jimeng-novel (see AGENTS.md, Setup), or set JIMENG_DRAMA_SKILL")
    ctpl = open(os.path.join(SKILL, "templates", "cast-character.photoreal.md"), encoding="utf-8").read()
    char_fixed = ctpl[ctpl.index("【交付形态】"):ctpl.index("【标志性身份特征·解剖坐标锚定】")].rstrip() + "\n"
    stpl = open(os.path.join(SKILL, "templates", "cast-scene.photoreal.md"), encoding="utf-8").read()
    vert = stpl[stpl.index("\n## 日·主机位\n"):]
    place_fixed = vert[vert.index("【交付形态】"):].rstrip() + "\n"
    if aspect == "16:9":                                # the same view from where I stand, in landscape
        place_fixed = (place_fixed.replace("9:16 竖版", "16:9 横版").replace("9:16 矩形", "16:9 矩形")
                       .replace("空间沿上下与前后展开，顶部与地面各占一段", "空间沿左右与前后展开，左右两侧各有具体陈设"))
    return char_fixed, place_fixed


def put_prompt(path, text):
    """Write a cast/ prompt file when it is missing or says something else than film.json now does: the file is
    made from film.json, so a description changed after `check` first wrote it reaches the image (film C's cold run
    deleted its prompts by hand to get there). -> 1 when written."""
    if os.path.isfile(path) and open(path, encoding="utf-8").read() == text:
        return 0
    if os.path.isfile(path):
        print("rewrote cast/%s: its description in film.json changed" % os.path.basename(path))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return 1


def write_image_prompts(film):
    """cast/<name>.md for every person, prop and place with an image still to be made, rewritten whenever its
    description changes (put_prompt). A place's first image is the view from where I stand (in the film's aspect);
    its other views are derived from that one."""
    d, made = film.d, 0
    os.makedirs(film.path("cast"), exist_ok=True)
    char_fixed = vert_fixed = None
    for alias, person in d["people"].items():
        path = film.path("cast", alias + ".md")
        if "body" not in person or all(os.path.isfile(film.path(p)) for p in person.get("images", {}).values()):
            continue
        if char_fixed is None:
            char_fixed, vert_fixed = skill_blocks(film.aspect)
        text = "# %s\n\n## 设定\n\n- 外观白描：%s\n- 音色简述（视频里逐字复用）：%s\n" % (alias, person["body"], person.get("voice", ""))
        text += "\n## 默认\n\n%s\n\n%s%s\n\n%s" % (d["styles"]["asset"], person["body"], MEDIA, char_fixed)
        for look, change in person.get("variants", {}).items():
            text += ("\n## %s\n\n%s\n\n{{%s}}是同一角色的基础形象，本图仍是同一个人。保留五官的辨识特征与身份标记；只把以下部分换成当前形象：%s"
                     "上文没有提到的部分与基础形象一致。\n\n%s" % (look, d["styles"]["asset"], alias, change, char_fixed))
        made += put_prompt(path, text)
    for alias, prop in (d.get("props") or {}).items():
        path = film.path("cast", alias + ".md")
        if not prop.get("body") or os.path.isfile(film.path(prop.get("image", ""))):
            continue
        text = "# %s\n\n## 设定\n\n- 道具白描：%s\n\n## 道具\n\n%s\n\n%s%s\n\n%s" % (
            alias, prop["body"], d["styles"]["asset"], prop["body"], MEDIA, PROP_FIXED)
        made += put_prompt(path, text)
    for alias, place in d["places"].items():
        path = film.path("cast", alias + ".md")
        if "block" not in place or all(os.path.isfile(film.path(v["image"])) for v in place.get("views", {}).values()):
            continue                                    # a prompt file is only needed for an image still to be made
        if vert_fixed is None:
            char_fixed, vert_fixed = skill_blocks(film.aspect)
        body = "".join(place["block"] + place.get("detail", [])) + MEDIA
        scene_style = next((sc.get("style") for sc in d["scenes"] if sc.get("place") == alias), None)
        style = d["styles"].get(place.get("style") or scene_style) or d["styles"].get("asset", "")
        master = place["master"]
        text = "# %s\n\n## 设定\n\n- 第一张图是%s看出去的%s（%s），其余朝向都从它派生。\n" % (
            alias, "从主人公所在位置" if film.camera == "first" else "从主机位", "横版" if film.wide else "竖版", master)
        for view, spec in place["views"].items():
            block = vert_fixed.replace("【视角与构图】\n", "【视角与构图】\n- " + spec["vantage"] + "\n") if spec.get("vantage") else vert_fixed
            lead_in = "" if view == master else ("{{%s}}是同一空间的母版画面：材质、光源方向、色调、年代与陈设保持一致，不新增母版里不存在的大件陈设。\n\n" % alias)
            text += "\n## %s\n\n%s\n\n%s%s\n\n%s" % (view, style, lead_in, body, block)
        made += put_prompt(path, text)
    return made


# ------------------------------------------------------------------ check
def own_parts(film, sc, sh, total):
    """-> [(what, characters)] that add up to a shot's own column in the shot table: everything in its prompt but the
    style line, the reference lines and the fixed blocks. The place block is shared by every shot in the place; only
    the shot's own layer is this shot's alone (it must reach two thirds of the floor by itself)."""
    d, place = film.d, film.d["places"][sc["place"]]
    layer = gate.count("".join(sh.get("setup", []) + [sh.get("track", ""), sh.get("ending", "")] + [st["text"] for st in sh["stages"]]))
    block = gate.count("".join(place["block"]))
    scene = gate.count(sc.get("when", "") + place.get("sound", "") + sc.get("tone", ""))
    hands = gate.count(sh.get("hands_note", ""))
    if film.camera != "third" and sh.get("hands_visible", True):
        described = d.get("hands", {}).get(sc.get("hands"), "")
        hands += 0 if described in gate.hands(film.project) else gate.count(described)
    parts = [("the place block", block), ("the scene line (when, the place's sound, tone)", scene),
             ("my hands (the scene's hands, hands_note)", hands), ("this shot's own layer", layer)]
    return parts + [("labels and the place's name", total - sum(n for _, n in parts))]


def cmd_check(film):
    bad = film.problems()
    for line in bad:
        print("film.json: " + line)
    if bad:
        print("check: %d failed" % len(bad))
        return 1
    cmd_build(film, quiet=True)
    floor = film.floor()
    args = [sys.executable, os.path.join(TOOLS, "check_shots.py"), film.project, film.episode, "--min", str(0 if film.engine == "h3" else floor)]
    legacy = [sh["id"] for _, sh, _ in film.shots() if "raw" in sh] if film.d.get("accepted") else []
    if legacy:                                          # a finished film keeps the shots written before the floor
        args += ["--exempt", ",".join(legacy)]
    to_make = [path for _, _, _, path, _ in missing_images(film)]
    if to_make:                                         # planned images are not there before `images --run`
        args += ["--pending", ",".join(to_make)]
    done = subprocess.run(args, capture_output=True, text=True)
    table = done.stdout
    m = re.search(r"; (\d+) failed\s*$", table, re.M)
    stops = int(m.group(1)) if m else (1 if done.returncode else 0)   # what the shot table counted, then every other stop
    sys.stdout.write(re.sub(r"; (\d+) failed(\s*)$", r"; \1 failed in the shot table\2", table, flags=re.M))
    sys.stdout.flush()
    sys.stderr.write(done.stderr)
    if film.engine == "h3":                             # the 8,000 rule counts the Chinese layer and the H3 prompt together
        import h3
        stops += bool(h3.gate(film))
    table_own = {m.group(1): int(m.group(2)) for m in re.finditer(r"(?m)^(S\d\d[a-z]?)\s+\d+\s+(\d+)\s", table)}
    for sc, sh, _ in film.shots():                      # what a short shot's own column is made of (film D's gap 9)
        if "raw" not in sh and sh["id"] in table_own and table_own[sh["id"]] < floor:
            print("%s: its %d = %s" % (sh["id"], table_own[sh["id"]], " + ".join(
                "%s %d" % (what, n) for what, n in own_parts(film, sc, sh, table_own[sh["id"]]))))
    for sc, sh, _ in film.shots():                      # the shared place block must not carry the shot
        if "raw" not in sh:
            own = gate.count("".join(sh.get("setup", []) + [sh.get("track", ""), sh.get("ending", "")] + [st["text"] for st in sh["stages"]]))
            if own < floor * 2 // 3:
                print("%s: only %d characters are about this shot itself (want %d or more beyond the place block)" % (sh["id"], own, floor * 2 // 3))
                stops += 1
    for alias, place in film.d["places"].items():       # a place still to be drawn needs its full description
        if any(not os.path.isfile(film.path(v["image"])) for v in place.get("views", {}).values()):
            own, need = gate.count("".join(place.get("block", []) + place.get("detail", []))), film.d.get("place_floor", 3000)
            print("place %-14s %6d  %s" % (alias, own, "pass" if own >= need else "under the floor of %d (block + detail)" % need))
            stops += own < need
    import tests.text_lock as text_lock                 # the series' text layers are locked
    drift, lock = text_lock.differences()
    for line in drift:
        print("text layers: " + line)
    titles = film.d.get("titles", {})
    want = TITLES[film.aspect]
    if any(titles.get(k, v) != v for k, v in want.items()):
        print("film.json: \"titles\" must stay %s: the title and date-line timings are locked for the series (series/text-styles.json)" % want)
        drift.append("titles")
    stops += len(drift)
    played = {}                                         # a cold open never replays: one take, one place in the cut
    for _, sh, _ in film.shots():
        take = sh.get("take", sh["id"])
        if take in played:
            print("%s plays the same footage as %s (%s.mp4): a cold open uses footage that does not come back later; give the "
                  "opening its own shot, or drop it (series/FORMAT.md, \"The hook\")" % (sh["id"], played[take], take))
            stops += 1
        played.setdefault(take, sh["id"])
    lengths = [sh["seconds"] for _, sh, _ in film.shots() if not is_insert(sh)]
    print("shots run %d to %d s, %.1f s on average (the rule: %s)"
          % (min(lengths), max(lengths), sum(lengths) / float(len(lengths)),
             "4 to 15 s, about 6 to 9 on average" if film.wide else "5 or more, about 10 on average"))
    if film.study_rules():
        stops += bool(study_checks(film))
    open_shots = [sh["id"] for _, sh, _ in film.shots() if film.shot_state(sh["id"])["status"] not in ("drafted", "accepted")]
    stops += bool(sound_report(film, binding=not open_shots))
    for fault in relay_faults(film):
        print(fault)
        stops += 1
    if legacy:
        print("note: %d older shot(s) of this finished film are exempt from the length floor (written before it existed)" % len(legacy))
    if to_make:
        print("note: %d reference image(s) are still to be made (after sign-off: film.py images --run)" % len(to_make))
    if not film.d.get("accepted"):
        for where, text, figure in unsourced_figures(film):
            print("%s: the figure 「%s」 is shown on screen (%s) but has no source in \"facts\"; add \"facts\": {\"%s\": \"<where it comes from>\"}"
                  % (where, figure, text, figure))
            stops += 1
    src = film.d.get("source")
    if src and os.path.isfile(film.path(src)):
        script = "".join(ch for ch in open(film.path(src), encoding="utf-8").read() if ch.isalnum())
        allowed = set(film.d.get("line_exceptions", []))
        for sc, sh, _ in film.shots():
            for part in film.subtitle_parts(sh):
                if "".join(ch for ch in part if ch.isalnum()) not in script and part not in allowed:
                    print("%s: line not in the script and not listed in line_exceptions: %s" % (sh["id"], part))
                    stops += 1
        stops += bool(script_lines_kept(film, open(film.path(src), encoding="utf-8").read()))
    # The one verdict: every stop above is counted, and the exit code says the same (film C: check printed nine
    # own-layer stops and exited 1 under a table that said "0 failed").
    print("check: %d failed" % stops)
    rc = 1 if stops else 0
    return rc


def metres(said, number, unit):
    """离镜头 + a number as written -> metres, or None when it cannot be read."""
    if number == "半":
        value = 0.5
    else:
        digits = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
        text = number.replace("点", ".")
        try:
            value = float(text)
        except ValueError:
            whole, _, frac = text.partition(".")
            if "十" in whole:
                tens, _, ones = whole.partition("十")
                n = digits.get(tens, 1 if tens == "" else None)
                m = digits.get(ones, 0 if ones == "" else None)
                value = None if n is None or m is None else n * 10 + m
            else:
                value = digits.get(whole) if len(whole) == 1 else None
            if value is not None and frac:
                if not all(ch in digits for ch in frac):
                    return None
                value += float("0." + "".join(str(digits[ch]) for ch in frac))
        if value is None:
            return None
    value = value / 100.0 if unit in ("公分", "厘米") else value
    return value - 0.15 if said == "不到" else value          # 不到一米: under a metre, so closer than about 1 m


def hands_touching(clause):
    """-> how many hands touch in this clause when mine and someone else's are both in it (0 when only one side is)."""
    if not CLASP.search(clause):
        return 0
    mine = 2 if MY_TWO.search(clause) else (1 if MY_ONE.search(clause) else 0)
    rest = LET_GO.sub("", MY_ONE.sub("", MY_TWO.sub("", clause)))
    if not mine or not THEIR_OWNER.search(rest):
        return 0
    theirs = 2 if re.search(r"双手|两只手", rest) else min(2, len(set(re.findall(r"右手|左手", rest))))
    return mine + theirs if theirs else 0


SIDES = ("左", "中", "右")
SIDE_WORDS = {"左": re.compile(r"(?<![他她的])左(?:前方|后方|手边|边|侧|面|首)|画面(?:中间)?偏?左"),
              "右": re.compile(r"(?<![他她的])右(?:前方|后方|手边|边|侧|面|首)|画面(?:中间)?偏?右")}
OFF_SCREEN_MOVE = re.compile(r"已经[^，。；]{0,12}?(?:挤|走|退|挪|移|站|坐|跑|绕|蹲|靠)[^，。；]{0,4}?(?:到|开|进|过|回)|(?:挤|走|退|挪|绕|跑)到了")


def scene_view(sc):
    """The view a scene's blocking sides are seen from: its "view", else its first shot's."""
    return sc.get("view") or next((sh.get("view") for sh in sc.get("shots", []) if sh.get("view")), None)


def blocking_states(sc):
    """-> {shot id: {person: entry}}: where everyone stands as each shot opens, the scene's "blocking" updated by every
    earlier shot's "state_after". An entry a shot's state_after changed carries "by": that shot's id."""
    now, out = {who: dict(e) for who, e in (sc.get("blocking") or {}).items()}, {}
    for sh in sc.get("shots", []):
        out[sh.get("id")] = {who: dict(e) for who, e in now.items()}
        for who, e in (sh.get("state_after") or {}).items():
            now[who] = dict(now.get(who, {}), **e, by=sh.get("id"))
    return out


def blocking_lines(sc, sh):
    """-> the lines the builder writes into a shot: where its people stand as it opens and, with "state_after", as it
    ends. The side is written only while the shot faces the scene's view; turned away, left and right swap."""
    state = blocking_states(sc).get(sh.get("id"), {})
    facing = (sh.get("view") or scene_view(sc)) == scene_view(sc)
    side = {"左": "画面左侧", "中": "画面中间", "右": "画面右侧"}

    def where(who, e):
        return "{{%s}}%s%s" % (who, e.get("spot", ""), "，在%s" % side[e["side"]] if facing and e.get("side") else "")
    out, here = [], [who for who in sh.get("people", {}) if who in state]
    if here:
        out.append("人物站位（这一段开始时；分镜里没有写到的移动，就一直站在这里不动）：%s。" % "；".join(where(w, state[w]) for w in here))
    after = [(who, dict(state.get(who, {}), **e)) for who, e in (sh.get("state_after") or {}).items()]
    if after:
        out.append("这一段结束时的人物站位：%s。" % "；".join(where(w, e) for w, e in after))
    return out


def position_jumps(sc, sh):
    """-> [(person, why)]: the shot's opening (人物的起始状态) puts someone on the other side of the frame, away from
    their spot, or says they already moved off screen, when no earlier shot's stage showed the move ("state_after").
    Film C's supervisor turned from her back to her side across S07/S08; film D's 老耿 was 已经挤到 the railing."""
    if not sc.get("blocking"):
        return []
    state = blocking_states(sc).get(sh.get("id"), {})
    shots = sc.get("shots", [])
    k = next(i for i, x in enumerate(shots) if x is sh)
    before = shots[k - 1].get("id") if k else None
    facing = (sh.get("view") or scene_view(sc)) == scene_view(sc)
    opening = "".join(x for x in sh.get("setup", []) if x.startswith("人物的起始状态")) or "".join(sh.get("setup", [])[:1])
    out = []
    for who in sh.get("people", {}):
        e = state.get(who)
        said = "。".join(c for c in re.split(r"[。；]", opening) if "{{%s}}" % who in c)
        if not e or not said:
            continue
        sides = [s for s, pat in SIDE_WORDS.items() if pat.search(said)]
        if facing and e.get("side") in SIDE_WORDS and len(sides) == 1 and sides[0] != e["side"]:
            out.append((who, "opens on the %s of the frame, but stands on the %s (%s)" % (sides[0], e["side"], e.get("by") or "blocking")))
        if e.get("at") and e["at"] not in said:
            out.append((who, "opens away from %s, where %s left them" % (e["at"], e.get("by") or "the blocking")))
        if OFF_SCREEN_MOVE.search(said) and e.get("by") != before:
            out.append((who, "has already moved when the shot opens (%s)" % OFF_SCREEN_MOVE.search(said).group(0)))
    for who in sh.get("state_after") or {}:
        if not any("{{%s}}" % who in st.get("text", "") for st in sh.get("stages", [])):
            out.append((who, "\"state_after\" moves them, but no stage of this shot shows them"))
    return out


def position_gate(film, sc, sh, clip, seconds):
    """Where the take's people are, measured (positions.py): "pass", "fail(<findings>)", or "unmeasured(…)" on a machine
    without macOS Vision. The findings, with times and frames, go to film.position_found for the review notes."""
    import positions
    names = list(sh.get("people", {}))
    if not names:
        film.position_found[sh["id"]] = []
        return "pass"
    text = positions.measure(clip, seconds)
    if text is None:
        return "unmeasured(no macOS Vision on this machine: look at where the people stand yourself)"
    shots = sc.get("shots", [])
    n = next(i for i, x in enumerate(shots) if x is sh)
    prev = prev_rows = None
    src = chain_source(sc, n)
    if sh.get("chain", not is_insert(sh)) and src:
        before = next(x for x in shots if x.get("id") == src)
        common = [who for who in names if who in before.get("people", {})]
        prev_clip = clip_of(film, before)
        if common and os.path.isfile(prev_clip):
            prev, prev_rows = before, positions.parse(positions.measure(prev_clip, seconds_of(prev_clip), tail_only=True), len(common))
    sides = None
    if (sh.get("view") or scene_view(sc)) == scene_view(sc):
        state = blocking_states(sc).get(sh["id"], {})
        sides = {who: state[who]["side"] for who in names if state.get(who, {}).get("side")} or None
    rate = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", clip],
                          capture_output=True, text=True).stdout.strip().split("/")
    fps = float(rate[0]) / float(rate[1]) if len(rate) == 2 and float(rate[1] or 0) else 24.0
    found = positions.findings(sh, positions.parse(text, len(names)), prev, prev_rows, sides, fps)
    film.position_found[sh["id"]] = found
    return "pass" if not found else "fail(%s)" % "; ".join("%s at %.2f s: %s" % (kind, t, what) for kind, t, _, what in found)


def unowned_grips(sh, names=()):
    """-> [(where, words, why)] for every must or stage sentence in which a hand other than mine grips or touches a person
    without naming whose hand it is, or without that person's arm written into the frame in the same stage. The hand is
    the last one the sentence names before the grip."""
    found = []
    parts = [("must", m, " ".join(st["text"] for st in sh.get("stages", []))) for m in sh.get("must", [])]
    parts += [("stage %d" % (k + 1), st["text"], st["text"]) for k, st in enumerate(sh.get("stages", []))]
    for where, text, context in parts:
        for sentence in re.split(r"[。；\n]", text):
            for m in GRIP.finditer(sentence):
                gripped = GRIPPED.search(sentence[m.end():])
                if not gripped:
                    continue
                who_re = WHO if not names else re.compile(WHO.pattern + "|" + "|".join(map(re.escape, names)))
                owners = [w for w in who_re.finditer(sentence) if w.start() < m.start()]
                who = owners[-1].group(0) if owners else ""
                words = sentence[max(0, m.start() - 16):m.end() + 8].strip("，")
                if who.startswith("主人公") or who.startswith("我"):
                    continue                                # my hand: its arm is the camera's
                if who and who == gripped.group("whom"):
                    continue                                # on the owner's own body: a key in his own palm, a string on
                                                            # his own wrist (film D's S07), not a hand on someone else
                if not who or NO_OWNER.match(who):
                    found.append((where, words, "say whose hand it is"))
                    continue
                name = OWNER.match(who).group(1) if OWNER.match(who) else who
                if not any(name in c for c in re.split(r"[。；\n]", context) if ARM_IN.search(c)):
                    found.append((where, words, "write %s's arm into the frame" % name))
    return found


MY_SLEEVE = re.compile(r"(?:主人公|我)[^，。；：]{0,14}?袖|袖口是|袖子是")


def names_my_sleeve(sh):
    """-> whether a shot's own words (hands_note, stages, ending) say what my sleeve is."""
    own = [sh.get("hands_note", ""), sh.get("ending", "")] + [st["text"] for st in sh.get("stages", [])]
    return any(MY_SLEEVE.search(c) for t in own for c in re.split(r"[，。；\n]", t))


def crowded_hands(sh):
    """-> the first clause of a shot in which more than two hands touch, or None."""
    for text in [st["text"] for st in sh.get("stages", [])] + [sh.get("ending", "")]:
        for clause in re.split(r"[。；\n]", text):
            if hands_touching(clause) > 2:
                return clause.strip()
    return None


def near_faces(sh):
    """-> [(metres, the words)] for every person the shot puts closer to the lens than NEAR_FACE."""
    found = []
    for part in [*sh.get("setup", []), *(st["text"] for st in sh.get("stages", [])), sh.get("ending", "")]:
        for clause in re.split(r"[。；\n]", part):
            if "{{" not in clause and "脸" not in clause:     # a prop held close is an insert, not a face
                continue
            for m in NEAR.finditer(clause):
                d = metres(*m.groups())
                if d is not None and d < NEAR_FACE:
                    found.append((d, m.group(0)))
            found += [(0.5, m.group(0)) for m in NEAR_WORDS.finditer(clause)]
    return found


def is_insert(sh):
    """An insert: a shot whose picture is cut in over part of a host shot while the host's sound and lines run on
    ("over": {"shot": "S12", "at": 3.4}, the host's take seconds). It costs no runtime and no density."""
    return isinstance(sh.get("over"), dict)


def chain_source(sc, n):
    """The shot a scene's shot n chains from: the nearest earlier shot that is not an insert (None for the first)."""
    for k in range(n - 1, -1, -1):
        if not is_insert(sc["shots"][k]):
            return sc["shots"][k]["id"]
    return None


def picture_of(text):
    """A stage's picture: its words without the spoken lines and the <sounds>."""
    return re.sub(r"<[^>]*>", "", SPEECH.sub("", text))


def told_events(film):
    """-> [(shot id, words, event)] for each turn event (TURN_EVENTS) a line announces that no shot shows: no stage of
    SHOW_MIN s or more, with no line over it, puts it in the picture, and "offscreen" does not name it."""
    off = film.d.get("offscreen") or {}
    shown = set()
    for _, sh, _ in film.shots():
        for st in sh.get("stages") or []:
            if st.get("seconds", 0) >= SHOW_MIN and not SPEECH.search(st.get("text", "")):
                pic = picture_of(st["text"])
                shown.update(name for name, _, seen in TURN_EVENTS if re.search(seen, pic))
    out, named = [], set()
    for _, sh, _ in film.shots():
        for _, words in sh.get("lines", []):
            text = words if isinstance(words, str) else "".join(words)
            for name, said, _ in TURN_EVENTS:
                if name not in shown and name not in off and name not in named and re.search(said, text):
                    named.add(name)
                    out.append((sh["id"], text, name))
    return out


def framing(sh):
    """-> (size class, angle) of the frame a shot settles on: from its ending, else the last such word of its camera
    line; None where neither says."""
    def find(text, table, last=False):
        hits = sorted((m.start(), name) for name, rx in table for m in re.finditer(rx, text))
        return (hits[-1] if last else hits[0])[1] if hits else None
    end, cam = sh.get("ending", ""), sh.get("camera", "")
    return (find(end, SIZES) or find(cam, SIZES, last=True), find(end, ANGLES) or find(cam, ANGLES, last=True))


ONE_ANGLE_SHARE, ONE_ANGLE_MIN = 0.7, 6      # one angle in 70% of the shots that state one, when 6 or more do
ANGLE_WORDS = {"down": "look down (俯视)", "up": "look up (仰视)", "level": "look level (平视)"}


def one_angle(film):
    """-> (angle, [ids], stated) when one camera angle covers ONE_ANGLE_SHARE or more of the shots that state one
    (framing(), the ending or the camera line), with ONE_ANGLE_MIN or more stating one; else None. Inserts are left out.
    The 2026-12-09 rehearsal got past the same-framing run by alternating close and medium while 7 of its 8 shots
    looked down ("all head turns from one spot"); film C used three angles, 5 of 10 level at most, and won shot design
    6/6; film B 8 of 14 level."""
    by = {}
    for _, sh, _ in film.shots():
        angle = None if is_insert(sh) else framing(sh)[1]
        if angle:
            by.setdefault(angle, []).append(sh["id"])
    stated = sum(len(v) for v in by.values())
    angle, ids = max(by.items(), key=lambda kv: len(kv[1])) if by else (None, [])
    return (angle, ids, stated) if stated >= ONE_ANGLE_MIN and len(ids) >= ONE_ANGLE_SHARE * stated else None


def same_framing(film):
    """-> ([(first id, last id, size, angle, count)] for runs of SAME_FRAMING_RUN or more shots in a row on one size
    class and angle, [ids that name no size or angle]). A shot that does not say breaks a run."""
    runs, unsaid, run = [], [], []
    for _, sh, _ in film.shots() + [(None, {"id": None}, None)]:
        f = framing(sh) if sh["id"] else (None, None)
        if sh["id"] and None in f:
            unsaid.append(sh["id"])
        if run and (None in f or f != run[0][1]):
            if len(run) >= SAME_FRAMING_RUN:
                runs.append((run[0][0], run[-1][0]) + run[0][1] + (len(run),))
            run = []
        if None not in f:
            run.append((sh["id"], f))
    return runs, unsaid


def climax_faults(film):
    """-> (climax shot id or None, [fault]). The climax is the shot marked "climax" (one line saying the beat); its
    beat is the stage marked "climax": true, else its longest stage. The beat must run CLIMAX_MIN s or more, and a
    cut on the take must keep it whole, in one piece, with no piece of the shot under FRAGMENT s."""
    marked = [sh for _, sh, _ in film.shots() if sh.get("climax")]
    if not marked:
        return None, []
    sh, out = marked[0], []
    if len(marked) > 1:
        out.append("%s are all marked \"climax\"; a film has one climax" % "、".join(x["id"] for x in marked))
    stages = sh.get("stages") or []
    if not stages:
        return sh["id"], out
    k = next((i for i, st in enumerate(stages) if st.get("climax") is True), max(range(len(stages)), key=lambda i: stages[i]["seconds"]))
    a = sum(st["seconds"] for st in stages[:k])
    b = a + stages[k]["seconds"]
    if stages[k]["seconds"] < CLIMAX_MIN:
        out.append("%s stage %d, the climax beat, runs %s s; give it %.0f s or more of one continuous stage" % (sh["id"], k + 1, stages[k]["seconds"], CLIMAX_MIN))
    pieces = cut_pieces(sh)
    if pieces:
        ends = [(p, sh["seconds"] if q is None else q) for p, q in pieces]
        short = [(p, q) for p, q in ends if q - p < FRAGMENT]
        if short:
            out.append("%s: the cut leaves the climax shot in fragments (%s s); keep it as pieces of %.0f s or more"
                       % (sh["id"], ", ".join("%.1f" % (q - p) for p, q in short), FRAGMENT))
        if not any(p <= a + 0.3 and q >= b - 0.3 for p, q in ends):
            out.append("%s: the cut does not keep the climax beat (stage %d, about %s-%s s of the take) whole in one piece"
                       % (sh["id"], k + 1, a, b))
    return sh["id"], out


REPEAT_MIN = 15          # characters: a sentence this long, written twice in one shot, is a repeat


def repeated_sentences(sh):
    """-> [(sentence, [where it is])] for every sentence of REPEAT_MIN characters or more (split after 。 and ；) that
    appears more than once in a shot's own layer: setup, track, stages, ending. The 2026-12-09 rehearsal reached the
    3,000-character floor in 7 of its 8 shots by repeating 83 to 105 characters of sentences word for word; AGENTS rule
    5 says never repeat sentences."""
    parts = [("setup", s) for s in sh.get("setup", [])] + [("track", sh.get("track", ""))] + \
        [("stage %d" % (k + 1), st.get("text", "")) for k, st in enumerate(sh.get("stages") or [])] + [("the ending", sh.get("ending", ""))]
    where = {}
    for name, text in parts:
        if not isinstance(text, str):
            continue
        for s in re.split(r"(?<=[。；])", text):
            s = s.strip()
            if len(re.sub(r"\s", "", s)) >= REPEAT_MIN:
                where.setdefault(s, []).append(name)
    return [(s, sorted(set(w), key=w.index) if len(set(w)) > 1 else [w[0] + " (twice)"]) for s, w in where.items() if len(w) > 1]


def hook_shot(film):
    """-> the id of the film's first shot, the hook: the first that is not an insert (an insert plays over a host
    that comes before it, so a film cannot open on one). Its head is kept unless it says "hold": "tail" or "none"."""
    return next((sh["id"] for _, sh, _ in film.shots() if not is_insert(sh)), None)


def silent_trims(film):
    """-> seconds the edit is sure to cut: every end stage with no line, not marked "silent" and not held, keeps
    SILENT_STAGE_MAX s (the film's first shot keeps its head). The silence around each spoken line is cut too, but how
    much is known only from the take."""
    cut, hook = 0.0, hook_shot(film)
    for sc, sh, _ in film.shots():
        if is_insert(sh):
            continue
        stages = sh.get("stages") or []
        if not stages or not film.subtitle_parts(sh):
            continue
        hold = sh.get("hold", "head" if sh["id"] == hook else "")
        ends = [(stages[0], hold not in ("head", "both"))]
        if len(stages) > 1:
            ends.append((stages[-1], hold not in ("tail", "both")))
        for st, trims in ends:
            if trims and not SPEECH.search(st.get("text", "")) and st.get("silent") not in SILENT_MARKS:
                cut += max(0.0, st.get("seconds", 0) - SILENT_STAGE_MAX)
    return cut


# My own torso or legs in frame: a sentence that names 主人公 and his own coat front, belly, legs or feet (the
# 2026-12-09 fresh-clone rehearsal opened my coat to show the sweater under it). Not "胸前": a hand or a tray goes
# there without my chest being seen. A sentence that keeps them out of frame (不入画) is the rule kept, not broken.
MY_BODY = re.compile(r"(主人公|自己)的?[^，。；“”]{0,8}?(前襟|衣襟|衣摆|下摆|肚子|大腿|膝盖|脚尖|鞋尖|裤腿)")
OUT_OF_FRAME = re.compile(r"不入画|不进画|不出现|看不到|不露")


def my_body(film):
    """-> [(shot id, the words)] for a sentence that puts my own torso or legs in the picture."""
    out = []
    for sc, sh, _ in film.shots():
        text = "".join(sh.get("setup", [])) + "".join(st.get("text", "") for st in sh.get("stages") or []) + sh.get("ending", "")
        for sentence in re.split(r"[。；]", SPEECH.sub("", text)):
            hit = "主人公" in sentence and not OUT_OF_FRAME.search(sentence) and MY_BODY.search(sentence)
            if hit and not ("自己" not in hit.group(0) and "主人公" not in hit.group(0)):
                out.append((sh["id"], hit.group(0)))
                break
    return out


def open_trims(film):
    """-> [(shot id, seconds of stage 1)] for every shot that opens a scene (the film's first excepted: it keeps its head)
    whose first stage has no line, is not marked "silent", and whose shot says no "hold": the edit will cut that picture
    to SILENT_STAGE_MAX s."""
    out, hook = [], hook_shot(film)
    for sc, sh, n in film.shots():
        if is_insert(sh):
            continue
        stages = sh.get("stages") or []
        if n == 0 and sh["id"] != hook and stages and "hold" not in sh and not SPEECH.search(stages[0].get("text", "")) \
                and stages[0].get("silent") not in SILENT_MARKS and stages[0].get("seconds", 0) > SILENT_STAGE_MAX:
            out.append((sh["id"], stages[0]["seconds"]))
    return out


def turn_faults(film):
    """-> (turn shot id or None, [(fault, made)]). The turn is the shot marked "turn" (one line saying what flips); its
    moment is the stage marked "turn": true, else the shot's first stage. From that stage's start to the shot's end as
    the edit plays it (a cut's out-point; a silent last stage the edit trims to SILENT_STAGE_MAX s unless it is marked
    "silent": "payoff" or the shot says "hold") the turn stays on screen TURN_SHOW_MIN s or more. made: the shot's take
    exists, so the fault can only be warned."""
    marked = [sh for _, sh, _ in film.shots() if sh.get("turn")]
    if not marked:
        return None, [("no shot is marked \"turn\": mark the shot where the story flips (the reveal, the reversal), one line "
                       "saying what flips, and \"turn\": true on its stage if it is not the first", False)]
    sh, out = marked[0], []
    made = film.shot_state(sh["id"])["status"] in ("drafted", "accepted")
    if len(marked) > 1:
        out.append(("%s are all marked \"turn\"; a film has one turn" % "、".join(x["id"] for x in marked), False))
    stages = sh.get("stages") or []
    if not stages:
        return sh["id"], out
    k = next((i for i, st in enumerate(stages) if st.get("turn") is True), 0)
    start, end = sum(st["seconds"] for st in stages[:k]), float(sh["seconds"])
    last = stages[-1]
    trimmed = sh.get("hold", "") not in ("tail", "both") and last.get("silent") not in SILENT_MARKS
    if trimmed and not SPEECH.search(last.get("text", "")):
        end -= max(0, last["seconds"] - SILENT_STAGE_MAX)
    pieces = cut_pieces(sh)
    if pieces and pieces[-1][1] is not None:
        end = min(end, pieces[-1][1])
    shown = end - start
    if shown < TURN_SHOW_MIN:
        out.append(("%s stage %d, the turn, stays on screen %.1f s to the cut; give it %.0f s or more from its start to the "
                    "shot's end (a longer stage, a stage after it, or a silent last stage marked \"silent\": \"payoff\" "
                    "so the edit keeps it). Film C's turn got 1 s; the references keep it a median 4.5 s"
                    % (sh["id"], k + 1, max(shown, 0), TURN_SHOW_MIN), made))
    return sh["id"], out


def silent_stages(sh):
    """-> [(stage number from 1, seconds, mark)] for every stage of a shot with no line spoken in it."""
    return [(k + 1, st.get("seconds", 0), st.get("silent")) for k, st in enumerate(sh.get("stages") or [])
            if not SPEECH.search(st.get("text", ""))]


def dead_air(film):
    """The plan's silence and density before any spend. -> (rc, notes): rc 1 when a shot still to be made holds a stage
    with no line longer than SILENT_STAGE_MAX s unmarked, or when silent stages are more than SILENT_SHARE_MAX of
    a plan not yet started (in a film already part made and over the share as a whole, of the shots still to make); a plan under MIN_CHARS_PER_MIN is a note with the seconds of silent action
    to cut (the cure is shorter silent action, never padding)."""
    rc, out, total, silent, chars, open_shots = 0, [], 0, 0, 0, 0
    open_total = open_silent = 0
    for _, sh, _ in film.shots():
        if is_insert(sh):                               # cut in over a line: no runtime, no silence of its own
            continue
        made = film.shot_state(sh["id"])["status"] in ("drafted", "accepted")
        open_shots += not made
        total += sh["seconds"]
        open_total += 0 if made else sh["seconds"]
        chars += sum(len(re.sub(r"\W", "", w)) for _, w in sh.get("lines", []))
        for k, secs, mark in silent_stages(sh):
            silent += secs
            open_silent += 0 if made else secs
            if mark is not None and mark not in SILENT_MARKS:
                out.append("%s stage %d: \"silent\" is hook or payoff, not %r" % (sh["id"], k, mark))
                rc = 1
            elif not made and secs > SILENT_STAGE_MAX and mark not in SILENT_MARKS:
                out.append("%s stage %d: %s s with no line; a stage without a line runs %.1f s at most (cut the action down, "
                           "or put a line in it), unless it is the hook or the payoff and says \"silent\": \"hook\" or \"payoff\""
                           % (sh["id"], k, secs, SILENT_STAGE_MAX))
                rc = 1
    if total:
        share = silent / float(total)
        open_share = open_silent / float(open_total) if open_total else 0
        if open_total and open_total < total and open_share > SILENT_SHARE_MAX and share > SILENT_SHARE_MAX:
            # a re-take in a film already made over the share (made under older rules): the shots still to make are
            # held to it on their own. A plan within the share is not: making its talkiest shots first (film C's S01,
            # 2026-12-07) leaves the rest over 15% of what is left without a second of silence added
            out.append("%d s of the %d s still to make is stages with no line (%d%%); keep it to %d%% or less: shorten the "
                       "silent action" % (open_silent, open_total, round(100 * open_share), round(100 * SILENT_SHARE_MAX)))
            rc = 1
        if share > SILENT_SHARE_MAX:
            binding = open_total == total
            out.append("%s%d s of %d s is stages with no line (%d%%); keep it to %d%% or less: shorten the silent action"
                       % ("" if binding else "note: ", silent, total, round(100 * share), round(100 * SILENT_SHARE_MAX)))
            rc = rc or (1 if binding else 0)
        rate = chars * 60.0 / total
        if rate < MIN_CHARS_PER_MIN:
            need = chars * 60.0 / MIN_CHARS_PER_MIN
            out.append("note: about %d spoken characters a minute as planned, under %d; cut about %d s of silent action "
                       "(stages with no line) rather than pad it: the film would run about %d s"
                       % (round(rate), MIN_CHARS_PER_MIN, round(total - need), round(need)))
    return rc, out


# A line heard twice: said live and carried by a phone or a speaker in the room (film C, S08: my 「到了。一号桌，正倒酒呢。」
# in the room and in 主管's phone). The video model gives a voice to a mouth it can see, so whoever is on screen mouths
# it; the line comes from off screen, and the stage says the listener's lips stay closed.
CARRIERS = r"手机|电话|听筒|对讲机|喇叭|扬声器|广播|音箱"
RELAYED = re.compile(r"(?:%s)[^。；“”]{0,12}?(?:传出|传来|响起|也传|里也|中也)" % CARRIERS)
LIPS_SHUT = re.compile(r"嘴(?:唇|巴)?[^，。；“”]{0,6}?(?:闭着|闭上|闭紧|合着|抿着|不动)|不张嘴|没有张嘴|不动嘴")


def relay_faults(film):
    """-> [fault] for shots not yet made: a stage that carries a line through a phone or speaker without saying so in
    "heard_through", and a declared one whose speaker is on screen or whose stage leaves the listener's lips free."""
    out = []
    for _, sh, _ in film.shots():
        if "raw" in sh or film.shot_state(sh["id"])["status"] in ("drafted", "accepted"):
            continue
        relay = sh.get("heard_through") or {}
        parts = [(who, part) for who, ps in sh.get("lines", []) for part in ([ps] if isinstance(ps, str) else ps)]
        alnum = lambda t: "".join(ch for ch in t if ch.isalnum())
        heard = [(k, alnum("".join(re.findall(r"“([^”]+)”", st["text"])))) for k, st in enumerate(sh.get("stages", []), 1)]
        if not relay:
            for k, st in enumerate(sh.get("stages", []), 1):
                if heard[k - 1][1] and RELAYED.search(st["text"]):
                    out.append("%s stage %d: a line is heard through a phone or speaker as well as live; name it in "
                               "\"heard_through\" ({\"<the line>\": \"<what carries it>\"}), so it comes from off screen "
                               "and nobody on screen mouths it (series/FORMAT.md, \"A line heard twice\")" % (sh["id"], k))
        for line, carrier in relay.items():
            mine = [(who, part) for who, part in parts if alnum(part) and alnum(part) in alnum(line)]
            if not mine:
                out.append("%s: \"heard_through\" names 「%s」, which is not one of this shot's lines" % (sh["id"], line))
                continue
            who = mine[0][0]
            if not (film.camera == "first" and who == LEAD) and who in (sh.get("people") or {}):
                out.append("%s: 「%s」 is heard through %s, so %s says it off screen; take them out of this shot's "
                           "\"people\", or let the line be heard once" % (sh["id"], line, carrier, who))
            stages = [k for k, said in heard if said and any(alnum(part) in said for _, part in mine)]
            if not stages:
                out.append("%s: 「%s」 (heard_through) is in no stage's quoted words" % (sh["id"], line))
            for k in stages:
                text = sh["stages"][k - 1]["text"]
                if not LIPS_SHUT.search(text):
                    out.append("%s stage %d: 「%s」 is also heard through %s; say that whoever is on screen keeps their lips "
                               "closed and still for the whole line (嘴唇一直闭着不动), or the model has them mouth it"
                               % (sh["id"], k, line, carrier))
    return out


def study_checks(film):
    """The rules a 16:9 film is held to (series/REFS.md, Step 2): hands at work, payoffs on a clock, pace and length,
    and a music bed the library can supply. -> 1 when one fails."""
    rc, first = 0, film.camera == "first"
    at, starts = 0, []
    for sc, sh, _ in film.shots():
        if not is_insert(sh):                           # an insert plays over its host: no time of its own
            starts.append((at, sh))
            at += sh["seconds"]
    total = at
    for sc in film.d["scenes"]:
        texts = {sh["id"]: " ".join(st["text"] for st in sh.get("stages", [])) for sh in sc.get("shots", []) if "raw" not in sh}
        if first:
            for sid, text in texts.items():
                sh = next(x for x in sc["shots"] if x["id"] == sid)
                made = film.shot_state(sid)["status"] in ("drafted", "accepted")   # a take already made is judged on the take
                crowd = None if made else crowded_hands(sh)
                if crowd:
                    print("%s: more than two hands touch at once (%s…); stage it as one hand over one fist, framed so the fingers "
                          "separate: four hands in a clasp came out as one fused knot" % (sid, crowd[:40]))
                    rc = 1
                era = film.d.get("hands", {}).get(sc.get("hands"), "")
                if not made and sh.get("hands_visible", True) and "袖" in era and not names_my_sleeve(sh):
                    print("%s: the shot's own words never say what my sleeve is; write it in \"hands_note\" (主人公的袖口是…, as in "
                          "the era's hands). The era block alone did not hold it: film B's S07-S10 came out with a bare "
                          "forearm and a cream sleeve" % sid)
                    rc = 1
                for where, clause, why in ([] if made else unowned_grips(sh, list(sh.get("people", {})))):
                    print("%s %s: a hand touches a person here (%s); %s, or don't stage the touch: a hand whose owner and "
                          "arm the frame doesn't show comes out as a third hand" % (sid, where, clause[:40], why))
                    rc = 1
                for who, why in ([] if made else position_jumps(sc, sh)):
                    print("%s: {{%s}} %s; open the shot where the scene's \"blocking\" has them, or show the move in a stage of "
                          "the shot before and record where it leaves them in that shot's \"state_after\"" % (sid, who, why))
                    rc = 1
                for d, words in ([] if made else near_faces(sh)):
                    print("%s: a face %.1f m from the lens (%s); keep a face about 1 m away or further: closer than that it "
                          "bulges whatever the lens, and reads as an action camera" % (sid, d, words))
                    rc = 1
                if not HAND.search(text) and not sh.get("hands_none") and not is_insert(sh):
                    print("%s: my hands do nothing in any stage; give them an action (take, give, press, sign, a handshake) "
                          "or say why not in \"hands_none\"" % sid)
                    rc = 1
        if texts and not any(TOUCH.search(t) for t in texts.values()) and not sc.get("interaction_none"):
            print("%s: no physical interaction with a person in this scene (a handshake, taking or giving, a touch); "
                  "write one into a stage, or say why not in the scene's \"interaction_none\"" % sc["id"])
            rc = 1
    payoffs = [(t, sh) for t, sh in starts if sh.get("payoff")]
    if not payoffs:
        print("no shot is marked \"payoff\": mark the shots where something turns, the first by 15 s")
        rc = 1
    else:
        if payoffs[0][0] > 15:
            print("the first payoff (%s) starts at %d s; it must start by 15 s" % (payoffs[0][1]["id"], payoffs[0][0]))
            rc = 1
        for (t0, a), (t1, b) in zip(payoffs, payoffs[1:]):
            if t1 - t0 > 20:
                print("%d s between the payoffs of %s and %s; there must be one at least every 20 s" % (t1 - t0, a["id"], b["id"]))
                rc = 1
        print("payoffs at %s s" % ", ".join("%d (%s)" % (t, sh["id"]) for t, sh in payoffs))
    quiet_rc, notes = dead_air(film)
    for line in notes:
        print(line)
    rc = rc or quiet_rc
    for sid, words, name in told_events(film):
        print("warning: %s says 「%s」 but no shot shows the %s: give it %d s or more of picture with no line over it, in a "
              "stage of its own or in an insert cut in over the line (\"over\", series/FILM.md), or name it in "
              "\"offscreen\" with why it stays off screen (film B: the bell was told, and every blind judge asked to see it)"
              % (sid, words, name, SHOW_MIN))
    climax, faults = climax_faults(film)
    for fault in faults:
        print("warning: %s (film B: the lamp stopping the blade came out as three fragments under 1.3 s, and every "
              "judge's first note was that the climax could not be read)" % fault)
    for sid, secs in open_trims(film):
        print("warning: %s opens its scene on %s s of picture with no line in stage 1, and the edit keeps %.1f s of it before "
              "the first word; say \"hold\": \"head\" to keep it all, or \"hold\": \"none\" to let it go (film C: the edit "
              "cut the broken glass that opened the film)" % (sid, secs, SILENT_STAGE_MAX))
    for fault, made in turn_faults(film)[1]:
        if made:
            print("warning: %s (its take is made: re-plan it only with a re-take)" % fault)
        else:
            print(fault)
            rc = 1
    if climax is None and any(sh.get("payoff") for _, sh, _ in film.shots()):
        print("note: no shot is marked \"climax\"; mark the one where the story turns most, so check can hold its beat "
              "to %.0f s or more of one readable shot" % CLIMAX_MIN)
    runs, unsaid = same_framing(film)
    for a, b, size, angle, count in runs:
        print("warning: %s to %s, %d shots in a row, settle on the same framing (%s, %s); change the size or the angle of "
              "one in the middle (film B's #4-#9 read as one shot)" % (a, b, count, size, angle))
    same = one_angle(film)
    if same:
        angle, ids, stated = same
        print("warning: %d of %d shots %s (%s); change the angle of some of them: one angle throughout reads as one "
              "shot repeated, however the sizes alternate (film C used three angles, and won shot design 6/6)"
              % (len(ids), stated, ANGLE_WORDS.get(angle, angle), "、".join(ids)))
    if unsaid:
        print("note: %s name%s no shot size or angle in the ending or the camera line (特写/近景/中景/全景, 平视/俯视/仰视); "
              "the variety check cannot see %s" % ("、".join(unsaid), "s" if len(unsaid) == 1 else "", "it" if len(unsaid) == 1 else "them"))
    early = sum(1 for t, _ in starts if t < 15)
    if early < 3:
        print("only %d shot(s) start in the first 15 s; the opening needs three or more (inserts are allowed)" % early)
        rc = 1
    if not 60 <= total <= 110:
        print("the film runs %d s as written; a 16:9 film runs 60 to 110 s" % total)
        rc = 1
    trimmed = silent_trims(film)
    if trimmed and 60 <= total and total - trimmed < 60:
        print("the edit cuts at least %.1f s of silent stages (an end stage with no line keeps %.1f s unless marked "
              "\"silent\" or held), so the cut runs %.1f s at most, under 60: mark or hold the silent action worth keeping, "
              "or write more" % (trimmed, SILENT_STAGE_MAX, total - trimmed))
        rc = 1
    elif trimmed:
        print("note: the edit cuts at least %.1f s of silent stages, so the cut runs %.1f s at most (less the silence "
              "around each line)" % (trimmed, total - trimmed))
    if first:
        for sid, said in my_body(film):
            print("warning: %s shows my own body (「%s」): only my hands and forearms come into frame, at its lower edge "
                  "(a first-person film never sees the protagonist; the image model draws a torso as someone else's)"
                  % (sid, said))
    mean = total / float(len(starts))
    if not 6 <= mean <= 9:
        print("note: shots average %.1f s; the aim is 6 to 9" % mean)
    if film.music_on():
        if not film.d.get("music"):
            print("no \"music\": give the stretches and their moods, {\"stretches\": [{\"from\": \"S01\", \"mood\": \"suspense\"}]}, "
                  "or \"music\": false for a film without a bed")
            rc = 1
        else:
            for st, problem in music_tracks(film, fetch=False):
                if problem:
                    print("music from %s: %s" % (st.get("from"), problem))
                    rc = 1
    return rc


def music_library():
    lib = env.music()
    if not lib:
        return "", []
    with open(os.path.join(lib, "catalog.json"), encoding="utf-8") as handle:
        return lib, [a for a in json.load(handle)["assets"] if a.get("kind") == "bgm"]


def lfs_pointer(path):
    try:
        with open(path, "rb") as handle:
            return handle.read(40).startswith(b"version https://git-lfs")
    except OSError:
        return True


def music_tracks(film, fetch=False):
    """-> [(stretch, problem or None)], each stretch given "file": the track it uses. A stretch names a "mood" (a folder
    of the library's bgm/) or a "track" (a path in the library, or in the project). The track of a mood is chosen
    by the film's title, so it stays the same from one cut to the next, and is long enough for its stretch when the
    library has one. With fetch, a track that is still a Git LFS pointer is fetched, that one file only."""
    lib, assets = music_library()
    lengths, at = {}, 0
    for _, sh, _ in film.shots():
        if is_insert(sh):                               # an insert plays over its host: no time of its own
            continue
        lengths[sh["id"]] = (at, sh["seconds"])
        at += sh["seconds"]
    stretches = film.d["music"]["stretches"]
    out = []
    for i, st in enumerate(stretches):
        st = dict(st)
        start = lengths.get(st.get("from"), (0, 0))[0]
        end = lengths[stretches[i + 1]["from"]][0] if i + 1 < len(stretches) and stretches[i + 1].get("from") in lengths else at
        need = end - start
        if st.get("track"):
            path = st["track"] if os.path.isabs(st["track"]) else (film.path(st["track"]) if os.path.isfile(film.path(st["track"])) else os.path.join(lib, st["track"]))
        elif not lib:
            out.append((st, "the music library is not found; set FILM_MUSIC_DIR to the clone of instl999/studio-drama-audio-library"))
            continue
        else:
            pool = sorted((a for a in assets if a.get("category") == st["mood"] or st["mood"] in a.get("moods", [])), key=lambda a: a["id"])
            if not pool:
                moods = sorted({a.get("category") for a in assets})
                out.append((st, "no track has the mood %r (moods: %s)" % (st["mood"], ", ".join(moods))))
                continue
            long_enough = [a for a in pool if a.get("duration_seconds", 0) >= need + 2] or pool
            pick = long_enough[int(sha(film.d.get("title", "") + "|%d" % i), 16) % len(long_enough)]
            path = os.path.join(lib, pick["path"])
        if fetch and lfs_pointer(path) and lib and path.startswith(lib):
            print("fetching the music track %s from the library (Git LFS, this file only)" % os.path.relpath(path, lib))
            subprocess.run(["git", "-C", lib, "lfs", "pull", "--include", os.path.relpath(path, lib)])
        st["file"], st["seconds"] = path, need
        problem = None
        if not os.path.isfile(path):
            problem = "track not found: %s" % path
        elif fetch and lfs_pointer(path):
            problem = "the track is still a Git LFS pointer (git -C %s lfs pull --include %s)" % (lib, os.path.relpath(path, lib))
        out.append((st, problem))
    return out


def sound_report(film, binding=True):
    """The measured sound of the latest cut, written by compose_episode.py next to it (out/<episode>.sound.json):
    the bed is there when music is on, the loudness is within 1 LU of the target, and no line is stepped on. While a
    shot is still to make (a re-take) that cut is going to be replaced, so its faults are notes, not a gate."""
    import glob
    found = sorted(glob.glob(film.path("out", film.episode + "*.sound.json")), key=os.path.getmtime)
    if not found:
        return 0
    path = found[-1]
    with open(path, encoding="utf-8") as handle:
        s = json.load(handle)
    rc = 0
    print("sound of %s: %s" % (s.get("cut"), s.get("summary")))
    lead = "sound: " if binding else "note: sound of the cut being replaced: "
    for fault in s.get("faults", []):
        print(lead + fault)
        rc = 1
    if film.music_on() and not s.get("bed", {}).get("present") \
            and not any("bed is audible" in x for x in s.get("faults", [])):
        print(lead + "music is on for this film, but the cut has no bed")
        rc = 1
    return rc if binding else 0


FIGURE = re.compile(r"[$¥￥]?\d[\d,，.]*\s*(?:万|亿|千|百)?\s*(?:元|块|美元|美金|刀|倍|%|％|股|克|斤|平|套)"
                    r"|[$¥￥]?\d[\d,，.]*\s*(?:万|亿)|[零一二两三四五六七八九十百千]+(?:万|亿)(?:元|块)?")


def unsourced_figures(film):
    """Money, prices, multiples and percentages on screen (title lines, date lines, narration) that "facts" does not
    source. Years and day counts are not figures. A number a character says is dialogue, not a figure on screen."""
    facts = film.d.get("facts") or {}
    shown = [("premise", line) for line in film.d.get("premise") or []]
    shown += [(sc.get("id", "?"), sc.get("date", "")) for sc in film.d.get("scenes", [])]
    shown += [(sh["id"], sh.get("narration", {}).get(k, {}).get("text", "")) for _, sh, _ in film.shots() for k in ("open", "close")]
    out = []
    for where, text in shown:
        for m in FIGURE.finditer(text or ""):
            figure = m.group(0).strip()
            if not any(figure in key or key in figure for key in facts):
                out.append((where, text, figure))
    return out


def script_lines_kept(film, script_text):
    """Every line the script gives a scene is in that scene's shots, in the script's words.
    "line_changes" in film.json lists the lines that were reworded on purpose, by scene and
    line number, so that the replaced words need not be repeated in the film file."""
    import intake
    _, found = intake.parse(script_text)
    scenes = film.d["scenes"]
    if len(found) != len(scenes):
        print("note: the script has %d scenes and the film %d, so lines were not matched scene by scene" % (len(found), len(scenes)))
        return 0
    changes = {(c["scene"], c["line"]): c["now"] for c in film.d.get("line_changes", [])}
    rc = 0
    for sc, src in zip(scenes, found):
        have = "".join(ch for sh in sc["shots"] for part in film.subtitle_parts(sh) for ch in part if ch.isalnum())
        for k, (who, said) in enumerate(src["lines"], 1):
            want = "".join(ch for ch in changes.get((sc["id"], k), said) if ch.isalnum())
            if want not in have:
                print("%s: line %d of the script is not in this scene's shots as written: %s%s" % (sc["id"], k, said, "" if (sc["id"], k) not in changes else " (changed to: %s)" % changes[(sc["id"], k)]))
                if (sc["id"], k) not in changes:
                    print("    if the words above are not all speech (a stage direction got in), or you reworded a real name, add to film.json: "
                          "\"line_changes\": [{\"scene\": \"%s\", \"line\": %d, \"now\": \"<the words actually spoken>\", \"why\": \"...\"}]" % (sc["id"], k))
                rc = 1
    return rc


# ------------------------------------------------------------------ budget and status
def missing_images(film):
    d, out = film.d, []
    for alias, person in d["people"].items():
        for look, path in person.get("images", {}).items():
            if not os.path.isfile(film.path(path)):
                out.append(("cast/%s.%s" % (alias, look), "%s#%s" % (alias, look), "16:9", path,
                            [] if look == "默认" else [(alias, person["images"]["默认"])]))
    for alias, place in d["places"].items():
        for view, spec in place.get("views", {}).items():
            if not os.path.isfile(film.path(spec["image"])):
                master = place.get("master")
                refs = [] if view == master else [(alias, place["views"][master]["image"])]
                out.append(("cast/%s.%s" % (alias, view), "%s#%s" % (alias, view), film.aspect, spec["image"], refs))
    for alias, prop in (d.get("props") or {}).items():
        if prop.get("image") and not os.path.isfile(film.path(prop["image"])):
            out.append(("cast/%s" % alias, "%s#道具" % alias, "16:9", prop["image"], []))
    return out


def cmd_budget(film):
    d = film.d
    seconds = sum(sh["seconds"] for _, sh, _ in film.shots())
    r = d.get("reroll_rate", 0.3)
    images = len(missing_images(film)) * PRICE["image"]
    routes = [
        ("sample", "480p samples, enlarged to 1080 in the edit", PRICE["draft"] * seconds * (1 + r)),
        # a 720p clip is a fresh take whatever was drafted before, so drafting first only adds cost
        ("720p", "generate straight at 720p, enlarge to 1080 in the edit (a film.json with no \"finish\")", PRICE["720p"] * seconds * (1 + r)),
        ("1080p", "draft all, then export the approved drafts", PRICE["draft"] * seconds * (1 + r) + PRICE["1080p"] * seconds),
        ("sample_up", "480p samples, every passed shot upscaled to 1080p by Jimeng (fast)", PRICE["draft"] * seconds * (1 + r) + PRICE["upscale"] * seconds),
        ("720p_up", "720p takes, every passed shot upscaled to 1080p by Jimeng (fast); the default: what intake writes",
         PRICE["720p"] * seconds * (1 + r) + PRICE["upscale"] * seconds),
    ]
    cap, spent = d.get("budget"), film.state.get("spent", 0)
    print("%d shots, %d s; %d image(s) still to make (%d credits); re-roll rate assumed %d%%"
          % (len(film.shots()), seconds, images // PRICE["image"], images, r * 100))
    if film.engine == "h3":
        import h3
        cfg = h3.config(film)
        minutes, yuan = h3.budget_line(film)
        used = h3.spent_yuan(film)
        print("  h3      about %6.1f yuan of GPU time (%d minutes of %s at %.2f yuan an hour, from the timings measured on 2026-11-13)  <- chosen"
              % (yuan, minutes, cfg.get("gpu"), float(cfg.get("price") or 0)))
        print("  GPU cap %s yuan, used so far %.2f; images still go through Jimeng: %d credits against a cap of %s"
              % (cfg.get("budget_yuan"), used, images, cap))
        if not cfg.get("budget_yuan") or used + yuan > float(cfg["budget_yuan"]):
            print("the H3 route has no GPU cap or is over it")
            return 1
        return 0 if not images or (cap is not None and spent + images <= cap) else 1
    for key, what, cost in routes:
        mark = "  <- chosen" if key == d.get("finish", DEFAULT_FINISH) else ""
        print("  %-9s about %6d credits  %s%s" % (key, round(cost + images), what, mark))
    chosen = dict((k, c) for k, _, c in routes)[d.get("finish", DEFAULT_FINISH)] + images
    print("cap %s, spent so far %d, this route needs about %d" % (cap if cap is not None else "not set", spent, round(chosen)))
    if cap is None:
        print("no cap yet: put the owner's number in \"budget\" in film.json once they have given one (nothing can be generated before that)")
        return 0
    if chosen > cap:
        print("the chosen route is over the cap")
        return 1
    return 0


def cmd_status(film):
    print("%-5s %-9s %5s %7s  %s" % ("shot", "state", "tries", "credits", "checks"))
    for _, sh, _ in film.shots():
        st = film.shot_state(sh["id"])
        checks = "; ".join("%s=%s" % kv for kv in sorted(st.get("checks", {}).items()))
        print("%-5s %-9s %5d %7d  %s" % (sh["id"], st["status"], st["tries"], st["credits"], checks))
    print("spent %d of %s" % (film.state.get("spent", 0), film.d.get("budget", "no cap")))
    if film.engine == "h3":
        import h3
        print("GPU time: %.2f of %s yuan" % (h3.spent_yuan(film), h3.config(film).get("budget_yuan", "no cap")))
    signed = film.state.get("signoff")
    print("shot list signed off %s: \"%s\"" % (signed["when"], signed["said"]) if signed else
          "shot list not signed off by the owner%s" % (" (film made before this rule)" if film.d.get("accepted") else ": nothing can be generated"))
    return 0


# ------------------------------------------------------------------ the owner's sign-off
def sha(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def shown(film):
    """What the owner is shown at the first stop, reduced to what must not change behind their back:
    the shots in order, each with its length, its words on screen and its full prompt; the title and
    date lines; and the prompt file of every image still to be made."""
    d = film.d
    model = MODELS[d.get("finish", DEFAULT_FINISH)]
    shots = {}
    for sc, sh, n in film.shots():
        words = film.subtitle_parts(sh) + [sh.get("narration", {}).get(k, {}).get("text", "") for k in ("open", "close")]
        text = film.prompt(sc, sh, n, model)
        if film.engine == "h3":
            import h3
            text += "\n" + h3.prompt(film, sc, sh, n)[0]
        shots[sh["id"]] = {"scene": sc["id"], "seconds": sh["seconds"], "words": sha("|".join(words)), "prompt": sha(text)}
    images = {}
    for key, section, _, _, _ in missing_images(film):
        name = section.split("#")[0]
        path = film.path("cast", name + ".md")
        images[name] = sha(open(path, encoding="utf-8").read()) if os.path.isfile(path) else ""
    return {"order": [sh["id"] for _, sh, _ in film.shots()], "shots": shots, "images": images,
            "titles": sha(json.dumps([d.get("premise"), [sc.get("date") for sc in d["scenes"]]], ensure_ascii=False))}


def not_signed_off(film, shots=None, images=None):
    """-> reasons why generation may not start; empty when the owner's sign-off covers it.
    shots / images: the shot ids and image names about to be made (None: all of them)."""
    signed = film.state.get("signoff")
    if not signed:
        return ["the shot list has not been signed off. Send the owner DECISIONS.md, shots/%s.md and the cast/ prompt files of "
                "the images to be made; when they say yes, record it: film.py approve PROJECT \"their words\"" % film.episode]
    now, out = shown(film), []
    if now["order"] != signed["order"]:
        out.append("shots were added, removed or reordered since the sign-off")
    if now["titles"] != signed["titles"]:
        out.append("the title or a date line changed since the sign-off")
    for sid in now["order"]:
        if shots is not None and sid not in shots:
            continue
        was, cur = signed["shots"].get(sid), now["shots"][sid]
        if was is None:
            continue
        if cur["words"] != was["words"]:
            out.append("%s: its lines or narration changed since the sign-off" % sid)
        elif (cur["prompt"], cur["seconds"]) != (was["prompt"], was["seconds"]) and not film.shot_state(sid)["tries"]:
            out.append("%s: rewritten since the sign-off and never shown" % sid)   # a fix to a failed take is allowed
    for name, digest in now["images"].items():
        if images is not None and name not in images:
            continue
        tried = any(k.startswith("cast/%s." % name) for k in film.state.get("images", {}))
        if signed["images"].get(name) != digest and not tried:
            out.append("image prompt for %s is new or changed since the sign-off" % name)
    return out


def cmd_approve(film, words):
    if not words.strip():
        die("approve needs the owner's own words, in quotes: it records their sign-off, it does not replace it")
    if cmd_check(film) != 0 and not film.d.get("accepted"):
        die("the film does not pass the gate, so there is nothing to sign off yet")
    film.state["signoff"] = dict(shown(film), when=time.strftime("%Y-%m-%d %H:%M"), said=words.strip(), **({"test": film.test} if film.test else {}))
    film.save_state()
    print("sign-off recorded for %d shots and %d image prompt file(s): \"%s\"" % (len(film.state["signoff"]["order"]),
                                                                              len(film.state["signoff"]["images"]), words.strip()))
    return 0


def refuse_unsigned(film, run, shots=None, images=None):
    """Stops a real run that the sign-off does not cover; on a dry run only says so."""
    why = not_signed_off(film, shots, images)
    if not why:
        return
    if run:
        die("nothing is generated before the owner has signed off on the shot list.\n  - " + "\n  - ".join(why))
    print("note: a real run would refuse: " + "; ".join(why))


# ------------------------------------------------------------------ talking to the generator
def bound(folder):
    """True when this folder (or one above it) is bound to a Jimeng canvas."""
    folder = os.path.abspath(folder)
    while True:
        if os.path.isfile(os.path.join(folder, ".jimeng", "config.json")):
            return True
        up = os.path.dirname(folder)
        if up == folder:
            return False
        folder = up


def bind(film):
    """A new film folder gets its own canvas the first time anything is made on Jimeng. Making a
    canvas costs nothing."""
    if bound(film.project):
        return True
    title = "".join(film.d.get("premise") or []) or os.path.basename(os.path.abspath(film.project))
    title = "%s %s" % (title, film.episode) if film.episode not in title else title
    done = subprocess.run(["jimeng-novel", "init", "--title", title[:40]], cwd=film.project, capture_output=True, text=True, timeout=120)
    if done.returncode != 0 or not bound(film.project):
        print("  could not make a Jimeng canvas for this film: %s" % (done.stdout + done.stderr).strip()[-200:])
        return False
    print("  made a Jimeng canvas for this film: %s" % title[:40])
    return True


def cli(film, args, timeout=180, tries=1):
    """Run jimeng-novel inside the project. -> (exit code, text). Read-only calls may be retried."""
    out = ""
    if args[:1] != ["init"] and not bound(film.project) and not bind(film):
        return 1, "this folder is not bound to a Jimeng canvas"
    for attempt in range(tries):
        try:
            done = subprocess.run(["jimeng-novel"] + args, cwd=film.project, capture_output=True, text=True, timeout=timeout)
            out = done.stdout + done.stderr
            if done.returncode == 0:
                return 0, out
        except subprocess.TimeoutExpired:
            out = "timed out after %d s" % timeout
        if attempt + 1 < tries:
            time.sleep(5 * (attempt + 1))
    return 1, out


def node_status(film, key):
    rc, out = cli(film, ["node", "list", "--key", key, "--json"], tries=3)
    try:                                                # the tool prints a note around the JSON
        items = json.JSONDecoder().raw_decode(out[out.index("{"):])[0]["data"]["items"]
        return items[0]["status"] if items else "missing"
    except (ValueError, KeyError, TypeError, IndexError):
        return "unknown"


def file_sha(path):
    digest = hashlib.sha1()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()[:16]


IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")


def ref_source(film, path):
    """-> what a --ref points at. A reference picture is uploaded once, as a JPEG of at most 1280 pixels, and
    reused by its asset id from then on (kept in state, keyed by the picture's content): sending the full
    PNGs with every shot timed out on a long run. Anything else, or a failed upload, goes as file:."""
    full = film.path(path)
    if not path.lower().endswith(IMAGE_EXT) or not os.path.isfile(full) or os.environ.get("FILM_REF_UPLOAD") == "0":
        return "file:" + path
    mark = file_sha(full)
    assets = film.state.setdefault("assets", {})
    if mark in assets:
        return "resource:" + assets[mark]
    small = film.path(".film", "refs", mark + ".jpg")
    os.makedirs(os.path.dirname(small), exist_ok=True)
    if not os.path.isfile(small):
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", full, "-vf",
                        "scale='min(1280,iw)':'min(1280,ih)':force_original_aspect_ratio=decrease", "-q:v", "3", small])
    if not os.path.isfile(small):
        return "file:" + path
    rc, out = cli(film, ["resource", "upload", "--file", os.path.relpath(small, film.project), "--wait", "60", "--json"], timeout=150, tries=2)
    m = re.search(r'"?asset_?[Ii]d"?\s*[:=]\s*"?([A-Za-z0-9_-]{6,})', out)
    if rc or not m:
        print("  note: could not upload %s once (%s); it goes with the request instead" % (path, (out.strip().splitlines() or ["no answer"])[-1][:100]))
        return "file:" + path
    assets[mark] = m.group(1)
    film.save_state()
    return "resource:" + m.group(1)


def ensure_node(film, key, kind, model, prompt_ref, params, refs):
    cmd = ["node", "create", "--key", key, "--type", kind, "--model", model, "--prompt-file", prompt_ref]
    for k, v in params:
        cmd += ["--param", "%s=%s" % (k, v)]
    for alias, path in refs:
        cmd += ["--ref", "%s=%s" % (alias, ref_source(film, path))]
    for attempt in range(3):
        rc, out = cli(film, cmd, timeout=600)
        if rc == 0 or "RESULT_READ_FAILED" in out:       # saved; only the read-back failed
            return True
        if node_status(film, key) not in ("missing", "unknown") and attempt:
            return True
        time.sleep(10)
    print("  could not create %s: %s" % (key, out.strip().splitlines()[-1][:160] if out.strip() else "no output"))
    return False


def run_node(film, key, out_dir, wait=540):
    """Submit once, then only look. -> (ok, credits)."""
    rc, out = cli(film, ["node", "run", "--key", key, "--wait", str(wait), "--out", out_dir], timeout=wait + 50)
    for _ in range(12):
        m = re.search(re.escape(key) + r"\s+成功\s+实扣\s+(\d+)", out)
        if m:
            if "node result" in out and "localPath" not in out and not re.search(re.escape(key) + r"\s+成功\s+实扣\s+\d+\s+\S+\.(mp4|png)", out):
                cli(film, ["node", "result", "--key", key, "--wait", "120", "--out", out_dir], timeout=200)
            return True, int(m.group(1))
        why = re.search(re.escape(key) + r"\s+(失败|failed).*", out) or re.search(r".*SUBMIT_REJECTED.*", out)
        if why:
            # the service's own reason (a content review, a rejected submit) goes in the log, where the retry is decided
            print("  %s did not come back: %s" % (key, why.group(0).strip()), flush=True)
            return False, 0
        rc, out = cli(film, ["node", "result", "--key", key, "--wait", "120", "--out", out_dir], timeout=200)   # never run again
    return False, 0


def cmd_images(film, run):
    todo = missing_images(film)
    if not todo:
        print("no images missing")
        return 0
    cap = film.d.get("budget")
    refuse_unsigned(film, run, shots=[])
    for key, section, ratio, path, refs in todo:
        cost = PRICE["image"]
        print("%-34s %s  %d credits%s" % (key, ratio, cost, "" if run else "  (dry run)"))
        if not run:
            continue
        if cap is None or film.state["spent"] + cost > cap:
            print("  stopping: the cap of %s would be passed" % cap)
            return 1
        name, look = section.split("#")
        if not ensure_node(film, key, "image", "seedream_5.5", "cast/%s.md#%s" % (name, look),
                           [("ratio", ratio), ("resolution", "1.5K")], refs):
            continue
        ok, credits = run_node(film, key, os.path.dirname(path) + "/", wait=240)
        film.state["spent"] += credits
        film.state["images"][key] = {"ok": ok, "credits": credits}
        film.save_state()
    return 0


def cmd_draft(film, only, run, keep=False):
    d = film.d
    if cmd_check(film) != 0 and not d.get("accepted"):
        die("the film does not pass the gate; fix film.json first")
    model = MODELS[d.get("finish", DEFAULT_FINISH)]
    cap = d.get("budget")
    todo = [sh["id"] for _, sh, _ in film.shots()
            if (sh["id"] in only if only else film.shot_state(sh["id"])["status"] not in ("drafted", "accepted"))]
    refuse_unsigned(film, run, shots=todo, images=[])
    waiting = missing_images(film)
    if waiting:
        print("%d reference image(s) are still to be made; shots cannot be generated without them: film.py images PROJECT --run" % len(waiting))
        if run:
            return 1
    if film.engine == "h3":
        import h3
        return h3.draft(film, only, run, keep, sys.modules[__name__])
    out_dir = "out/%s/" % film.episode
    os.makedirs(film.path(out_dir), exist_ok=True)
    for sc, sh, n in film.shots():
        sid, st = sh["id"], film.shot_state(sh["id"])
        if only and sid not in only:
            continue
        if not only and st["status"] in ("drafted", "accepted"):
            continue
        refs = film.refs(sc, sh, n, model)
        rate = PRICE["720p"] if model == "Seedance_2.5" else (PRICE["draft_with_video_ref"] if sh.get("previs") else PRICE["draft"])
        cost = rate * sh["seconds"]
        chain = [(a, p) for a, p, _ in refs if a in ("前段尾帧", "匹配帧")]
        note = ""
        if run:                                         # a shot cut short hands on the frame at its out-point
            for a, p in chain:
                src = sh["match_from"] if a == "匹配帧" else chain_source(sc, n)
                if cut_out(film, src) is not None and os.path.isfile(film.path("out", film.episode, src + ".mp4")):
                    last_frame(film, src)
        unmade = [(a, p) for a, p in chain if not os.path.isfile(film.path(p))]
        if unmade:
            prev = sh["match_from"] if unmade[0][0] == "匹配帧" else chain_source(sc, n)
            if not run:
                note = "  after %s" % prev
            elif not last_frame(film, prev):
                print("%s  waits for %s, which has no clip yet" % (sid, prev))
                continue
        print("%-4s %2ds  %4d credits  try %d of %d%s%s" % (sid, sh["seconds"], cost, st["tries"] + 1, MAX_TRIES, note, "" if run else "  (dry run)"))
        if not run:
            continue
        if st["tries"] >= MAX_TRIES:
            print("  stopping on %s: three tries used; it needs a person to look at it" % sid)
            continue
        if cap is None or film.state["spent"] + cost > cap:
            print("  stopping: the cap of %s would be passed (spent %d)" % (cap, film.state["spent"]))
            return 1
        key = "%s/%s" % (film.episode, sid)
        params = [("duration", sh["seconds"]), ("ratio", film.aspect)] + ([("resolution", "720p")] if model == "Seedance_2.5" else [])
        if not ensure_node(film, key, "video", model, "shots/%s.md#%s" % (film.episode, sid), params, [(a, p) for a, p, _ in refs]):
            continue
        ok, credits = run_node(film, key, out_dir)
        st["tries"] += 1
        st["credits"] += credits
        film.state["spent"] += credits
        st["status"] = "drafted" if ok else "failed"
        st.pop("checks", None)
        film.save_state()
        if ok:
            last_frame(film, sid)
            checks = qc_shot(film, sc, sh)
            if str(checks.get("position", "")).startswith("fail"):     # measured before anyone looks: a re-take, by the usual rule
                st["status"] = "failed"
                print("  %s: the people are not where they should be (%s); marked failed, see .film/qc/%s.md" % (sid, checks["position"][5:-1], sid))
            elif str(checks.get("position", "")).startswith("unmeasured"):
                print("  %s: positions not measured: this machine has no macOS Vision; look at where the people stand" % sid)
            film.save_state()
    return 0


def upscaled_clip(film, sh):
    return film.path("out", film.episode, UPSCALED, sh.get("take", sh["id"]) + ".mp4")


def seconds_of(clip):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip], capture_output=True, text=True).stdout
    try:
        return float(out.strip())
    except ValueError:
        return 0.0


def cmd_upscale(film, run):
    """Finishes "720p_up" and "sample_up": every shot that passed its look-through is enlarged to 1080p by Jimeng's
    fast upscaler (about 1 credit a second), once per take. Only passed takes are paid for, so a re-take never
    costs an upscale. compose --final then uses out/<episode>/up/."""
    d = film.d
    if d.get("finish", DEFAULT_FINISH) not in UPSCALE_FINISHES:
        die("upscale is for a film with \"finish\": \"720p_up\" or \"sample_up\" (passed shots enlarged to 1080p)")
    cap, todo, waiting = d.get("budget"), [], []
    for _, sh, _ in film.shots():
        st, clip = film.shot_state(sh["id"]), clip_of(film, sh)
        if not os.path.isfile(clip) or not str(st.get("checks", {}).get("look", "")).startswith("pass"):
            waiting.append(sh["id"])
            continue
        mark = file_sha(clip)
        if st.get("upscaled", {}).get("src") == mark and os.path.isfile(upscaled_clip(film, sh)):
            continue
        todo.append((sh, clip, mark))
    if waiting:
        print("not passed yet, so not upscaled: %s" % ", ".join(waiting))
    if not todo:
        print("nothing to upscale" if not waiting else "every passed shot is upscaled")
        return 0 if not waiting else 1
    if run:
        refuse_unsigned(film, run, shots=[], images=[])
    for sh, clip, mark in todo:
        st, dst = film.shot_state(sh["id"]), upscaled_clip(film, sh)
        cost = int(math.ceil(seconds_of(clip) * PRICE["upscale"]))
        print("%-4s upscale to 1080p  about %d credits%s" % (sh["id"], cost, "" if run else "  (dry run)"))
        if not run:
            continue
        if cap is None or film.state["spent"] + cost > cap:
            print("  stopping: the cap of %s would be passed (spent %d)" % (cap, film.state["spent"]))
            return 1
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isfile(dst):                         # the upscale of an earlier take
            os.makedirs(os.path.join(os.path.dirname(dst), "old"), exist_ok=True)
            os.replace(dst, os.path.join(os.path.dirname(dst), "old", "%s.%d.mp4" % (os.path.basename(dst)[:-4], int(time.time()))))
        out = ""
        for _ in range(3):                              # the same command again only looks it up; it does not resubmit
            rc, out = cli(film, ["upscale", "--video", os.path.relpath(clip, film.project), "--to", "1080p", "--mode", "fast",
                                 "--wait", "900", "--out", os.path.relpath(dst, film.project), "--json"], timeout=1000)
            if os.path.isfile(dst) or ("running" not in out and "处理中" not in out):
                break
        if not os.path.isfile(dst):
            print("  %s: the upscale did not come back: %s" % (sh["id"], (out.strip().splitlines() or ["no answer"])[-1][:160]))
            continue
        m = re.search(r"实扣\s*(\d+)", out)
        try:                                            # the JSON answer: what was deducted, and whether it was a lookup
            data = json.loads(out[out.index("{"):out.rindex("}") + 1]).get("data") or {}
        except ValueError:
            data = {}
        deducted = (data.get("credits") or {}).get("deducted")
        credits = int(deducted) if deducted is not None else 0 if data.get("cached") else int(m.group(1)) if m else cost
        st["credits"] += credits
        film.state["spent"] += credits
        marks = corner_logo(dst)
        if marks and not corner_logo(clip):             # the take is clean, so the mark came with the download
            os.makedirs(os.path.join(os.path.dirname(dst), "old"), exist_ok=True)
            os.replace(dst, os.path.join(os.path.dirname(dst), "old", "%s.marked.%d.mp4" % (os.path.basename(dst)[:-4], int(time.time()))))
            film.save_state()
            print("  %s: the upscale came back with Jimeng's watermark (%s), which its take does not have: the account is "
                  "probably not a member. Not used (moved to up/old/). Once it is, run this command again: it fetches the same "
                  "result and is not charged twice" % (sh["id"], ", ".join(marks)))
            continue
        st["upscaled"] = {"src": mark, "credits": credits}
        film.save_state()
        off = abs(seconds_of(dst) - seconds_of(clip))
        print("  done, %d credits%s" % (credits, "" if off <= 0.15 else "; its length differs from the take by %.2f s, look at it" % off))
    return 0


def cut_pieces(sh):
    """A shot's "cut" as a list of [in, out] pieces of its take: [in, out] is one piece, [[a, b], [c, d]] several (a dead
    hold inside the take dropped). -> None when the shot has no usable cut."""
    cut = sh.get("cut")
    if not isinstance(cut, list) or not cut:
        return None
    pieces = cut if isinstance(cut[0], list) else [cut]
    return pieces if all(isinstance(p, list) and len(p) == 2 for p in pieces) else None


def cut_out(film, sid):
    """The out-point of a shot's "cut" (its last piece), or None when the take plays to its end."""
    sh = next((s for _, s, _ in film.shots() if s["id"] == sid), {})
    return (cut_pieces(sh) or [[0, None]])[-1][1]


def last_frame(film, sid):
    """The frame the next shot chains from: the take's last frame, or the frame at its cut's out-point, so a fault
    cut away (a sleeve that changes colour at the end) is not handed on."""
    clip = film.path("out", film.episode, sid + ".mp4")
    out = film.path("out", film.episode, sid + ".last.png")
    if not os.path.isfile(clip):
        return False
    end = cut_out(film, sid)
    seek = ["-ss", "%.3f" % max(0.0, end - 0.05)] if end is not None else ["-sseof", "-0.15"]
    if os.path.isfile(out):
        os.remove(out)
    subprocess.run([FFMPEG, "-v", "error", "-y"] + seek + ["-i", clip, "-frames:v", "1", out])
    return os.path.isfile(out)


# ------------------------------------------------------------------ checking a clip
def clip_of(film, sh):
    return film.path("out", film.episode, sh.get("take", sh["id"]) + ".mp4")


def read_srt(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    stamp = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
    for block in re.split(r"\n\s*\n", open(path, encoding="utf-8-sig").read().strip()):
        m = stamp.search(block)
        if m:
            g = [int(x) for x in m.groups()]
            rows.append((g[1] * 60 + g[2] + g[3] / 1000.0, g[5] * 60 + g[6] + g[7] / 1000.0, block[m.end():].strip()))
    return rows


def pitch_of(clip, start, end):
    """Median pitch in Hz of a stretch of speech, by autocorrelation; None if too little voice."""
    import array
    raw = subprocess.run([FFMPEG, "-v", "error", "-ss", "%.2f" % start, "-t", "%.2f" % max(0.3, end - start), "-i", clip,
                          "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    data = array.array("h")
    data.frombytes(raw[:len(raw) // 2 * 2])
    rate, n, found = 8000, 320, []
    for i in range(0, len(data) - n, n // 2):
        x = data[i:i + n]
        mean = sum(x) / float(n)
        x = [v - mean for v in x]
        energy = sum(v * v for v in x)
        if energy / n < 300 * 300:
            continue
        best, best_lag = 0.0, 0
        for lag in range(rate // 300, rate // 70):
            ac = sum(x[j] * x[j + lag] for j in range(n - lag))
            if ac > best:
                best, best_lag = ac, lag
        if best_lag and best > 0.35 * energy:
            found.append(rate / float(best_lag))
    found.sort()
    return found[len(found) // 2] if len(found) >= 3 else None


# Jimeng's free-tier watermark: 「AI生成」 in a box at the top left and the 「即梦AI」 logo at the bottom right. A file
# fetched while the account is not a member comes back with it and no error (film C's S08 upscale, downloaded on
# 2026-12-09 in a lapse, carried it for 7.4 s of the first 1080p final). The masks are where a marked and a clean copy
# of that one upscale differ, on a 960x540 grid. Scores (logo pixels against the rest of the box, three frames,
# median): the marked S08 2.79 and 1.97; 55 clean takes, upscales and cuts of films A to C at most 0.21.
WATERMARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "watermark.jimeng.json")
MARK_SCORE = 1.0
MARK_CORNERS = {"tl": "top left 「AI生成」", "br": "bottom right 「即梦AI」"}


def corner_logo(clip):
    """-> the corners of a clip that carry Jimeng's watermark ([] when it is clean or cannot be read)."""
    m = json.load(open(WATERMARK, encoding="utf-8"))
    w, h = m["grid"]
    dur = seconds_of(clip) if os.path.isfile(clip) else 0
    frames = [subprocess.run([FFMPEG, "-v", "error", "-ss", "%.2f" % (dur * p), "-i", clip, "-frames:v", "1", "-vf",
                              "scale=%d:%d,format=gray" % (w, h), "-f", "rawvideo", "-"], capture_output=True).stdout
              for p in (0.2, 0.5, 0.8)] if dur else []
    found = []
    for k, (x0, y0, x1, y1) in m["boxes"].items():
        scores = []
        for g in frames:
            if len(g) < w * h:
                continue
            on, off = [], []
            for yy, row in enumerate(m["masks"][k]):
                for xx, c in enumerate(row):
                    (on if c == "1" else off).append(g[(y0 + yy) * w + x0 + xx])
            mean_off = sum(off) / len(off)
            spread = (sum((v - mean_off) ** 2 for v in off) / len(off)) ** 0.5
            scores.append((sum(on) / len(on) - mean_off) / (spread + 8))
        if scores and sorted(scores)[len(scores) // 2] >= MARK_SCORE:
            found.append(MARK_CORNERS[k])
    return found


def black_tail(clip, dur):
    """-> the second a clip starts fading to black at its end, or None. Both models sometimes close a
    clip on a fade-out; the series never does (no black tail, no end card by default), so such a take
    is failed and redone rather than cut into the film."""
    start = max(0.0, dur - 2.0)
    out = subprocess.run([FFMPEG, "-v", "error", "-ss", "%.2f" % start, "-i", clip, "-vf",
                          "fps=12,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
                         capture_output=True, text=True).stdout
    luma = [float(v) for v in re.findall(r"YAVG=([\d.]+)", out)]
    if len(luma) < 6 or max(luma[:6]) < 30 or luma[-1] >= 22:
        return None                                       # too short to tell, a dark shot throughout, or no black at the end
    top = max(luma[:6])
    first = next((i for i, v in enumerate(luma) if v < top * 0.6 and all(w < top * 0.6 for w in luma[i:])), None)
    return None if first is None else round(start + first / 12.0, 1)


def look_items(film, sc, sh, carriers=()):
    """-> the items of a clip's look-through checklist that every shot of its kind gets (.film/qc/<shot>.md)."""
    sid = sh["id"]
    sleeve = [c for c in re.split(r"[，。；]", film.d.get("hands", {}).get(sc.get("hands"), "")) if "袖" in c] \
        if film.camera == "first" and sh.get("hands_visible", True) else []
    always = (["主人公的脸、身体、腿、脚没有入画，只有手",
               "主人公的手（看大图 %s.big.jpg）：每只手五根手指，握法和受力自然，手指没有粘连、缺少、多出或弯成不可能的角度" % sid]
              if film.camera == "first" else []) + (
              ["主人公的袖口（看大图 %s.big.jpg 的开头、中间、结尾三张）：和这个年代写的一样：%s；没有露出光着的小臂，颜色没有变"
               % (sid, "；".join(sleeve))] if sleeve else []) + (
              ["能带字的东西（%s；看原尺寸 %s.full.jpg，不要只看小图）：上面没有能读出的字、数字或乱码"
               % ("、".join(carriers), sid)] if carriers else []) + [
              "画面里没有可读的文字、数字和真实品牌的标志", "说话的是该说话的人，嘴在动"] + [
              "「%s」从画外说、又从%s里传出来：这一句里画面上没有任何人的嘴在动，听的人嘴唇一直闭着" % (line, carrier)
              for line, carrier in (sh.get("heard_through") or {}).items()] + [
              "人物的长相、衣服和参考图一致", "场所和同一场的其他镜头一致", "最后一帧停在这一段写的结尾状态"]
    return always


# Action verbs (mine and other people's), counted per stage and kept beside the look-through verdict. A record, not a
# rule: on films B and C neither this count nor text density told the stages that came out wrong from the ones judges
# praised (2026-12-09), so qc keeps the counts until a film or two show whether failed takes cluster in busy stages.
ACTION_VERBS = ("拿起", "拿出", "拿着", "接过", "接住", "递给", "递过", "递到", "推开", "推到", "推过", "推回", "拉开", "拉住", "按住", "按在",
         "按下", "握住", "握紧", "抓住", "抓起", "攥紧", "攥住", "放下", "放回", "放到", "放在", "掏出", "伸出", "伸进", "伸过", "抬起",
         "抬到", "端起", "端着", "捏住", "捏起", "翻开", "翻过", "打开", "合上", "拍了", "拍在", "摸向", "摸到", "指向", "指着",
         "拨通", "拨了", "撕开", "折起", "叠好", "塞进", "塞到", "抽出", "倒进", "倒酒", "斟", "举起", "收回", "扶住", "压了压",
         "敲了", "擦掉", "擦了", "捧起", "松开", "扣上", "解开", "签下", "写下", "摆好", "挥了", "掀开", "接起", "挂断", "按亮",
         "转身", "站起", "坐下", "弯腰", "蹲下", "起身", "低头", "抬头", "点头", "摇头", "后退", "走开", "走近", "走到", "冲上")


def stage_actions(sh):
    """-> action verbs counted in each stage's picture text (quoted lines and <sounds> left out), as "n/n/n"."""
    out = []
    for st in sh.get("stages") or []:
        text = re.sub(r"<[^>]*>", "", SPEECH.sub("", st.get("text", "")))
        out.append(sum(text.count(v) for v in ACTION_VERBS))
    return "/".join(str(n) for n in out)


def qc_shot(film, sc, sh):
    """Machine checks for one clip: length, lines, the lead's pitch; plus a frame sheet and checklist."""
    sid, st = sh["id"], film.shot_state(sh["id"])
    clip = clip_of(film, sh)
    checks = st.setdefault("checks", {})
    checks["actions"] = stage_actions(sh)                # kept beside "look" (film.py review) for the rule-1 evidence
    if not os.path.isfile(clip):
        checks["clip"] = "missing"
        return checks
    checks.pop("clip", None)
    dur = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                               capture_output=True, text=True).stdout.strip() or 0)
    checks["length"] = "pass" if abs(dur - sh["seconds"]) <= 0.3 else "fail(%.1fs)" % dur
    fade = black_tail(clip, dur)
    checks["tail"] = "pass" if fade is None else "fail(fades to black from %.1fs)" % fade
    marks = corner_logo(clip)
    checks["position"] = position_gate(film, sc, sh, clip, dur)
    checks["mark"] = "pass" if not marks else "fail(Jimeng's watermark: %s; fetch it again once the account is a member)" % ", ".join(marks)
    name = sh.get("take", sid)
    srt = film.path("post", "srt", name + ".srt")
    os.makedirs(os.path.dirname(srt), exist_ok=True)
    parts = film.subtitle_parts(sh)
    if parts:
        sound = film.path("post", "audio", name + ".m4a")      # only the sound goes up: a clip is 3-8 MB, its sound 60 KB
        os.makedirs(os.path.dirname(sound), exist_ok=True)
        done = subprocess.run([FFMPEG, "-v", "error", "-y", "-i", clip, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "aac", "-b:a", "48k", sound])
        heard = sound if done.returncode == 0 and os.path.isfile(sound) else clip
        rc, out = cli(film, ["transcribe", os.path.relpath(heard, film.project), "--text-file", "post/lines/%s.txt" % sid,
                             "--srt", os.path.relpath(srt, film.project), "--wait", "150"], timeout=240, tries=2)
        m = re.search(r"(\d+) 行对上，(\d+) 行没对上，(\d+) 段多出来的语音", out)
        digits = str.maketrans("0123456789", "零一二三四五六七八九")      # the recogniser writes numbers out
        said = "".join(c for c in "".join(parts) if c.isalnum()).translate(digits)
        # speech that repeats a line (a line heard twice, live and through a phone: "heard_through") is not extra
        extras = [e for e in re.findall(r"多出来的语音 \[[^\]]*\] (.+?)（", out)
                  if not all(ch in NOISE for ch in e) and "".join(c for c in e if c.isalnum()).translate(digits) not in said]
        if not m:
            checks["lines"] = "unknown"
        elif int(m.group(2)):
            checks["lines"] = "fail(%s missing)" % m.group(2)
        else:
            checks["lines"] = "pass" if not extras else "extra(%s)" % "、".join(extras)[:40]
    else:
        checks["lines"] = "none"
    mine = [p for speaker, ps in sh.get("lines", []) if speaker == LEAD for p in ([ps] if isinstance(ps, str) else ps)]
    pitches = [pitch_of(clip, a, b) for a, b, text in read_srt(srt) if text in mine and b - a >= 0.5]
    pitches = sorted(p for p in pitches if p)
    if pitches:
        checks["pitch"] = int(round(pitches[len(pitches) // 2]))
    qc_dir = film.path(".film", "qc")
    os.makedirs(qc_dir, exist_ok=True)
    n = max(1, int(dur))
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", clip, "-vf", "fps=1,scale=216:-1,tile=%dx1" % n, "-frames:v", "1",
                    "-fps_mode", "passthrough", os.path.join(qc_dir, sid + ".png")])
    # three large frames (start, middle, end): big enough to count fingers and read a ribbon
    big = [0.3, dur / 2.0, max(0.3, dur - 0.3)]
    subprocess.run([FFMPEG, "-v", "error", "-y"] + [a for t in big for a in ("-ss", "%.2f" % t, "-i", clip)] + [
                    "-filter_complex", "".join("[%d:v]scale=640:-2,trim=end_frame=1[b%d];" % (i, i) for i in range(3))
                    + "[b0][b1][b2]hstack=inputs=3", "-frames:v", "1", "-q:v", "3", os.path.join(qc_dir, sid + ".big.jpg")])
    # anything that can carry print (a prop, a drawing, a screen, a label): the same three frames at full size,
    # because digits and pseudo-characters that pass at sheet size are readable in the delivered frame
    carriers = print_carriers(sh)
    if carriers:
        subprocess.run([FFMPEG, "-v", "error", "-y"] + [a for t in big for a in ("-ss", "%.2f" % t, "-i", clip)] + [
                        "-filter_complex", "".join("[%d:v]trim=end_frame=1[f%d];" % (i, i) for i in range(3))
                        + "[f0][f1][f2]vstack=inputs=3", "-frames:v", "1", "-q:v", "2", os.path.join(qc_dir, sid + ".full.jpg")])
    always = look_items(film, sc, sh, carriers)
    found = film.position_found.pop(sid, None)
    where = ("\n站位（量出来的，film.py qc）：\n%s\n" % ("\n".join("- %.2f s（第 %d 帧）%s %s" % (t, frame, kind, what) for kind, t, frame, what in found)
                                                    or "- 没有问题") if found is not None else
             "\n站位（量出来的）：没有量，这台机器没有 macOS Vision；自己看人站在哪\n")
    with open(os.path.join(qc_dir, sid + ".md"), "w", encoding="utf-8") as handle:
        handle.write("# %s 看图清单\n\n图：%s.png（一秒一格）\n\n必须有：\n%s\n\n不能有：\n%s\n\n每条都要看：\n%s\n%s"
                     % (sid, sid, "\n".join("- " + x for x in sh.get("must", [])) or "- （没写）",
                        "\n".join("- " + x for x in sh.get("must_not", [])) or "- （没写）", "\n".join("- " + x for x in always), where))
    return checks


PRINT_WORDS = ("图纸", "施工图", "纸条", "尺子", "屏幕", "手机", "标签", "招牌", "牌子", "令牌", "书页", "信封", "报纸", "证件", "票据", "本子", "文件", "合同", "匾额", "横幅",
               "钞票", "纸币", "表盘", "钟面", "当票", "收据", "账本", "名单", "奖状", "证书")


def print_carriers(sh):
    """What in a shot can carry print: its props, and the print-carrying things its own text names."""
    text = "".join(sh.get("setup", [])) + "".join(st.get("text", "") for st in sh.get("stages", [])) + sh.get("ending", "")
    found = list(sh.get("props", []))
    found += [w for w in PRINT_WORDS if w in text and not any(w in f for f in found)]
    return found


def cmd_qc(film, only):
    for sc, sh, _ in film.shots():
        if only and sh["id"] not in only:
            continue
        checks = qc_shot(film, sc, sh)
        print("%-4s %s" % (sh["id"], "  ".join("%s=%s" % kv for kv in sorted(checks.items()))))
    film.save_state()
    pitches = sorted(st["checks"]["pitch"] for st in film.state["shots"].values() if isinstance(st.get("checks", {}).get("pitch"), int))
    if len(pitches) >= 3:
        mid = pitches[len(pitches) // 2]
        off = [sid for sid, st in film.state["shots"].items()
               if isinstance(st.get("checks", {}).get("pitch"), int) and abs(st["checks"]["pitch"] - mid) > 0.35 * mid]
        print("the lead's voice sits around %d Hz%s" % (mid, "; listen to: " + ", ".join(sorted(off)) if off else "; no shot stands out"))
    print("frame sheets and checklists are in .film/qc/ ; record each look-through with: film.py review PROJECT SHOT pass|fail [why]")
    return 0


def cmd_review(film, sid, verdict, why):
    if verdict not in ("pass", "fail"):
        die("review takes pass or fail")
    st = film.shot_state(sid)
    st.setdefault("checks", {})["look"] = verdict + ("(%s)" % why if why else "")
    st["status"] = "accepted" if verdict == "pass" else "failed"
    st["reviewed_at"] = time.time()
    film.save_state()
    print("%s: %s" % (sid, st["checks"]["look"]))
    return 0


# ------------------------------------------------------------------ the edit
def narration_window(text, where, seconds):
    hold = max(1.3, len(text) * 0.2 + 0.5)
    return [0.1, round(0.1 + hold, 2)] if where == "open" else [round(seconds - 0.1 - hold, 2), round(seconds - 0.1, 2)]


def scene_into(film, shots, i):
    """How shot i comes in (16:9): "cut", "dissolve" or "match". Inside a scene it is a cut; a scene's own "into"
    wins; otherwise a scene comes in on a dissolve when its date line changes, and on a cut when it does not."""
    sc, sh, n = shots[i]
    if not film.wide or i == 0 or n > 0:
        return "cut"
    return sc.get("into") or ("dissolve" if sc["date"] != shots[i - 1][0]["date"] else "cut")


def trim_rule(film, shots, i):
    """The silent picture a 16:9 shot loses in the edit: at most TRIM_PAD s is kept before the first word and after
    the last (more where a dissolve overlaps). An end written as silent action (its first or last stage has no spoken
    words) keeps SILENT_STAGE_MAX s, all of it only when that stage is marked "silent": "hook" or "payoff", or the
    shot says "hold". The film's first shot keeps its head unless it says "hold": "tail" or "none"."""
    sc, sh, n = shots[i]
    if not film.wide or not film.subtitle_parts(sh):
        return None
    stages = sh.get("stages") or []
    spoken = [bool(SPEECH.search(st["text"])) for st in stages]
    marked = [st.get("silent") in SILENT_MARKS for st in stages]
    hold = sh.get("hold", "head" if sh["id"] == hook_shot(film) else "")     # the hook keeps its head
    head = hold not in ("head", "both") and (not stages or spoken[0] or not marked[0])
    tail = hold not in ("tail", "both") and (not stages or spoken[-1] or not marked[-1])
    if not (head or tail):
        return None
    # silent action that is not the hook or the payoff keeps at most SILENT_STAGE_MAX s before the first word
    pad_in = (TRIM_PAD if not stages or spoken[0] else SILENT_STAGE_MAX) + (DISSOLVE if scene_into(film, shots, i) == "dissolve" else 0)
    pad_out = (TRIM_PAD if not stages or spoken[-1] else SILENT_STAGE_MAX) + \
        (DISSOLVE if i + 1 < len(shots) and scene_into(film, shots, i + 1) == "dissolve" else 0)
    return {"head": head, "tail": tail, "pad_head": pad_in, "pad_tail": pad_out}


def build_plan(film, final, out_name=None):
    d, ep = film.d, film.episode
    shots = [x for x in film.shots() if not is_insert(x[1])]    # an insert is cut in over its host, not an item
    items, first_item, host_items = [], {}, {}
    narrate = not film.wide or d.get("narration_lines") is True        # 16:9 films draw no narration lines unless asked
    sfx_dir, missing_sfx = film.path("post", d["sfx_dir"]) if d.get("sfx_dir") else env.sfx(), []
    for i, (sc, sh, _) in enumerate(shots):
        item = {"clip": sh.get("take", sh["id"]), "scoreboard": sc["date"], "bar": film.subtitle_parts(sh)}
        if scene_into(film, shots, i) == "dissolve":
            item["into"] = "dissolve"
        trim = trim_rule(film, shots, i)
        if trim:
            item["trim_silence"] = trim
        pieces = cut_pieces(sh) or []
        if pieces:                                      # a fixed in/out point (a fault cut away), before the silence rule
            item["trim"] = list(pieces[0])
        if film.music_on() and sh.get("payoff"):
            item["lift"] = True
        narr = []
        for where in ("open", "close") if narrate else ():
            entry = sh.get("narration", {}).get(where)
            if entry:
                narr.append({"t": entry.get("t") or narration_window(entry["text"], where, sh["seconds"]), "text": entry["text"],
                             "color": "white", "strip": True, "duck": False})
        if narr:
            item["inpic"] = narr
        sfx = [dict(e) for e in sh.get("sfx", [])]
        if i + 1 < len(shots) and shots[i + 1][0]["date"] != sc["date"]:
            if film.wide:                               # placed by make_cues from the end of the trimmed picture
                sfx.append({"from_end": 0.29, "file": "scoreboard-click.mp3", "gain_db": -12})
            else:
                sfx.append({"t": round(sh["seconds"] - 0.29, 2), "file": "scoreboard-click.mp3", "gain_db": -12})
        for entry in [e for e in sfx if not os.path.isfile(os.path.join(sfx_dir, e["file"]))]:
            if entry["file"] not in missing_sfx:
                missing_sfx.append(entry["file"])
            sfx.remove(entry)
        first_item[sh["id"]] = len(items)
        if len(pieces) > 1:                             # a take in pieces: each piece shows only the lines inside it
            item["piece"] = True
            items.append(item)
            for a, b in pieces[1:]:
                item = {k: v for k, v in item.items() if k not in ("into", "lift", "inpic", "sfx")}
                item["trim"] = [a, b]
                items.append(item)
            item = items[-1]
        if sfx:
            item["sfx"] = sfx
        if len(pieces) <= 1:
            items.append(item)
        host_items[sh["id"]] = list(range(first_item[sh["id"]], len(items)))
    for _, ins, _ in film.shots():                      # the insert's picture over the piece of the host it lands in
        if not is_insert(ins):
            continue
        at = ins["over"]["at"]
        spans = [(k, items[k].get("trim") or [0, None]) for k in host_items.get(ins["over"]["shot"], [])]
        fits = [k for k, (a, b) in spans if a <= at and (b is None or at < b)]
        if not fits:
            die("%s: \"over\" puts it at %s s of %s, which the cut of %s does not keep" % (ins["id"], at, ins["over"]["shot"], ins["over"]["shot"]))
        lo, hi = (cut_pieces(ins) or [[0, None]])[0]
        items[fits[0]].setdefault("cutaway", []).append({"clip": ins.get("take", ins["id"]), "at": at, "trim": [lo, hi]})
    card = d.get("end_card")
    clips = ep + ("/" + UPSCALED if final and d.get("finish") in UPSCALE_FINISHES else "")   # the final cut of an upscaled film: the 1080p takes
    if card:
        end = film.path("out", clips, "END.mp4")
        if not os.path.isfile(end):
            subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=%s:r=24:d=%s" % ("960x540" if film.wide else "540x960", card.get("seconds", 2)),
                            "-pix_fmt", "yuv420p", end])
        items.append({"clip": "END", "scoreboard": card.get("text", ""), "bar": []})
    name = out_name or (ep + (".mp4" if final else ".draft.mp4"))
    locked = TITLES[film.aspect]                        # locked: series/text-styles.json
    plan = {"cues": "%s.cues.json" % ep, "output": "../out/" + name, "notice": d["notice"], "premise": d["premise"],
            "layout": "wide" if film.wide else "full", "loudness_lufs": LOUDNESS[film.aspect],
            "premise_seconds": locked["premise_seconds"], "scoreboard_seconds": locked["date_seconds"],
            "clips": "../out/%s" % clips, "srt": "srt", "sfx": sfx_dir, "items": items,
            "grade": d.get("grade", "film")}           # the series grade unless the film says "none" (series/FILM.md)
    if film.test:
        plan["_test"] = film.test
    if film.music_on() and d.get("music"):
        beds = []
        ids = [sh["id"] for _, sh, _ in shots]
        for st, problem in music_tracks(film, fetch=True):
            if problem:
                die("music from %s: %s" % (st.get("from"), problem))
            beds.append({"file": st["file"], "from": first_item[st["from"]] if st["from"] in first_item else ids.index(st["from"])})
        plan["music"] = beds
    if missing_sfx:
        print("note: no sound file for %s in %s; the cut is made without %s" % (", ".join(missing_sfx), sfx_dir, "it" if len(missing_sfx) == 1 else "them"))
    os.makedirs(film.path("post"), exist_ok=True)
    with open(film.path("post", ep + ".plan.json"), "w", encoding="utf-8") as handle:
        json.dump(plan, handle, ensure_ascii=False, indent=1)
    return film.path("post", ep + ".plan.json")


def cmd_compose(film, final, out_name):
    if final and film.d.get("finish") in UPSCALE_FINISHES:
        missing = [sh["id"] for _, sh, _ in film.shots() if not os.path.isfile(upscaled_clip(film, sh))]
        if missing:
            die("the final cut uses the 1080p takes; not upscaled yet: %s (film.py upscale PROJECT --run)" % ", ".join(missing))
    if final:                                           # a watermarked file never reaches the owner
        marked = [(sh["id"], corner_logo(upscaled_clip(film, sh) if film.d.get("finish") in UPSCALE_FINISHES else clip_of(film, sh)))
                  for _, sh, _ in film.shots()]
        marked = ["%s (%s)" % (sid, ", ".join(m)) for sid, m in marked if m]
        if marked:
            die("the final cut would carry Jimeng's watermark: %s. Fetch those files again once the account is a member "
                "(upscale --run looks the result up; it is not charged twice)" % "; ".join(marked))
    for sc, sh, _ in film.shots():
        name = sh.get("take", sh["id"])
        if not os.path.isfile(clip_of(film, sh)):
            die("no clip for %s (out/%s/%s.mp4)" % (sh["id"], film.episode, name))
        if film.subtitle_parts(sh) and not os.path.isfile(film.path("post", "srt", name + ".srt")):
            die("no speech timing for %s: run film.py qc first" % sh["id"])
    plan = build_plan(film, final, out_name)
    for tool, arg in (("make_cues.py", plan), ("compose_episode.py", film.path("post", film.episode + ".cues.json"))):
        rc = subprocess.run([sys.executable, os.path.join(TOOLS, tool), arg]).returncode
        if rc:
            return rc
    return sound_report(film)


# ------------------------------------------------------------------ paper animatic
def cmd_preview(film):
    """A free preview from the place images: each shot is its place's view with a slow push, the lines
    spread over the stages they belong to, narration and date lines as in the final edit."""
    ep = film.episode
    if not film.d.get("accepted"):
        refuse_unsigned(film, True)
    work = film.path(".film", "preview")
    os.makedirs(work, exist_ok=True)
    items = []
    for sc, sh, n in film.shots():
        if is_insert(sh):                               # the animatic shows the host's time; an insert adds none
            continue
        place = film.d["places"][sc["place"]]
        image = film.path(place["views"][sh.get("view") or place["master"]]["image"])
        clip = os.path.join(work, sh["id"] + ".mp4")
        frames = sh["seconds"] * 24
        big, small = ((1920, 1080), "960x540") if film.wide else ((1080, 1920), "540x960")
        source = ["-loop", "1", "-i", image] if os.path.isfile(image) else ["-f", "lavfi", "-i", "color=c=0x30343a:s=" + small]
        vf = ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,"
              "zoompan=z='1+0.06*on/%d':d=%d:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=%s:fps=24" % (big + big + (frames, frames, small))
              if os.path.isfile(image) else "null")
        subprocess.run([FFMPEG, "-v", "error", "-y"] + source + ["-vf", vf, "-frames:v", str(frames), "-r", "24", "-pix_fmt", "yuv420p", clip])
        item = {"file": clip, "scoreboard": sc["date"]}
        bar, at, todo = [], 0.0, list(film.subtitle_parts(sh))
        for stage in sh.get("stages", []) or [{"seconds": sh["seconds"], "text": sh.get("raw", "")}]:
            said = "".join(ch for q in re.findall(r"“([^”]*)”", stage["text"]) for ch in q if ch.isalnum())
            here = []
            while todo and said.startswith("".join(ch for ch in todo[0] if ch.isalnum())):
                said = said[len("".join(ch for ch in todo[0] if ch.isalnum())):]
                here.append(todo.pop(0))
            a, b = at + min(0.4, stage["seconds"] * 0.2), at + stage["seconds"] - 0.1
            weight = float(sum(len(p) for p in here)) or 1.0
            t = a
            for p in here:
                nxt = t + (b - a) * len(p) / weight
                bar.append({"t": [round(t, 2), round(nxt - 0.04, 2)], "text": p})
                t = nxt
            at += stage["seconds"]
        if todo:                                        # shots kept as one block of text: spread evenly
            step = (sh["seconds"] - 0.6) / len(todo)
            bar = [{"t": [round(0.4 + i * step, 2), round(0.4 + (i + 1) * step - 0.04, 2)], "text": p} for i, p in enumerate(todo)]
        if bar:
            item["bar"] = bar
        narr = []
        for where in ("open", "close") if (not film.wide or film.d.get("narration_lines") is True) else ():
            entry = sh.get("narration", {}).get(where)
            if entry:
                t = entry.get("t") or narration_window(entry["text"], where, sh["seconds"])
                clash = [x for x in bar if x["t"][0] < t[1] and t[0] < x["t"][1]]
                narr.append(dict({"t": t, "text": entry["text"], "color": "white", "strip": True, "duck": False},
                                 **({"y": 800 if film.wide else 1120} if clash else {})))
        if narr:
            item["inpic"] = narr
        items.append(item)
    locked = TITLES[film.aspect]
    cues = {"layout": "wide" if film.wide else "full", "output": film.path("out", ep + ".preview.mp4"), "notice": "纸上预演 · 只看顺序和节奏 · 画面不是成片",
            "premise": film.d["premise"], "premise_seconds": locked["premise_seconds"], "scoreboard_seconds": locked["date_seconds"], "items": items}
    path = os.path.join(work, "preview.cues.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(cues, handle, ensure_ascii=False, indent=1)
    return subprocess.run([sys.executable, os.path.join(TOOLS, "compose_episode.py"), path]).returncode


# ------------------------------------------------------------------ covers
COVERS = {"3x4": ((1440, 1920), "3:4"), "4x3": ((1920, 1440), "4:3")}
COVER_PRICE = 6                  # credits for one 2K image
COVER_FIRST = "竖版封面"          # alias under which the chosen 3:4 art is handed to the 4:3 prompt


def cover_sections(film):
    path = film.path("cover", film.episode + ".md")
    if not os.path.isfile(path):
        return {}
    pieces = re.split(r"(?m)^## (\S+)\s*$", open(path, encoding="utf-8").read())[1:]
    return {pieces[i]: pieces[i + 1] for i in range(0, len(pieces), 2)}


def cover_prompt_file(film, sections):
    """cover/<episode>.md as written, or, for an episode of a series with a look, a copy with the series look
    put in front of each section, so the covers of a series share its look as the films do."""
    look = (getattr(film, "series", None) or {}).get("look")
    if not look:
        return "cover/%s.md" % film.episode
    path = film.path(".film", "cover", film.episode + ".md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("".join("## %s\n\n整体视觉风格：%s。\n\n%s" % (name, look.rstrip("。"), body.lstrip("\n")) for name, body in sections.items()))
    return os.path.relpath(path, film.project)


def cmd_cover(film, run):
    """Covers are generated key art with the title set on it, never a frame of the cut (frame
    covers were tried and rejected). Prompts live in cover/<episode>.md, sections 3x4
    and 4x3; the 4:3 is generated from the chosen 3:4 so the two match. Run it again after each
    choice: it does the next thing that is missing."""
    import cover_art
    d, ep = film.d, film.episode
    if not d.get("accepted"):
        die("covers are made once the cut is approved: set \"accepted\": true in film.json")
    spec = d.setdefault("cover", {})
    art = spec.get("art", {})
    sections = cover_sections(film)
    floor = d.get("floor", 3000)
    for name, ((W, H), ratio) in COVERS.items():
        if art.get(name) and os.path.isfile(film.path(art[name])):
            continue
        made = sorted(f for f in os.listdir(film.path("cover")) if f.startswith("%s.%s." % (ep, name)) and f.endswith(".png")) \
            if os.path.isdir(film.path("cover")) else []
        if made:
            print("%s: look at %s and put the one you choose in film.json: \"cover\": {\"art\": {\"%s\": \"cover/<file>\"}}"
                  % (name, ", ".join("cover/" + f for f in made), name))
            return 1
        if name not in sections:
            print("%s: write the art prompt first, as section \"## %s\" of cover/%s.md (see FORMAT.md, Covers)" % (name, name, ep))
            return 1
        own = gate.count("\n".join(l for l in sections[name].splitlines() if not l.startswith("{{")))
        if own < floor:
            print("%s: the art prompt has %d characters of its own writing; the floor is %d" % (name, own, floor))
            return 1
        refs = [(a, p) for a, p in spec.get("refs", {}).items()]
        if name == "4x3":
            refs.insert(0, (COVER_FIRST, art["3x4"]))
        takes = spec.get("takes", 2)
        cap, spent = spec.get("budget", 40), film.state.get("cover_spent", 0)
        print("%s: %d take(s) at %s, %d credits each%s" % (name, takes, ratio, COVER_PRICE, "" if run else "  (dry run)"))
        if not run:
            return 0
        for n in range(takes):
            if spent + COVER_PRICE > cap:
                print("  stopping: the cover budget of %d would be passed" % cap)
                break
            key = "cover/%s.%s.%s" % (ep, name, "abcdefgh"[n])
            if not ensure_node(film, key, "image", "seedream_5.5", "%s#%s" % (cover_prompt_file(film, sections), name),
                               [("ratio", ratio), ("resolution", "2K")], refs):
                continue
            ok, credits = run_node(film, key, "cover/", wait=240)
            spent += credits
            film.state["cover_spent"] = spent
            film.save_state()
        return cmd_cover(film, False)
    lines = spec.get("lines") or [l for l in d["premise"] if l.strip()]
    made = []
    for name, ((W, H), _) in COVERS.items():
        out = film.path("out", "%s.cover.%s.jpg" % (ep, name))
        look = spec.get("set", {}).get(name, {})
        if cover_art.render(film.path(art[name]), out, (W, H), lines, d.get("notice", ""), look.get("left"), look.get("top"), look.get("big")):
            die("cover: could not write %s" % out)
        made.append(os.path.relpath(out, film.project))
    print("wrote " + " and ".join(made))
    return 0


# ------------------------------------------------------------------ doctor
def cmd_doctor():
    """Is this machine ready? Prints one line per requirement and how to fix what is missing."""
    rows = []

    def row(ok, what, detail, fix="", needed=True):
        rows.append((bool(ok), what, detail, fix, needed))

    v = sys.version_info
    row(v >= (3, 9), "Python 3.9 or newer", "%d.%d.%d" % v[:3], "install Python 3.9+")
    ff = FFMPEG if os.path.isfile(FFMPEG) else (shutil.which(FFMPEG) or "")
    row(ff and env.has_ass(ff), "ffmpeg that can draw text (libass)", ff or "no ffmpeg found",
        "install an ffmpeg that lists an \"ass\" filter in `ffmpeg -filters`, and set FFMPEG to its path if it is not on PATH")
    row(os.path.isfile(FFPROBE) or shutil.which(FFPROBE), "ffprobe", FFPROBE, "it comes with ffmpeg")
    if ff and env.has_ass(ff):
        import compose_episode as ce
        with tempfile.TemporaryDirectory() as work:
            style = "Style: %s,%s,40,&H00FFFFFF,&H0,&H0,&H0,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1"
            faces = [ce.SERIF, ce.SANS, ce.SANS_BOLD]
            with open(os.path.join(work, "f.ass"), "w", encoding="utf-8") as handle:
                handle.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 640\nPlayResY: 360\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, "
                             "PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
                             "Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n%s\n\n[Events]\nFormat: Layer, Start, "
                             "End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n%s\n"
                             % ("\n".join(style % ("S%d" % i, f) for i, f in enumerate(faces)),
                                "\n".join("Dialogue: 0,0:00:00.00,0:00:01.00,S%d,,0,0,0,,假如2001年" % i for i in range(len(faces)))))
            log = subprocess.run([ff, "-hide_banner", "-nostdin", "-loglevel", "verbose", "-f", "lavfi", "-i", "color=c=black:s=640x360:d=0.1",
                                  "-vf", "ass=f=f.ass", "-frames:v", "1", "-f", "null", "-"], capture_output=True, text=True, cwd=work).stderr
        squash = lambda name: re.sub(r"[^a-z0-9]", "", name.lower())     # noqa: E731
        got = {font: face.strip() for font, face in re.findall(r"fontselect: \((.+?), \d+, \d+\) -> .+, -?\d+, (.+)", log)}
        for face in faces:
            ok = face in got and squash(face) in squash(got[face])
            row(ok, "font %s" % face, got.get(face, "not found") if not ok else "found",
                "these are macOS fonts; elsewhere set FILM_SERIF / FILM_SANS / FILM_SANS_BOLD to installed Chinese fonts, "
                "for instance \"Noto Serif CJK SC Black\" and \"Noto Sans CJK SC\"")
    tool = shutil.which("jimeng-novel")
    row(tool, "jimeng-novel (the generator's command line)", tool or "not on PATH",
        "a person installs it: curl -s https://jimeng.jianying.com/novel-cli | bash  (read the script first; needs Python 3.10+ and Node 18+)")
    if tool:
        try:
            out = subprocess.run([tool, "credit", "get"], capture_output=True, text=True, timeout=90)
            text = out.stdout + out.stderr
        except subprocess.SubprocessError:
            text = "no answer"
        m = re.search(r"可用积分[:：]\s*(\d+)", text)
        row(m, "logged in to Jimeng", "%s credits available" % m.group(1) if m else text.strip().splitlines()[-1][:80] if text.strip() else "no answer",
            "ask the person to run `jimeng-novel login` and approve it in their browser; never type their password yourself")
    row(SKILL, "jimeng-drama skill (prompt templates)", SKILL or "not found", "it is installed with jimeng-novel; or set JIMENG_DRAMA_SKILL to its folder")
    have = sorted(f for f in os.listdir(env.sfx())) if os.path.isdir(env.sfx()) else []
    row("scoreboard-click.mp3" in have, "sound effects", "%d file(s) in %s" % (len(have), env.sfx()),
        "optional: put scoreboard-click.mp3 (the click on a date change) and any effect a film names into that folder; without them the cut is made silent at those points", needed=False)
    row(env.music(), "music library (the bed of a 16:9 film)", env.music() or "not found",
        "clone instl999/studio-drama-audio-library (GIT_LFS_SKIP_SMUDGE=1 git clone ...) and set FILM_MUSIC_DIR to it; "
        "the runner fetches only the tracks a film uses. A film with \"music\": false needs none", needed=False)
    import autodl
    row(os.path.isfile(autodl.TOKEN_FILE) or os.environ.get("AUTODL_TOKEN"), "AutoDL Art token (only for the H3 engine)",
        autodl.TOKEN_FILE if os.path.isfile(autodl.TOKEN_FILE) else "not set",
        "optional: the person creates a developer token at autodl.com (控制台 > 设置 > 开发者Token) and saves it to that file, mode 600", needed=False)
    for ok, what, detail, fix, needed in rows:
        print("%-8s %-44s %s" % ("ok" if ok else ("MISSING" if needed else "optional"), what, detail))
        if not ok and fix:
            print("         -> %s" % fix)
    bad = [what for ok, what, _, _, needed in rows if needed and not ok]
    print("\n%s" % ("ready" if not bad else "not ready: %s" % "; ".join(bad)))
    return 1 if bad else 0


# ------------------------------------------------------------------ intake
BRANDS = "宾利 奔驰 宝马 劳斯莱斯 保时捷 法拉利 兰博基尼 特斯拉 茅台 五粮液 苹果 华为 微信 支付宝 高盛 摩根 劳力士 爱马仕 香奈儿 路易威登 腾讯 阿里".split()
RISKY = ("房卡 开房 做空 空单 出货 割韭菜 内幕 放消息 赌博 赌场 裸体 鲜血 自杀 毒品 吸毒 砍 枪 "
         "彩票 中奖 头奖 双色球 赌球 押注 下注 博彩 庄家 买球 赔率").split()     # the second row: classic time-travel payoffs the platform is touchy about


def estimate_seconds(line_chars, scenes):
    """About four spoken characters a second plus five and a half seconds of action a scene
    (the first film: 388 characters, ten scenes, 152 seconds)."""
    return int(round((line_chars / 4.0 + 5.5 * scenes) / 5.0) * 5)


def forge_output(path):
    """The story agent's output (studio-drama-pov-scriptwriter): its folder, its script.json, or its script.md with
    the script.json beside it. -> the path to convert, or None for a script written in this series' format."""
    if os.path.isdir(path):
        return path if os.path.isfile(os.path.join(path, "script.json")) else None
    if path.lower().endswith(".json"):
        return path
    if os.path.basename(path).lower() == "script.md" and os.path.isfile(os.path.join(os.path.dirname(path), "script.json")):
        return path
    return None


def cmd_intake(script_path, project, like=None, camera=None):
    import intake
    import develop
    why = develop.approval_of(script_path)
    if why:
        die(why)
    project = os.path.abspath(project)
    os.makedirs(os.path.join(project, "source"), exist_ok=True)
    forged = forge_output(script_path)
    if forged:                                          # the story agent's own output: convert it, every line checked
        import forge_intake
        text, notes, source = forge_intake.to_script(forged)
        shutil.copyfile(source, os.path.join(project, "source", "script.json"))
        script_path = kept = os.path.join(project, "source", "script.txt")
        with open(kept, "w", encoding="utf-8") as handle:
            handle.write(text)
        with open(os.path.join(project, "source", "forge-notes.txt"), "w", encoding="utf-8") as handle:
            handle.write("".join(line + "\n" for line in notes))
        print("converted the story agent's %s into source/script.txt (series/tools/forge_intake.py)" % os.path.relpath(source))
        for line in notes:
            print("note: " + line)
    kept = os.path.join(project, "source", os.path.basename(script_path))
    if os.path.abspath(script_path) != kept:
        shutil.copyfile(script_path, kept)
    if forged:
        pass                                            # text is the converted script, already kept
    elif script_path.lower().endswith(".docx"):           # a Word file is a zip; its text is in word/document.xml
        xml = zipfile.ZipFile(script_path).read("word/document.xml").decode("utf-8")
        paras = [re.sub(r"<[^>]+>", "", re.sub(r"<w:(?:br|cr)[^>]*/>", "\n", re.sub(r"<w:tab[^>]*/>", " ", p)))
                 for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S)]
        text = "\n".join(p.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"') for p in paras)
        kept = os.path.splitext(kept)[0] + ".txt"       # the plain text the lines are checked against
        with open(kept, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    else:
        text = open(script_path, encoding="utf-8").read()
    head, found = intake.parse(text)
    if not found:
        die("no scenes found: each scene must start on its own line with 画面一： (or 场景一：, 第一场：), then 画面二： and so on")
    meta = intake.header(head)
    scenes = []
    for n, sc in enumerate(found, 1):
        scenes.append({"id": "P%02d" % n, "title": sc["title"], "date": sc["date"], "place": "", "style": "warm", "hands": "",
                       "when": sc.get("place_hint", ""), "tone": "", "script": sc["script"], "lines": sc["lines"], "shots": []})
        if sc.get("cast"):
            scenes[-1]["cast"] = sc["cast"]
        if sc.get("narration"):
            scenes[-1]["narration_proposed"] = sc["narration"]
    total_chars = sum(len(re.sub(r"\W", "", said)) for sc in scenes for _, said in sc["lines"])
    seconds = develop.estimate(total_chars, len(scenes), len(re.findall(r"(?m)^\s*[△▲]", text)))
    film = {"title": "", "episode": meta.get("episode", "E01"), "premise": meta.get("premise", []), "notice": "AI 生成 · 虚构剧情", "script_head": head,
            "source": os.path.relpath(kept, project), "aspect": "16:9", "finish": NEW_FINISH, "budget": None, "reroll_rate": develop.REROLL, "floor": 3000,
            "titles": dict(TITLES["16:9"]), "end_card": None, "styles": {"warm": WARM_LOOK, "cold": "", "asset": ASSET_LOOK},
            "music": {"stretches": [{"from": "S01", "mood": ""}]},
            "hands": {}, "lead_voice": "", "props": {}, "people": {}, "places": {}, "line_exceptions": [], "scenes": scenes}
    if camera:
        film["camera"] = camera
    if like:                                            # a later episode: same look, same people, same places
        prev = json.load(open(os.path.join(like, "film.json"), encoding="utf-8"))
        for key in ("camera", "aspect", "styles", "hands", "lead_voice", "notice", "people", "places", "titles", "end_card", "engine", "finish", "h3",
                    "styles_en", "hands_en"):
            if key in prev:
                film[key] = prev[key]
        film["title"] = prev.get("title", "")
        if not film["premise"]:
            film["premise"] = prev.get("premise", [])
        os.makedirs(os.path.join(project, "cast"), exist_ok=True)
        for f in os.listdir(os.path.join(like, "cast")) if os.path.isdir(os.path.join(like, "cast")) else []:
            if not os.path.exists(os.path.join(project, "cast", f)):
                shutil.copyfile(os.path.join(like, "cast", f), os.path.join(project, "cast", f))
    brief = os.path.join(os.path.dirname(os.path.abspath(script_path)), "brief.md")
    if not film.get("test") and os.path.isfile(brief):  # a TEST FILM's brief (develop --test) carries its mark into the film
        m = re.search(r"(?m)^> 测试：(.+?)。下面这句题目", open(brief, encoding="utf-8").read())
        if m:
            film["test"] = m.group(1).strip()
    out = os.path.join(project, "film.json")
    if os.path.exists(out):
        out = os.path.join(project, "film.intake.json")      # never write over a film in progress
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(film, handle, ensure_ascii=False, indent=1)
    brands = sorted({b for b in BRANDS if b in text})
    risky = sorted({w for w in RISKY if w in text})
    figures = sorted(set(re.findall(r"\d{4}年|\d+(?:亿|万|天|倍)|[一二三四五六七八九十]+(?:亿|万)", text)))
    speakers = sorted({s.rstrip("?") for sc in scenes for s, _ in sc["lines"]} - {""})
    unsure = ["%s　%s：%s" % (sc["title"], who.rstrip("?") or "谁", said) for sc in scenes for who, said in sc["lines"] if who.endswith("?")]
    quoted = ["%s　“%s”" % (sc["title"], q) for sc in found for q in sc["quoted"]]
    sheet = ["# 开拍前要你定的事", "",
             "脚本：%s，%d 个画面，台词 %d 句、约 %d 字，照原稿一句不删大约 %d 秒。" % (
                 os.path.basename(script_path), len(scenes), sum(len(sc["lines"]) for sc in scenes), total_chars, seconds), "",
             "## 1. 真实人物的名字", "工具不让真实公众人物的名字进提示词和文件。读稿后填：原文、建议的换法。", "- （读稿后填）", "",
             "## 2. 品牌和商标", "画面里一律做成不带字、不带标的；台词里出现的照原稿说。查到：%s" % ("、".join(brands) or "没有"), "",
             "## 3. 可能被平台拦的情节", "查到：%s" % ("、".join(risky) or "没有"), "每一处：照拍，还是换一种拍法。", "",
             "## 4. 数字和年份", "%s" % ("、".join(figures) or "没有"), "哪些上屏，哪些只留在故事里。", "",
             "## 5. 说话的人", "%s" % "、".join(speakers), "主人公的台词由视频模型在片段里说出来；旁白只出字，不配音。", "",
             "## 6. 只出字的旁白", "只在画面自己说不清、或者能添一句冷幽默的地方留。拟好后列在这里。"]
    proposed = ["- %s　%s" % (sc["title"], n) for sc in found for n in sc.get("narration", [])]
    sheet += (proposed or ["- （拟好后填）"]) + ["",
             "## 7. 成片规格和积分上限", "| 规格 | 做法 | 大约积分 |", "|---|---|---|",
             "| 720p+超分（默认） | 按 720p 生成，看过通过的镜头再用即梦快速超分到 1080p | %d |" % round(PRICE["720p"] * seconds * (1 + develop.REROLL) + PRICE["upscale"] * seconds),
             "| 720p | 直接按 720p 生成，合成时放大到 1080 | %d |" % round(PRICE["720p"] * seconds * (1 + develop.REROLL)),
             "| 480p | 样片直接合成，放大到 1080 | %d |" % round(PRICE["draft"] * seconds * (1 + develop.REROLL)),
             "| 1080p | 先出样片，通过后逐条导出 | %d |" % round(PRICE["draft"] * seconds * (1 + develop.REROLL) + PRICE["1080p"] * seconds),
             "| 480p+超分 | 先出 480p 样片，看过通过的镜头再用即梦快速超分到 1080p | %d |" % round(PRICE["draft"] * seconds * (1 + develop.REROLL) + PRICE["upscale"] * seconds), "",
             "按 %d%% 重做估的（2026-12 三部 16:9 试片实测的重拍比例）。不说就按 720p+超分；给一个积分上限，到上限就停下来问。" % round(develop.REROLL * 100), "",
             "## 8. 画幅和音乐", "默认横屏 16:9，配乐从你的音乐库按情绪挑（每段的情绪写在 film.json 的 music 里）；不要配乐就写 \"music\": false。"
             "每次合成都另出一版没有配乐的（.nomusic.mp4）。竖屏 9:16 也能做，说一声。", "",
             "## 我要先看一眼的句子", "下面这些是脚本里没用冒号写明、或者没写清谁说的；我读稿后定，不用你管，除非我在上面问到。"]
    sheet += ["- " + u for u in unsure] or ["- 没有"]
    if quoted:
        sheet += ["", "引号里的内容（是台词、画面里的字，还是电视里的声音）："] + ["- " + q for q in quoted]
    with open(os.path.join(project, "DECISIONS.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(sheet) + "\n")
    print("wrote %s and DECISIONS.md: %d scenes, %d lines by %d speakers (%d to settle), about %d s"
          % (os.path.relpath(out, project), len(scenes), sum(len(s["lines"]) for s in scenes), len(speakers), len(unsure), seconds))
    return 0


# ------------------------------------------------------------------ main
def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, rest = argv[0], argv[1:]
    if "-h" in rest or "--help" in rest:                # a command's own usage lines, not the whole help
        own = [line for line in __doc__.splitlines() if re.match(r"\s+python3 film\.py %s\b" % re.escape(cmd), line)]
        sys.exit("\n".join(own) if own else __doc__)
    flags = [a for a in rest if a.startswith("--")]
    pos = [a for i, a in enumerate(rest) if not a.startswith("--") and not (i and rest[i - 1] in ("--only", "--out", "--cut"))]

    def opt(name):
        return rest[rest.index(name) + 1] if name in rest else None

    if cmd == "doctor":
        sys.exit(cmd_doctor())
    if cmd == "series":
        import series
        sys.exit(series.main(rest))
    if cmd == "intake":
        like, camera = opt("--like"), opt("--camera")
        pos = [a for a in pos if a not in (like, camera)]
        if len(pos) != 2 or camera not in (None, "first", "third"):
            sys.exit(__doc__)
        sys.exit(cmd_intake(pos[0], pos[1], like, camera))
    if cmd == "develop":
        import develop
        words, test = opt("--approve"), opt("--test")
        args = [a for a in pos if a not in (words, test)]
        if not args:
            sys.exit(__doc__)
        if words is not None:
            sys.exit(develop.approve(args[0], words))
        if test is not None and not test.strip():
            sys.exit("develop: --test needs the reason this is a test film")
        sys.exit(develop.start(args[0], args[1], test) if len(args) > 1 else develop.status(args[0]))
    if cmd == "script-check":
        import develop
        camera = opt("--camera") or "first"
        pos = [a for a in pos if a != camera]
        if len(pos) != 1:
            sys.exit(__doc__)
        sys.exit(1 if develop.check_script(pos[0], camera=camera)[0] else 0)
    if not pos:
        sys.exit(__doc__)
    film = Film(pos[0])
    only = set((opt("--only") or "").split(",")) - {""}
    if film.test:
        print("TEST FILM: %s" % film.test)
    if cmd == "check":
        rc = cmd_check(film)
    elif cmd == "build":
        bad = film.problems()
        if bad:
            die("; ".join(bad))
        rc = cmd_build(film) or 0
    elif cmd == "budget":
        rc = cmd_budget(film)
    elif cmd == "approve":
        rc = cmd_approve(film, pos[1] if len(pos) > 1 else "")
    elif cmd == "status":
        rc = cmd_status(film)
    elif cmd == "images":
        rc = cmd_images(film, "--run" in flags)
    elif cmd == "draft":
        rc = cmd_draft(film, only, "--run" in flags, "--keep" in flags)
    elif cmd == "qc":
        rc = cmd_qc(film, only)
    elif cmd == "review":
        rc = cmd_review(film, pos[1], pos[2], pos[3] if len(pos) > 3 else "")
    elif cmd == "upscale":
        rc = cmd_upscale(film, "--run" in flags)
    elif cmd == "compose":
        rc = cmd_compose(film, "--final" in flags, opt("--out"))
    elif cmd == "preview":
        rc = cmd_preview(film)
    elif cmd == "cover":
        rc = cmd_cover(film, "--run" in flags)
    elif cmd == "sheet":
        import sheet
        rc = sheet.main(film, opt("--cut"), opt("--out"))
    else:
        sys.exit(__doc__)
    sys.exit(rc)


if __name__ == "__main__":
    try:
        main()
    except KeyError as err:                             # a key the film file should have; say so plainly
        sys.exit("film: film.json is missing the key %s somewhere the runner needs it; compare with series/FILM.md and the example, "
                 "then run `film.py check`" % err)
