#!/usr/bin/env python3
"""Offline test of a 16:9 film (series/REFS.md, Step 2): the landscape prompt and its first-person lock, the
study's rules in `check`, the 720p_up finish, and the edit: trims, dissolves, the 16:9 text, the music bed,
the no-music cut and the measured sound. Clips, speech and music are made up with ffmpeg. Spends nothing.

    python3 tests/test_wide.py          ends with "all steps hold"
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(TOOLS))
sys.path.insert(0, TOOLS)
import env as where  # noqa: E402
import check_shots as gate  # noqa: E402

FFMPEG, FFPROBE = where.ffmpeg(), where.ffprobe()
work = tempfile.mkdtemp(prefix="wide-")
proj = os.path.join(work, "film")
lib = os.path.join(work, "music")
failures = []
ENV = dict(os.environ, JIMENG_SERIES_HOME=os.path.join(work, "home"), FILM_MUSIC_DIR=lib)


def check(what, ok, detail=""):
    print("%-4s %s%s" % ("ok" if ok else "FAIL", what, "" if ok or not detail else "  -> " + detail[-700:]))
    if not ok:
        failures.append(what)


def run(*args):
    done = subprocess.run([sys.executable, os.path.join(TOOLS, "film.py")] + list(args), capture_output=True, text=True, env=ENV)
    return done.returncode, done.stdout + done.stderr


def ff(*args):
    subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-y"] + list(args), check=True)


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save(path, obj):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, ensure_ascii=False, indent=1)


def probe(path):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "stream=width,height:format=duration", "-of", "json", path],
                         capture_output=True, text=True).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if "width" in s)
    return v["width"], v["height"], float(d["format"]["duration"])


# ---------------------------------------------------------------- a 16:9 film, nine shots, 72 s
for d in ("cast", "out/E01", "post/srt"):
    os.makedirs(os.path.join(proj, d))
ff("-f", "lavfi", "-i", "color=c=0x806040:s=1280x720", "-frames:v", "1", os.path.join(proj, "cast", "院子.主机位.png"))
ff("-f", "lavfi", "-i", "color=c=0x605040:s=1280x720", "-frames:v", "1", os.path.join(proj, "cast", "村长.默认.png"))

LENGTHS = [5, 5, 6, 8, 8, 9, 9, 10, 12]
SCENES = [("P01", "1998年", [0, 1, 2]), ("P02", "1998年", [3, 4]), ("P03", "2001年", [5, 6]), ("P04", "2001年", [7, 8])]
PAYOFF = {1: "村长把地契推到我手里", 3: "全村人鞠躬", 5: "合同签下", 7: "车队进村", 8: "母亲接过钥匙"}


def shot(i):
    sec = LENGTHS[i]
    a, b = sec // 2, sec - sec // 2
    first = "我伸出右手接过村长递来的旧本子，他直视镜头说：“这是第%d回”" % (i + 1)
    if i == 4:                                          # this one opens on silent action: its head is kept
        first = "我的双手推开院门，门轴吱呀一声，院子里的人一起抬头看向镜头"
    sh = {"id": "S%02d" % (i + 1), "seconds": sec, "people": {"村长": "默认"}, "setup": ["院子里站满了人。"],
          "hands_note": "主人公的袖口是白衬衫的袖口。",
          "track": "从平静到心头一热。", "ending": "最后一帧停在村长的笑脸上。",
          "stages": [{"seconds": a, "text": first}, {"seconds": b, "text": "村长的右胳膊伸进画面，他握住我的手又说：“你回来了%d次”" % (i + 1)}],
          "lines": ([] if i == 4 else [["村长", "这是第%d回" % (i + 1)]]) + [["村长", "你回来了%d次" % (i + 1)]]}
    if i == 4:                                          # marked as the hook: its silent stage is allowed and kept whole
        sh["stages"][0]["silent"] = "hook"
    if i in PAYOFF:
        sh["payoff"] = PAYOFF[i]
    if i == 5:                                          # the turn: the shot where the story flips
        sh["turn"] = "合同签下，村长认出了我"
    return sh


film = {"title": "回村", "episode": "E01", "aspect": "16:9", "finish": "720p_up", "premise": ["假如你回到1998年："],
        "notice": "AI 生成 · 虚构剧情", "floor": 20, "budget": 5000, "titles": {"premise_seconds": 3, "date_seconds": 3},
        "test": "offline test of the 16:9 path",
        "styles": {"warm": "暖调电影感", "asset": "写实"}, "hands": {"衬衫": "白衬衫袖口。"},
        "music": {"stretches": [{"from": "S01", "mood": "tense"}, {"from": "S06", "mood": "triumphant"}]},
        "people": {"村长": {"images": {"默认": "cast/村长.默认.png"}}},
        "places": {"院子": {"master": "主机位", "views": {"主机位": {"image": "cast/院子.主机位.png"}},
                          "block": ["空间：土院。", "光：午后。", "背景里的人：村民。"], "sound": "<鸡叫和人声>"}},
        "scenes": []}
for sid, date, idx in SCENES:
    film["scenes"].append({"id": sid, "title": sid, "date": date, "place": "院子", "style": "warm", "hands": "衬衫",
                           "when": "午后", "tone": "暖", "shots": [shot(i) for i in idx]})
film["scenes"][3]["into"] = "match"
save(os.path.join(proj, "film.json"), film)

# a music library with one track of each mood the film asks for
os.makedirs(os.path.join(lib, "bgm", "tense"))
os.makedirs(os.path.join(lib, "bgm", "triumphant"))
assets = []
for mood, notes in (("tense", (110, 165)), ("triumphant", (196, 247, 294))):
    path = "bgm/%s/bgm_%s.wav" % (mood, mood)
    ff("-f", "lavfi", "-i", "aevalsrc=%s:s=48000:d=60" % "+".join("0.15*sin(2*PI*%d*t)" % n for n in notes), "-ac", "2",
       os.path.join(lib, path))
    assets.append({"id": "bgm_" + mood, "kind": "bgm", "path": path, "category": mood, "moods": [mood], "duration_seconds": 60})
save(os.path.join(lib, "catalog.json"), {"schema_version": 1, "assets": assets})

# ---------------------------------------------------------------- 1. the prompt and the rules
rc, out = run("check", proj)
out0 = out
check("a 16:9 film written to the study's rules passes check", rc == 0 and "0 failed" in out and "payoffs at 5 (S02)" in out, out)
check("check's last line is the verdict, and says what its exit code says", rc == 0 and out.rstrip().endswith("check: 0 failed"), out[-200:])
shots_md = open(os.path.join(proj, "shots", "E01.md"), encoding="utf-8").read()
check("its prompts say landscape and carry the first-person lock",
      "比例 16:9" in shots_md and gate.pov("16:9") in shots_md and shots_md.count(gate.POV_LOCK) == 9 and "竖屏" not in shots_md)
check("the lock is fixed text: it does not count as a shot's own writing", "S01" in out and " 0 failed" in out)
check("a 16:9 film's eye is a standard lens, not a wide one; a vertical film keeps its old words",
      "约五十毫米的标准镜头，不是广角" in shots_md and "视角宽" not in shots_md and "视角宽" in gate.POV)
example = open(os.path.join(ROOT, "examples", "nvidia-2001", "shots", "E01.md"), encoding="utf-8").read() \
    if os.path.isfile(os.path.join(ROOT, "examples", "nvidia-2001", "shots", "E01.md")) else ""
check("a vertical film keeps its old prompt (竖屏, no lock)", not example or (gate.POV in example and gate.POV_LOCK not in example))

import film as F  # noqa: E402
f = F.Film(proj)
os.rename(os.path.join(proj, "cast", "院子.主机位.png"), os.path.join(work, "keep.png"))
check("a place image still to be made is a 16:9 image", [m[2] for m in F.missing_images(f)] == ["16:9"], str(F.missing_images(f)))
os.rename(os.path.join(work, "keep.png"), os.path.join(proj, "cast", "院子.主机位.png"))


def variant(change, expect, what):
    d = json.loads(json.dumps(film))
    change(d)
    save(os.path.join(proj, "film.json"), d)
    rc, out = run("check", proj)
    verdict = re.search(r"check: (\d+) failed\s*$", out)
    check(what, rc != 0 and expect in out and bool(verdict) and int(verdict.group(1)) > 0, out)


variant(lambda d: d["scenes"][0]["shots"][0].update(stages=[{"seconds": 2, "text": "院子里的人看着镜头说：“这是第1回”"},
                                                          {"seconds": 3, "text": "村长点点头又说：“你回来了1次”"}]),
        "my hands do nothing", "a first-person shot whose hands do nothing fails")
variant(lambda d: [st.update(text=st["text"].replace("握住我的手", "看着我").replace("接过", "看着")) for sh in d["scenes"][1]["shots"] for st in sh["stages"]],
        "no physical interaction", "a scene with no physical interaction fails")
variant(lambda d: d["scenes"][0]["shots"][1].pop("payoff"), "the first payoff (S04) starts at 16 s", "a first payoff after 15 s fails")
variant(lambda d: [d["scenes"][2]["shots"][0].pop("payoff")], "between the payoffs", "more than 20 s between payoffs fails")
variant(lambda d: d["scenes"][2]["shots"][0].pop("turn"), "no shot is marked \"turn\"", "a plan that names no turn fails")


def turned(stages, **more):                             # S06 (9 s) with these stages, its turn on the last
    d = json.loads(json.dumps(film))
    sh = d["scenes"][2]["shots"][0]
    sh["stages"] = [dict(st) for st in stages]
    sh["stages"][-1]["turn"] = True
    sh.update(more)
    return d


SAY = film["scenes"][2]["shots"][0]["stages"]
QUIET = {"text": "我的右手把合同推回桌上，村长看着合同上的名字，愣住了"}
variant(lambda d: d.update(turned([dict(SAY[0], seconds=4), dict(SAY[1], seconds=4), dict(QUIET, seconds=1)])),
        "S06 stage 3, the turn, stays on screen 1.0 s", "a turn on a 1 s stage before the cut fails (film C's S07)")
variant(lambda d: d.update(turned([dict(SAY[0], seconds=4), dict(SAY[1], seconds=3), dict(QUIET, seconds=2)])),
        "stays on screen 1.5 s", "a 2 s silent last stage the edit trims to 1.5 s fails")
variant(lambda d: d.update(turned([dict(SAY[0], seconds=4), dict(SAY[1], seconds=5)], cut=[0, 5.5], cut_why="a fault")),
        "stays on screen 1.5 s", "a cut that leaves the turn under 2 s fails")
for name, plan in (("marked \"silent\": \"payoff\"", turned([dict(SAY[0], seconds=4), dict(SAY[1], seconds=3), dict(QUIET, seconds=2, silent="payoff")])),
                   ("spoken, 2 s", turned([dict(SAY[0], seconds=7), dict(SAY[1], seconds=2)])),
                   ("a 1 s stage with 4 s after it", turned([dict(SAY[0], seconds=4), dict(QUIET, seconds=1), dict(SAY[1], seconds=4)]))):
    if name.startswith("a 1 s"):                        # the turn on the middle stage
        plan["scenes"][2]["shots"][0]["stages"][1]["turn"] = True
        plan["scenes"][2]["shots"][0]["stages"][2].pop("turn")
    save(os.path.join(proj, "film.json"), plan)
    rc, out = run("check", proj)
    check("a turn kept on screen 2 s or more passes (%s)" % name, rc == 0 and "stays on screen" not in out, out[-600:])
def opens_quiet(hold=None):                            # S04 opens scene P02 on 4 s of picture before its first line
    d = json.loads(json.dumps(film))
    sh = d["scenes"][1]["shots"][0]
    sh["stages"][0]["text"] = "我的右手推开院门，门轴吱呀一声，村长站在院子里转过身来，看着镜头，手里还拿着那本旧本子"
    sh["lines"] = sh["lines"][1:]
    if hold:
        sh["hold"] = hold
    save(os.path.join(proj, "film.json"), d)
    return run("check", proj)[1]


quiet_open, quiet_held = opens_quiet(), opens_quiet("head")
check("a shot that opens a scene on 4 s of picture with no line and no hold is warned; \"hold\": \"head\" clears it",
      "warning: S04 opens its scene on 4 s of picture" in quiet_open and "opens its scene" not in quiet_held
      and "S01 opens its scene" not in quiet_open, quiet_open[-700:] + quiet_held[-300:])
def quiet_tails(d, mark=None):                          # every shot's last stage loses its line: silent action
    for sc in d["scenes"]:
        for sh in sc["shots"]:
            sh["stages"][-1]["text"] = "村长的右胳膊伸进画面，他握住我的手，点了点头"
            sh["lines"] = sh["lines"][:-1]
            if mark:
                sh["stages"][-1]["silent"] = mark


variant(quiet_tails, "the edit cuts at least 22.0 s of silent stages",
        "a 72 s plan whose unmarked silent last stages leave a cut of 50 s at most fails (the 60 s floor is the cut's)")
quiet_kept = json.loads(json.dumps(film))
quiet_tails(quiet_kept, "payoff")
save(os.path.join(proj, "film.json"), quiet_kept)
check("  the same stages marked \"silent\": \"payoff\" are kept whole and pass that rule",
      getattr(F, "silent_trims", lambda f: None)(F.Film(proj)) == 0.0 and "silent stages" not in run("check", proj)[1])


check("one definition of the film's first shot: hook_shot names S01, and the trim and the check both use it",
      getattr(F, "hook_shot", lambda f: None)(F.Film(proj)) == "S01")


save(os.path.join(proj, "film.json"), film)                # the base film, not the last variant
qc_film = F.Film(proj)
qc_sc, qc_sh = next((sc, sh) for sc, sh, _ in qc_film.shots() if sh["id"] == "S03")
qc_checks = F.qc_shot(qc_film, qc_sc, qc_sh)
check("qc records each stage's action count beside the look-through verdict (rule 1's evidence, not a rule)",
      qc_checks.get("actions") == "2/2" and F.stage_actions({"stages": [{"text": "她转身，弯腰把托盘推到我面前：“拿起来”"}]}) == "3",
      str(qc_checks))


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import marked  # noqa: E402
qc_clip = F.clip_of(qc_film, qc_sh)                      # a stand-in take, and a stand-in jimeng-novel: nothing reaches the service
os.makedirs(os.path.dirname(qc_clip), exist_ok=True)
subprocess.run([F.FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=24:d=%d" % qc_sh["seconds"], "-f", "lavfi",
                "-i", "anullsrc=r=48000:cl=stereo", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", qc_clip], check=True)
stand_in = os.path.join(os.path.dirname(proj), "bin")
os.makedirs(stand_in, exist_ok=True)
with open(os.path.join(stand_in, "jimeng-novel"), "w") as handle:
    handle.write("#!/bin/sh\necho ok\n")
os.chmod(os.path.join(stand_in, "jimeng-novel"), 0o755)
path_before = os.environ["PATH"]
os.environ["PATH"] = stand_in + os.pathsep + path_before
qc_clean = F.qc_shot(qc_film, qc_sc, qc_sh)
check("qc passes a clean take's corners", qc_clean.get("mark") == "pass", str(qc_clean))
shutil.copyfile(qc_clip, qc_clip + ".clean")
marked.stamp(F.FFMPEG, qc_clip + ".clean", qc_clip)
qc_marked = F.qc_shot(qc_film, qc_sc, qc_sh)
check("qc fails a take carrying Jimeng's watermark (film C's S08 upscale, fetched in a lapse)",
      str(qc_marked.get("mark", "")).startswith("fail") and "即梦AI" in qc_marked["mark"], str(qc_marked))
shutil.copyfile(qc_clip + ".clean", qc_clip)

# where the people are, measured: a stand-in for the Vision helper answers with made-up bodies (x, nearness): at the tail of S02
# the 村长 stands at the left, in S03 he is suddenly at the right; then the same with Vision missing
import positions as Pos  # noqa: E402
prev_clip = F.clip_of(qc_film, next(sh for sc, sh, _ in qc_film.shots() if sh["id"] == "S02"))
had_prev = os.path.isfile(prev_clip)
if not had_prev:
    shutil.copyfile(qc_clip, prev_clip)
fake_helper = os.path.join(stand_in, "positions")
with open(fake_helper, "w") as handle:
    handle.write("#!/usr/bin/env python3\nimport sys\nx = 0.25 if 'S02' in sys.argv[1] else 0.75\n"
                 "for t in sys.argv[2:]:\n    print('%s\\t0.5000,%.4f,0.5000,12,4,0.1000\\t' % (t, x))\n")
os.chmod(fake_helper, 0o755)
real_helper = Pos.helper
Pos.helper = lambda: fake_helper
qc_moved = F.qc_shot(qc_film, qc_sc, qc_sh)
notes = open(os.path.join(qc_film.path(".film", "qc"), "S03.md"), encoding="utf-8").read()
check("qc measures where the people are: someone jumping across the cut from the shot before fails the take",
      str(qc_moved.get("position", "")).startswith("fail(cut at") and "S02's tail" in qc_moved["position"], str(qc_moved.get("position")))
check("  and the finding goes into the review notes with its time and frame", "站位（量出来的" in notes and "帧" in notes and "cut" in notes, notes[-300:])
Pos.helper = lambda: None
qc_blind = F.qc_shot(qc_film, qc_sc, qc_sh)
notes = open(os.path.join(qc_film.path(".film", "qc"), "S03.md"), encoding="utf-8").read()
check("  on a machine without macOS Vision it says so, and does not pass", str(qc_blind.get("position", "")).startswith("unmeasured")
      and "没有 macOS Vision" in notes, str(qc_blind.get("position")))
Pos.helper = real_helper
if not had_prev:
    os.remove(prev_clip)


def rows_of(*samples):                                  # [(t, [(x, nearness), ...])] -> the helper's text
    return "\n".join("%.3f\t%s\t" % (t, ";".join("0.5000,%.4f,0.5000,12,4,%.4f" % b for b in bodies)) for t, bodies in samples)


two = {"id": "S09", "people": {"甲": "默认", "乙": "默认"}, "camera": "平视，不动", "setup": [], "stages": [{"seconds": 4, "text": "{{甲}}说话。"}]}
apart = [(k * 0.25, [(0.3, 0.1), (0.4 + (0.3 if k >= 8 else 0.0), 0.1)]) for k in range(16)]
kinds = [f[0] for f in Pos.findings(two, Pos.parse(rows_of(*apart), 2))]
check("(c) the gap between two people opening inside a take with no stage moving them is a drift", kinds == ["drift"], str(kinds))
two_moving = dict(two, stages=[{"seconds": 4, "text": "{{乙}}往右边走开一步。"}])
check("  but not when a stage moves them", not Pos.findings(two_moving, Pos.parse(rows_of(*apart), 2)))
check("  nor when the whole frame slides (my head turning): the gap holds",
      not Pos.findings(two, Pos.parse(rows_of(*[(k * 0.25, [(0.1 + k * 0.04, 0.1), (0.3 + k * 0.04, 0.1)]) for k in range(16)]), 2)))
gone = [(k * 0.25, [(0.3, 0.1), (0.6, 0.1)] if k < 6 else [(0.3, 0.1)]) for k in range(16)]
check("(d) someone vanishing on a still camera with no stage taking them out is caught",
      "gone" in [f[0] for f in Pos.findings(two, Pos.parse(rows_of(*gone), 2))])
one = dict(two, people={"甲": "默认"})
right = [(k * 0.25, [(0.8, 0.1)]) for k in range(8)]
both = [(k * 0.25, [(0.65, 0.1), (0.85, 0.1)]) for k in range(8)]
check("(a) the head against the blocking: 甲, kept on the left, opens on the right",
      "side" in [f[0] for f in Pos.findings(one, Pos.parse(rows_of(*right), 1), sides={"甲": "左"})]
      and not Pos.findings(one, Pos.parse(rows_of(*right), 1), sides={"甲": "右"}))
check("  and of two kept left and centre, both open on the right",
      "side" in [f[0] for f in Pos.findings(two, Pos.parse(rows_of(*both), 2), sides={"甲": "左", "乙": "中"})])
check("a body with no head joint (my own arm at the bottom edge) is not a person",
      Pos.parse("0.000\t0.5000,0.5000,0.8000,12,0,0.2000\t", 1) == [(0.0, [])])
os.environ["PATH"] = path_before
os.remove(qc_clip)
os.remove(qc_clip + ".clean")


def angled(n_down):                                    # the first n_down shots end looking down, the rest level
    d = json.loads(json.dumps(film))
    k = 0
    for sc in d["scenes"]:
        for sh in sc["shots"]:
            sh["ending"] = "最后一帧停在村长的笑脸上，%s。" % ("近景，俯视" if k < n_down else ("中景，平视" if k % 2 else "全景，平视"))
            k += 1
    save(os.path.join(proj, "film.json"), d)
    return run("check", proj)[1]


all_down, mostly_down = angled(7), angled(6)
check("one camera angle in 70% or more of the shots is warned (the rehearsal: 7 of 8 looking down); 6 of 9 is not",
      "warning: 7 of 9 shots look down" in all_down and "shots look down" not in mostly_down,
      all_down[-500:] + mostly_down[-300:])
save(os.path.join(proj, "film.json"), film)


variant(lambda d: d["scenes"][0]["shots"][1]["stages"][1].update(
            text="院墙上的老槐树影子一动不动地落在他的肩膀上。院墙上的老槐树影子一动不动地落在他的肩膀上。" + d["scenes"][0]["shots"][1]["stages"][1]["text"]),
        "is written word for word in stage 2 (twice)", "a sentence written twice in one stage fails (the rehearsal padded 7 shots to the floor)")
variant(lambda d: d["scenes"][0]["shots"][1].update(ending=d["scenes"][0]["shots"][1]["ending"] + d["scenes"][0]["shots"][1]["setup"][0] + "他的布鞋上沾着一层黄土，鞋帮磨得发白了。",
                                                   setup=d["scenes"][0]["shots"][1]["setup"] + ["他的布鞋上沾着一层黄土，鞋帮磨得发白了。"]),
        "is written word for word in setup and the ending", "  and so does one written in the setup and again in the ending")
short_twice = json.loads(json.dumps(film))
short_twice["scenes"][0]["shots"][1]["stages"][1]["text"] += "他点点头。他点点头。"
check("  a short sentence (under 15 characters) said twice is not a repeat",
      not F.repeated_sentences(short_twice["scenes"][0]["shots"][1]), str(F.repeated_sentences(short_twice["scenes"][0]["shots"][1])))


# film D's gaps 9 to 11: what the own column is made of; a coat pushed into my arms; a key in his own palm
d = json.loads(json.dumps(film))
d["floor"] = 400
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
parts = re.search(r"(?m)^(S\d\d): its (\d+) = (.+)$", out)
check("a shot under the floor gets a line adding its own column up part by part, and the parts add up",
      bool(parts) and "the place block" in parts.group(3) and "this shot's own layer" in parts.group(3)
      and sum(int(n) for n in re.findall(r" (-?\d+)(?: \+|$)", parts.group(3))) == int(parts.group(2)), out[-600:])
save(os.path.join(proj, "film.json"), film)
d = json.loads(json.dumps(film))
for sh in d["scenes"][1]["shots"]:
    for st in sh["stages"]:
        st["text"] = st["text"].replace("握住我的手", "看着我").replace("接过", "看着")
d["scenes"][1]["shots"][1]["stages"][0]["text"] += "{{村长}}把一件旧羊皮袄推进主人公怀里。"
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("a coat pushed into my arms (推进主人公怀里) counts as an interaction", "no physical interaction" not in out, out[-400:])
d["scenes"][1]["shots"][1]["stages"][0]["text"] = d["scenes"][1]["shots"][1]["stages"][0]["text"].replace("{{村长}}把一件旧羊皮袄推进主人公怀里。", "镜头缓缓推进。")
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("  and the camera's push-in (推进) alone does not", "no physical interaction" in out, out[-400:])
save(os.path.join(proj, "film.json"), film)
own_palm = {"stages": [{"seconds": 3, "text": "{{车钥匙}}躺在他粗糙的掌心里，红毛线绳搭在他的手腕上，他用拇指把钥匙推过来"}]}
check("a key in his own palm, its string on his own wrist, is not a hand touching a person (film D's S07)",
      not F.unowned_grips(own_palm, ["老耿"]), str(F.unowned_grips(own_palm, ["老耿"])))
# where people stand, carried across cuts: the scene's "blocking" and a shot's "state_after" (film C's supervisor S07/S08,
# film D's 老耿 已经挤到 the railing S02/S03)
import copy  # noqa: E402
d = copy.deepcopy(film)
scene = d["scenes"][0]
scene["blocking"] = {"村长": {"spot": "站在院门左边的石磨旁，离镜头约一米", "at": "石磨", "side": "左"}}
scene["shots"][1]["setup"] = ["人物的起始状态：{{村长}}站在右边的石磨旁，离镜头约一米。"]
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("a shot that opens someone on the other side of the frame, with no move shown, fails check",
      rc != 0 and "S02: {{村长}} opens on the 右 of the frame" in out, out[-600:])
scene["shots"][1]["setup"] = ["人物的起始状态：{{村长}}已经走到了院子左边的井台边。"]
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("  and one that has them already moved off screen (已经走到了), away from their spot, fails too",
      rc != 0 and "S02: {{村长}} opens away from 石磨" in out and "S02: {{村长}} has already moved" in out, out[-600:])
scene["shots"][0]["state_after"] = {"村长": {"spot": "站在院子左边的井台边，离镜头约两米", "at": "井台"}}
scene["shots"][0]["stages"][-1]["text"] += "{{村长}}转身走到院子左边的井台边站定。"
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("  a move shown in the shot before and recorded in its state_after passes", "{{村长}} opens" not in out and "{{村长}} has" not in out, out[-600:])
fb = F.Film(proj)
sc0 = fb.d["scenes"][0]
p1, p2 = fb.prompt(sc0, sc0["shots"][0], 0), fb.prompt(sc0, sc0["shots"][1], 1)
check("  and the builder writes the blocking and the state after into the shots' text, so nobody retypes them",
      "人物站位（这一段开始时" in p1 and "石磨旁" in p1 and "画面左侧" in p1 and "这一段结束时的人物站位：{{村长}}站在院子左边的井台边" in p1
      and "{{村长}}站在院子左边的井台边，离镜头约两米，在画面左侧" in p2, p1[-500:] + "\n---\n" + p2[-300:])
save(os.path.join(proj, "film.json"), film)
check("  and his hand on my cuff still is", bool(F.unowned_grips({"stages": [{"seconds": 3, "text": "{{老耿}}的左手一把攥住主人公的袖口"}]}, ["老耿"])))
doc = open(os.path.join(TOOLS, "..", "FORMAT.md"), encoding="utf-8").read()
words = lambda pattern: [w for w in pattern.split("|") if re.fullmatch(r"[\u4e00-\u9fff]+", w)]
check("FORMAT.md lists every word check reads as an interaction and as a grip",
      all(w in doc for w in words(F.TOUCH.pattern) + words(F.GRIP.pattern)),
      str([w for w in words(F.TOUCH.pattern) + words(F.GRIP.pattern) if w not in doc]))


def body_check(text):
    d = json.loads(json.dumps(film))
    d["scenes"][0]["shots"][2]["stages"][0]["text"] = text + d["scenes"][0]["shots"][2]["stages"][0]["text"]
    save(os.path.join(proj, "film.json"), d)
    return run("check", proj)[1]


shown = body_check("主人公掏东西时，自己棉袄的前襟被拉开一点，露出里面一截灰色毛衣的下摆。")
kept_out = body_check("主人公起身时，腿、膝盖和鞋都不入画；她把托盘推到主人公胸前。主人公的右手抬到胸前压了压。")
check("my own coat front or legs in frame is warned; legs kept out of frame, or a hand or tray at my chest, is not",
      "warning: S03 shows my own body" in shown and "shows my own body" not in kept_out, shown[-400:] + kept_out[-300:])
check("money, a dial and a pawn ticket are print carriers the look-through checks at full size",
      all(w in F.print_carriers({"stages": [{"text": "四张钞票、表盘和一张当票"}]}) for w in ("钞票", "表盘", "当票")))
save(os.path.join(proj, "film.json"), film)
variant(lambda d: d["scenes"][3]["shots"][1].update(seconds=16, stages=[{"seconds": 8, "text": d["scenes"][3]["shots"][1]["stages"][0]["text"]},
                                                                         {"seconds": 8, "text": d["scenes"][3]["shots"][1]["stages"][1]["text"]}]),
        "from 4 to 15", "a 16 s shot fails in 16:9")
variant(lambda d: d["scenes"].pop(), "a 16:9 film runs 60 to 110 s", "a film under 60 s fails")
variant(lambda d: d["music"]["stretches"][1].update(mood="nosuchmood"), "no track has the mood", "a mood the library lacks fails")
variant(lambda d: (d.update(floor=200), d["places"]["院子"].update(block=["空间：" + "土院，墙是黄泥夯的，" * 12, "光：午后。", "背景里的人：村民。"])),
        "characters are about this shot itself", "a shot whose own writing is under its floor stops check, and the verdict counts it")
rc, out = run("check", proj)
variant(lambda d: d.update(titles={"premise_seconds": 7, "date_seconds": 4}), "locked for the series", "the 16:9 title timings are locked")
variant(lambda d: (d["styles"].update(asset=""), d["people"].update({"老王": {"images": {"默认": "cast/老王.默认.png"}, "body": "五十岁男性。"}})),
        "styles.asset is empty", "an empty image style fails while a reference image is still to be made")
variant(lambda d: d["people"].update({"老王": {"images": {"2026": "cast/老王.2026.png"}, "body": "五十岁男性。"}}),
        "needs a \"默认\" look", "a person without a 默认 look is named, not a crash")
variant(lambda d: d["scenes"][1]["shots"][0]["setup"].append("{{村长}}站在院子正中，离镜头约七十公分，面朝镜头。"),
        "S04: a face 0.7 m from the lens", "a face closer than about 1 m fails (class 7: it bulges and reads as an action camera)")
variant(lambda d: d["scenes"][1]["shots"][0]["setup"].append("{{村长}}弯下腰，脸离镜头很近。"),
        "S04: a face 0.5 m from the lens (离镜头很近)", "a face written as very close, with no number, fails too")
d = json.loads(json.dumps(film))
d["scenes"][1]["shots"][0]["setup"] += ["{{村长}}站在院子正中，离镜头约一米，面朝镜头。", "那本旧本子离镜头约三十公分。",
                                         "院子里的人的脸都停在中景，不凑到镜头前。"]
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("a face about 1 m away, a prop held close and a face kept back all pass", rc == 0 and "a face" not in out, out)
d["scenes"][1]["shots"][0]["setup"].append("{{村长}}凑到镜头前，离镜头约半米。")
save(os.path.join(proj, "film.json"), d)
state_path = os.path.join(proj, ".film", "state.json")
kept = open(state_path, encoding="utf-8").read() if os.path.isfile(state_path) else None
st = json.loads(kept) if kept else {}
st.setdefault("shots", {})["S04"] = {"status": "accepted", "tries": 1, "credits": 0}
os.makedirs(os.path.dirname(state_path), exist_ok=True)
save(state_path, st)
rc, out = run("check", proj)
check("a shot already made is judged on its take, not held to the distance rule", "a face" not in out, out)
if kept is None:
    os.remove(state_path)
else:
    with open(state_path, "w", encoding="utf-8") as handle:
        handle.write(kept)
save(os.path.join(proj, "film.json"), film)
variant(lambda d: d["scenes"][1]["shots"][1]["stages"][1].update(
            text="{{村长}}的两只手把主人公的右手整个包在里面，用力一握，又说：“你回来了5次”"),
        "S05: more than two hands touch at once", "a clasp of three or more hands is refused (it came out as one fused knot)")
d = json.loads(json.dumps(film))
d["scenes"][1]["shots"][1]["stages"][1]["text"] = ("{{村长}}的右手臂从画面左边伸进来，整条小臂在画面里，右手盖在主人公握拳的右手上，主人公的手指一根根分开看得清；"
                                                    "他的左手松开，朝院子里一指，又说：“你回来了5次”")
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("one hand over one fist, and a hand that lets go, pass", rc == 0 and "hands touch" not in out, out)
save(os.path.join(proj, "film.json"), film)
variant(lambda d: d["scenes"][1]["shots"][1]["stages"][1].update(text="{{村长}}的左手一把攥住主人公的袖口，又说：“你回来了5次”"),
        "S05 stage 2: a hand touches a person", "a grip whose owner's arm isn't in frame is refused (S13 of the refs test: a third hand)")
variant(lambda d: d["scenes"][1]["shots"][1].update(must=["灯递过去，他接住，另一只手攥住主人公的袖口"]),
        "say whose hand it is", "a must that grips with a hand nobody owns is refused")
d = json.loads(json.dumps(film))
d["scenes"][1]["shots"][1]["stages"][1]["text"] = ("{{村长}}的左胳膊从画面左边伸进来，整条小臂在画面里，左手攥住主人公的袖口；"
                                                    "主人公的右手按在桌上，又说：“你回来了5次”")
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("a grip that names its owner and keeps the arm in frame, and my own hand on a table, pass", "hand touches a person" not in out, out)
save(os.path.join(proj, "film.json"), film)
variant(lambda d: d["scenes"][1]["shots"][0].pop("hands_note"), "S04: the shot's own words never say what my sleeve is",
        "a shot whose own words don't name my sleeve is refused when the era names one (film B: bare forearms in S07-S10)")
d = json.loads(json.dumps(film))
d["scenes"][1]["shots"][0].pop("hands_note")
d["scenes"][1]["shots"][0]["stages"][0]["text"] = "我的右手白衬衫的袖口挽着一道，" + d["scenes"][1]["shots"][0]["stages"][0]["text"]
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
check("my sleeve named in a stage passes too", "never say what my sleeve is" not in out, out[-300:])
save(os.path.join(proj, "film.json"), film)
f2 = F.Film(proj)
sc2, sh2 = f2.d["scenes"][1], f2.d["scenes"][1]["shots"][0]
items = F.look_items(f2, sc2, sh2)
check("the look-through checklist has a full-size sleeve item that quotes the era's words",
      any("主人公的袖口" in x and "白衬衫袖口" in x and "big.jpg" in x for x in items), items)

variant(lambda d: d["scenes"][0]["shots"][0].update(take="S06"),
        "S06 plays the same footage as S01 (S06.mp4)", "a cold open that replays a later take is refused")
variant(lambda d: d["scenes"][0]["shots"][0].update(match_from="S03"), "must name an earlier shot", "match_from must name an earlier shot")
variant(lambda d: d["scenes"][0]["shots"][0].update(props=["旧尺子"]), "prop 旧尺子 is not in", "a shot naming an unknown prop fails")
variant(lambda d: d.update(props={"旧尺子": {"image": "cast/旧尺子.png"}}), "needs a \"body\"", "a prop still to be drawn needs a body")
# dead air: a stage with no line is held short, the plan's silence is capped, the density is warned before any spend
check("a plan under 132 spoken characters a minute is told how much silent action to cut, before any spend (a note, not a fail)",
      "spoken characters a minute as planned" in out0 and "rather than pad it" in out0, out0[-400:])
variant(lambda d: d["scenes"][1]["shots"][1]["stages"][0].pop("silent"), "a stage without a line runs 1.5 s at most",
        "a 4 s stage with no line fails unless it is marked as the hook or the payoff")
variant(lambda d: d["scenes"][1]["shots"][1]["stages"][0].update(silent="mood"), "is hook or payoff",
        "\"silent\" is hook or payoff, nothing else")


def all_quiet(d):
    for sc in d["scenes"]:
        for sh in sc["shots"]:
            sh["stages"][0].update(text="我的双手推开院门，门轴吱呀一声，院子里的人一起抬头看向镜头", silent="payoff")


variant(all_quiet, "keep it to 15% or less", "silent stages over 15% of the planned runtime fail, marked or not")

# a re-take in a film already made: the overall share is a note, the shots still to make are held to it on their own
d = json.loads(json.dumps(film))
all_quiet(d)
save(os.path.join(proj, "film.json"), d)
kept = open(state_path, encoding="utf-8").read() if os.path.isfile(state_path) else None
st = json.loads(kept) if kept else {}
st["shots"] = {"S%02d" % (k + 1): {"status": "accepted", "tries": 1, "credits": 0} for k in range(len(LENGTHS)) if k != 2}
st["shots"]["S03"] = {"status": "failed", "tries": 1, "credits": 0}
save(state_path, st)
rc, out = run("check", proj)
check("a re-take is held to the silent share on its own shots, and the made film's share is only a note",
      rc != 0 and "still to make is stages with no line" in out and "note: " in out and "% or less: shorten" in out, out[-600:])
d = json.loads(json.dumps(film))
save(os.path.join(proj, "film.json"), d)
s3 = next(sh for sc in d["scenes"] for sh in sc["shots"] if sh["id"] == "S03")
quiet = json.loads(json.dumps(film))
all_quiet(quiet)
for sc in quiet["scenes"]:
    for k, sh in enumerate(sc["shots"]):
        if sh["id"] == "S03":
            sc["shots"][k] = s3
save(os.path.join(proj, "film.json"), quiet)
rc, out = run("check", proj)
check("a re-take whose own stages all speak passes in a quiet film", "still to make" not in out and "note: " in out, out[-600:])
st["shots"] = {"S%02d" % (k + 1): {"status": "drafted", "tries": 1, "credits": 0} for k in range(len(LENGTHS)) if k != 4}
save(state_path, st)                                   # film C, 2026-12-07: a plan within 15%, its talky shots made first
save(os.path.join(proj, "film.json"), film)
rc, out = run("check", proj)
check("a plan within the silent share is not stopped when the shots left are quieter than the ones made",
      rc == 0 and "still to make" not in out and "check: 0 failed" in out, out[-600:])
if kept is None:
    os.remove(state_path)
else:
    with open(state_path, "w", encoding="utf-8") as handle:
        handle.write(kept)
save(os.path.join(proj, "film.json"), film)

# a prop: one picture of a hero object, attached to every shot that names it
d = json.loads(json.dumps(film))
d["props"] = {"旧尺子": {"image": "cast/旧尺子.png", "body": "一把三十公分的旧铝三棱比例尺，棱边磨亮，刻度只有细线。"}}
d["scenes"][0]["shots"][0]["props"] = ["旧尺子"]
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
shots_md = open(os.path.join(proj, "shots", "E01.md"), encoding="utf-8").read()
prop_md = os.path.join(proj, "cast", "旧尺子.md")
f = F.Film(proj)
check("a prop is drawn as its own reference image and attached to the shot that names it",
      rc == 0 and shots_md.count(F.REF_PROP % "旧尺子") == 1 and os.path.isfile(prop_md) and F.PROP_FIXED in open(prop_md, encoding="utf-8").read()
      and any(m[0] == "cast/旧尺子" for m in F.missing_images(f))
      and ("旧尺子", "cast/旧尺子.png", F.REF_PROP % "旧尺子") in f.refs(f.d["scenes"][0], f.d["scenes"][0]["shots"][0], 0, "Seedance_2.5"), out)
d["props"]["旧尺子"]["body"] = "一把三十公分的旧木直尺，边角磨圆，刻度只有细线。"
save(os.path.join(proj, "film.json"), d)
rc, out = run("check", proj)
text = open(prop_md, encoding="utf-8").read()
check("a prompt file follows its description: changed in film.json, rewritten by check while the image is still to be made",
      rc == 0 and "旧木直尺" in text and "旧铝三棱" not in text and "rewrote cast/旧尺子.md" in out, out[-300:])
rc, out = run("check", proj)
check("  and left alone when nothing changed", "rewrote" not in out, out[-300:])
os.remove(prop_md)
d["scenes"][1]["shots"][0]["match_from"] = d["scenes"][0]["shots"][-1]["id"]
save(os.path.join(proj, "film.json"), d)
f = F.Film(proj)
m = [r for r in f.refs(f.d["scenes"][1], f.d["scenes"][1]["shots"][0], 0, "Seedance_2.5") if r[0] == "匹配帧"]
check("match_from carries the earlier shot's last frame as the match reference",
      m == [("匹配帧", "out/E01/%s.last.png" % d["scenes"][0]["shots"][-1]["id"], F.REF_MATCH)], str(m))
rc, out = run("check", proj)
check("a match frame not made yet does not fail the gate (it is made during the run, like a chained frame)",
      rc == 0 and "reference file missing" not in out, out)
save(os.path.join(proj, "film.json"), film)

# ---------------------------------------------------------------- 2. the 720p_up finish
rc, out = run("budget", proj)
check("budget prices the 720p_up route and marks it chosen", "720p_up" in out and "<- chosen" in out.split("720p_up")[1].splitlines()[0], out)
rc, out = run("upscale", proj)
check("upscale is open to 720p_up and waits for passed shots", "not passed yet" in out, out)

# ---------------------------------------------------------------- 3. the edit


def stamp(t):
    return "00:00:%02d,%03d" % (int(t), round((t - int(t)) * 1000))


speech = {}
for i, sec in enumerate(LENGTHS):
    sid = "S%02d" % (i + 1)
    last = max(3.1, sec - 3.0)
    wins = ([] if i == 4 else [(1.5, 2.8)]) + [(last, last + 1.2)]
    speech[sid] = wins
    gate_expr = "+".join("between(t\\,%g\\,%g)" % w for w in wins)
    ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=24:d=%d" % sec, "-f", "lavfi",
       "-i", "aevalsrc=0.3*sin(2*PI*300*t)*(%s)+0.002*sin(2*PI*90*t):s=48000:d=%d" % (gate_expr, sec),
       "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", os.path.join(proj, "out", "E01", sid + ".mp4"))
    texts = ([] if i == 4 else ["这是第%d回" % (i + 1)]) + ["你回来了%d次" % (i + 1)]
    with open(os.path.join(proj, "post", "srt", sid + ".srt"), "w", encoding="utf-8") as handle:
        handle.write("\n".join("%d\n%s --> %s\n%s\n" % (k + 1, stamp(a), stamp(b), t) for k, ((a, b), t) in enumerate(zip(wins, texts))))

rc, out = run("compose", proj)
cut = os.path.join(proj, "out", "E01.draft.mp4")
check("compose makes the 16:9 cut", rc == 0 and os.path.isfile(cut), out)
w, h, dur = probe(cut) if os.path.isfile(cut) else (0, 0, 0)
check("the cut is 1920x1080", (w, h) == (1920, 1080), "%dx%d" % (w, h))
cues = load(os.path.join(proj, "post", "E01.cues.json"))
items = cues["items"]
check("the cue file is the wide layout with the bed", cues.get("layout") == "wide" and len(cues.get("music", [])) == 2, json.dumps(cues)[:300])
check("only the scene whose date changes comes in on a dissolve (the match scene is a cut)",
      [n for n, it in enumerate(items) if it.get("into") == "dissolve"] == [5], str([it.get("into") for it in items]))
trims = [it.get("trim") for it in items]
check("silent heads and tails are trimmed to 0.4 s around the words",
      trims[1] is not None and abs(trims[1][0] - 1.1) < 0.05 and abs(trims[1][1] - (speech["S02"][-1][1] + 0.4)) < 0.15, str(trims[1]))
check("the film's first shot keeps its head (the hook), and its tail is trimmed (film C's broken glass)",
      trims[0] is not None and trims[0][0] == 0.0 and abs(trims[0][1] - (speech["S01"][-1][1] + 0.4)) < 0.15, str(trims[0]))
saved = load(os.path.join(proj, "film.json"))
opt_out = json.loads(json.dumps(saved))
opt_out["scenes"][0]["shots"][0]["hold"] = "none"
save(os.path.join(proj, "film.json"), opt_out)
f_none = F.Film(proj)
rule = F.trim_rule(f_none, [x for x in f_none.shots() if not F.is_insert(x[1])], 0)
save(os.path.join(proj, "film.json"), saved)
f_kept = F.Film(proj)
kept = F.trim_rule(f_kept, [x for x in f_kept.shots() if not F.is_insert(x[1])], 0)
check("  \"hold\": \"none\" lets the first shot's head be trimmed like any other",
      rule and rule["head"] is True and kept and kept["head"] is False, "%s / %s" % (rule, kept))
check("a shot that opens on silent action marked as the hook keeps its head", trims[4] is not None and trims[4][0] == 0.0, str(trims[4]))
check("the shot before a dissolve keeps 0.9 s after its last word", trims[4][1] > LENGTHS[4] - 1.8 + 0.85, str(trims[4]))
expected = sum(int((t[1] - t[0]) * 30 + 0.5) / 30.0 if t else LENGTHS[k] for k, t in enumerate(trims)) - 0.5   # whole frames
check("the cut is as long as the trimmed shots less the dissolve", abs(dur - expected) < 0.05, "%.2f vs %.2f" % (dur, expected))
check("payoff shots lift the bed", [n for n, it in enumerate(items) if it.get("lift")] == [1, 3, 5, 7, 8], str([it.get("lift") for it in items]))
quiet = os.path.join(proj, "out", "E01.draft.nomusic.mp4")
check("the same film is written without the bed", os.path.isfile(quiet) and abs(probe(quiet)[2] - dur) < 0.05)
sound = load(os.path.join(proj, "out", "E01.draft.sound.json"))
check("the sound is measured: within 1 LU of -16, the bed there, no line stepped on",
      not sound["faults"] and abs(sound["film"]["loudness_lufs"] + 16) <= 1 and abs(sound["nomusic"]["loudness_lufs"] + 16) <= 1
      and sound["bed"]["present"] and sound["lines"] == 17 and not sound["stepped_on"], json.dumps(sound, ensure_ascii=False))
rc, out = run("check", proj)
check("check reports the measured sound of the latest cut", rc == 0 and "sound of E01.draft.mp4" in out and "lines stepped on" in out, out)
print("     (%s)" % sound["summary"])

import compose_episode as ce  # noqa: E402


def bed_gain_db(expr, at):
    """The bed's gain in dB at time `at`, from build_bed's volume expression."""
    import math
    value = eval(expr, {"__builtins__": {}}, {"t": at, "clip": lambda x, lo, hi: max(lo, min(hi, x))})
    return 20 * math.log10(value)


FR = ce.FPS
shape_ep = {"items": [{"offset": 0, "frames": 5 * FR}, {"offset": 5 * FR, "frames": 5 * FR, "lift": True}]}
shape_ev = [("bar", None, None, int(2.0 * FR), int(3.0 * FR), "主管，"), ("bar", None, None, int(7.0 * FR), int(8.0 * FR), "副总，")]
shape = getattr(ce, "bed_shape", lambda e, v: None)(shape_ep, shape_ev)
gains = [bed_gain_db(shape, x) for x in (2.5, 7.5, 6.2)] if shape else []
check("a line in a payoff shot nets the full 10 dB duck: the lift never reaches a line (film C's 「主管，」 at 6.9 dB)",
      len(gains) == 3 and abs(gains[0] - ce.DUCK_BED_DB) < 0.1 and abs(gains[1] - ce.DUCK_BED_DB) < 0.1, str(gains))
check("  the payoff shot's bed is still lifted where nobody speaks", len(gains) == 3 and abs(gains[2] - ce.LIFT_DB) < 0.1, str(gains))
# a soft line over a swelling bed: the fixed duck leaves it short, so the bed is ducked deeper there (film D's 「钥匙你拿着。」, 7.3 dB)
soft_dial, soft_bed = os.path.join(work, "soft_dial.wav"), os.path.join(work, "soft_bed.wav")
for path, vol in ((soft_dial, -20), (soft_bed, -27)):
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=440:d=4", "-af", "volume=%ddB" % vol, path], check=True)
soft_ev = [("bar", None, None, int(1.0 * FR), int(2.0 * FR), "钥匙你拿着。")]
short = getattr(ce, "short_lines", lambda *a: [])(FFMPEG, soft_ev, soft_dial, soft_bed, 0.0)
check("a line the bed sits 7 dB under is found short and ducked 4 dB deeper (to 11 dB)",
      len(short) == 1 and abs(short[0][2] - 4.0) < 0.3, str(short))
try:
    deep = bed_gain_db(ce.bed_shape(shape_ep, shape_ev[:1], [(1.85, 3.25, 4.0)]), 2.5)
except TypeError:
    deep = None
check("  and the bed's shape takes that extra duck under the line", deep is not None and abs(deep - (ce.DUCK_BED_DB - 4.0)) < 0.1, str(deep))
ce.BED_UNDER_DB, ce.DUCK_BED_DB = -6.0, 0.0                       # a bed louder than the voices, never ducked
loud_cut = os.path.join(work, "loud.mp4")
devnull = open(os.devnull, "w")
saved = sys.stdout, sys.stderr
sys.stdout = sys.stderr = devnull
try:
    ce.main([os.path.join(proj, "post", "E01.cues.json"), "-o", loud_cut])
finally:
    sys.stdout, sys.stderr = saved
bad = load(os.path.join(work, "loud.sound.json"))
check("a bed that steps on the lines is caught, line by line", len(bad["stepped_on"]) == 17 and any("under the line" in x for x in bad["faults"]),
      json.dumps(bad, ensure_ascii=False)[:500])

# a cut's sound faults gate the finished film, but not a re-take: that cut is going to be replaced
stale = dict(load(os.path.join(proj, "out", "E01.draft.sound.json")))
stale["faults"] = ["the bed is audible for only 79% of the film"]
stale_path = os.path.join(proj, "out", "E01.zz.sound.json")
save(stale_path, stale)
state_path = os.path.join(proj, ".film", "state.json")
kept = open(state_path, encoding="utf-8").read() if os.path.isfile(state_path) else None
st = json.loads(kept) if kept else {}
st["shots"] = {"S%02d" % (k + 1): {"status": "accepted", "tries": 1, "credits": 0} for k in range(len(LENGTHS))}
os.makedirs(os.path.dirname(state_path), exist_ok=True)
save(state_path, st)
rc_done, out_done = run("check", proj)
st["shots"]["S03"]["status"] = "failed"
save(state_path, st)
rc_open, out_open = run("check", proj)
if kept is None:
    os.remove(state_path)
else:
    with open(state_path, "w", encoding="utf-8") as handle:
        handle.write(kept)
os.remove(stale_path)
check("a cut's sound fault gates a finished film, and is only a note while a shot is re-taken",
      "\nsound: the bed is audible" in out_done and rc_done != 0
      and "note: sound of the cut being replaced: the bed is audible" in out_open and "\nsound: the bed" not in out_open,
      (out_done[-300:], out_open[-300:]))

# ---------------------------------------------------------------- 3b. the series grade, on by default
plan = load(os.path.join(proj, "post", "E01.plan.json"))
check("compose grades the picture by default: the plan and the cue file both say \"film\"",
      plan.get("grade") == "film" and cues.get("grade") == "film", (plan.get("grade"), cues.get("grade")))
one = dict(cues, items=cues["items"][:1], music=[])
lumas = {}
for g in ("film", "none"):
    path = os.path.join(proj, "post", "one.%s.cues.json" % g)
    save(path, dict(one, grade=g))
    sys.stdout = sys.stderr = devnull
    try:
        ce.main([path, "-o", os.path.join(work, "one.%s.mp4" % g)])
    finally:
        sys.stdout, sys.stderr = saved
    ff("-ss", "0.5", "-i", os.path.join(work, "one.%s.mp4" % g), "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", os.path.join(work, "g.raw"))
    px = open(os.path.join(work, "g.raw"), "rb").read()
    corner = [px[y * 1920 + x] for y in range(1000, 1080, 4) for x in list(range(0, 120, 4)) + list(range(1800, 1920, 4))]
    centre = [px[y * 1920 + x] for y in range(440, 640, 4) for x in range(860, 1060, 4)]
    lumas[g] = (sum(corner) / float(len(corner)), sum(centre) / float(len(centre)))
check("the grade darkens the corners (vignette) and leaves the middle of the picture about where it was",
      lumas["film"][0] < lumas["none"][0] - 4 and abs(lumas["film"][1] - lumas["none"][1]) < 8, lumas)
save(os.path.join(proj, "post", "bad.cues.json"), dict(one, grade="teal"))
bad_grade = subprocess.run([sys.executable, os.path.join(TOOLS, "compose_episode.py"), os.path.join(proj, "post", "bad.cues.json"), "--check"],
                           capture_output=True, text=True)
check("an unknown grade is refused", bad_grade.returncode != 0 and "unknown grade" in bad_grade.stdout + bad_grade.stderr,
      (bad_grade.stdout + bad_grade.stderr)[-300:])
d = load(os.path.join(proj, "film.json"))
save(os.path.join(proj, "film.json"), dict(d, grade="none"))
os.environ.update(ENV)                      # the stand-in music library, as the runs above have it
F.build_plan(F.Film(proj), False)
check("a film that says \"grade\": \"none\" is composed ungraded", load(os.path.join(proj, "post", "E01.plan.json")).get("grade") == "none")
save(os.path.join(proj, "film.json"), d)

# ---------------------------------------------------------------- 3c. a post-only cut on a take
d = load(os.path.join(proj, "film.json"))


def with_cut(cut, why="a lurch before the first word"):
    e = json.loads(json.dumps(d))
    for sc in e["scenes"]:
        for sh in sc["shots"]:
            if sh["id"] == "S05":
                sh["cut"] = cut
                if why:
                    sh["cut_why"] = why
    save(os.path.join(proj, "film.json"), e)


with_cut([2.0, None], why="")
rc, out = run("check", proj)
check("a cut without a reason is refused", rc != 0 and "cut_why" in out, out[-300:])
with_cut([2.0, None])
F.build_plan(F.Film(proj), False)
mc = subprocess.run([sys.executable, os.path.join(TOOLS, "make_cues.py"), os.path.join(proj, "post", "E01.plan.json")], capture_output=True, text=True)
cut_items = load(os.path.join(proj, "post", "E01.cues.json"))["items"] if mc.returncode == 0 else []
check("a cut brings the shot in at its in-point; the silent tail is still cut by the rule",
      len(cut_items) == 9 and cut_items[4].get("trim", [0])[0] == 2.0 and 7.0 <= cut_items[4]["trim"][1] < 8.0, (mc.stdout + mc.stderr)[-300:] + str(cut_items[4:5]))


def with_pieces(pieces, sid="S04"):
    e = json.loads(json.dumps(d))
    for sc in e["scenes"]:
        for sh in sc["shots"]:
            if sh["id"] == sid:
                sh.update(cut=pieces, cut_why="a dead hold between the two lines")
    save(os.path.join(proj, "film.json"), e)


with_pieces([[1.0, 3.2], [4.6, None]])
plan_path = F.build_plan(F.Film(proj), False)
mc = subprocess.run([sys.executable, os.path.join(TOOLS, "make_cues.py"), plan_path], capture_output=True, text=True)
pc = load(os.path.join(proj, "post", "E01.cues.json")) if mc.returncode == 0 else {"items": []}
s04 = [it for it in pc["items"] if it["file"].endswith("/S04.mp4")]
check("a take cut in pieces plays each piece, with only the lines inside it, and the bed still starts on its shot",
      len(pc["items"]) == 10 and len(s04) == 2 and 1.0 <= s04[0]["trim"][0] <= 1.15 and s04[1]["trim"][0] >= 4.6
      and [b["text"] for b in s04[0]["bar"]] == ["这是第4回"] and [b["text"] for b in s04[1]["bar"]] == ["你回来了4次"]
      and load(plan_path)["music"][1]["from"] == 6, json.dumps(s04, ensure_ascii=False)[:500] + " music " + json.dumps(load(plan_path).get("music")))
with_pieces([[1.0, 2.0], [4.6, None]])
F.build_plan(F.Film(proj), False)
mc = subprocess.run([sys.executable, os.path.join(TOOLS, "make_cues.py"), plan_path], capture_output=True, text=True)
check("a piece that ends inside a line is refused", mc.returncode != 0 and "cuts into a spoken line" in mc.stdout + mc.stderr, (mc.stdout + mc.stderr)[-300:])
with_pieces([[4.6, None], [1.0, 3.2]])
rc, out = run("check", proj)
check("pieces out of order are refused", rc != 0 and "a list of such pieces in order" in out, out[-300:])
with_cut([5.5, None])
F.build_plan(F.Film(proj), False)
mc = subprocess.run([sys.executable, os.path.join(TOOLS, "make_cues.py"), os.path.join(proj, "post", "E01.plan.json")], capture_output=True, text=True)
check("a cut that falls inside a spoken line is refused", mc.returncode != 0 and "cuts into a spoken line" in mc.stdout + mc.stderr,
      (mc.stdout + mc.stderr)[-300:])
save(os.path.join(proj, "film.json"), d)
F.build_plan(F.Film(proj), False)
subprocess.run([sys.executable, os.path.join(TOOLS, "make_cues.py"), os.path.join(proj, "post", "E01.plan.json")], capture_output=True, text=True)


def gray(path, at=None):
    raw = os.path.join(work, "cmp.raw")
    ff(*((["-ss", str(at)] if at is not None else []) + ["-i", path, "-frames:v", "1", "-vf", "scale=160:90", "-pix_fmt", "gray", "-f", "rawvideo", raw]))
    return open(raw, "rb").read()


def apart(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / float(len(a))


s05 = os.path.join(proj, "out", "E01", "S05.mp4")
with_cut([1.0, 4.0])
F.last_frame(F.Film(proj), "S05")
at_out = gray(os.path.join(proj, "out", "E01", "S05.last.png"))
save(os.path.join(proj, "film.json"), d)
F.last_frame(F.Film(proj), "S05")
at_end = gray(os.path.join(proj, "out", "E01", "S05.last.png"))
e = json.loads(json.dumps(d))
e["scenes"][1]["shots"][1]["stages"][0].pop("silent")
save(os.path.join(proj, "film.json"), e)
F.build_plan(F.Film(proj), False)
mc = subprocess.run([sys.executable, os.path.join(TOOLS, "make_cues.py"), os.path.join(proj, "post", "E01.plan.json")], capture_output=True, text=True)
quiet_items = load(os.path.join(proj, "post", "E01.cues.json"))["items"] if mc.returncode == 0 else []
check("in the edit, silent action that is not marked keeps 1.5 s before the first word (marked, it is kept whole)",
      len(quiet_items) == 9 and abs(quiet_items[4].get("trim", [0])[0] - 3.5) < 0.05, (mc.stdout + mc.stderr)[-300:] + str(quiet_items[4:5]))
save(os.path.join(proj, "film.json"), d)
check("the next shot chains from the frame at a cut's out-point, not the take's last frame",
      apart(at_out, gray(s05, 3.95)) < 1 and apart(at_out, at_end) > 2, str((apart(at_out, gray(s05, 3.95)), apart(at_out, at_end))))

# ---------------------------------------------------------------- 3d. shown, not told: an insert over a line, the told event
INSERT = {"id": "S04b", "seconds": 4, "over": {"shot": "S04", "at": 1.6}, "cut": [0.5, 2.5], "cut_why": "the bell at its swing",
          "hands_visible": False, "hands_none": "an insert of the bell", "people": {}, "setup": ["钟楼在院子东头。"],
          "track": "钟自己响了。", "ending": "最后一帧停在铜钟的特写上，仰视。",
          "stages": [{"seconds": 4, "text": "钟楼上那口铜钟没有人碰，钟身自己荡了起来，钟口划过一道弧，<当——一声钟鸣>"}]}
red = os.path.join(proj, "out", "E01", "S04b.mp4")
ff("-f", "lavfi", "-i", "color=c=red:s=1280x720:r=24:d=4", "-f", "lavfi", "-i", "sine=f=1000:sample_rate=48000:d=4",
   "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", red)
base_cut, base_quiet = os.path.join(work, "base.mp4"), os.path.join(work, "base.nomusic.mp4")
rc, out = run("compose", proj)
shutil.copy(cut, base_cut)
shutil.copy(quiet, base_quiet)
base_items = load(os.path.join(proj, "post", "E01.cues.json"))["items"]
base_music = [(st["file"], st["seconds"]) for st, _ in F.music_tracks(F.Film(proj))]


def with_insert(change=None):
    e = json.loads(json.dumps(d))
    e["scenes"][1]["shots"].insert(1, json.loads(json.dumps(INSERT)))
    if change:
        change(e)
    save(os.path.join(proj, "film.json"), e)
    return e


with_insert()
rc, out = run("check", proj)
payoffs = [x for x in out0.splitlines() if x.startswith("payoffs at")]
check("an insert passes check and takes no runtime: the payoffs keep their times",
      rc == 0 and payoffs and payoffs[0] in out, out[-1500:])
fi = F.Film(proj)
sc_i = fi.d["scenes"][1]
model = F.MODELS[fi.d["finish"]]
tails = {sh["id"]: [p for a, p, _ in fi.refs(sc_i, sh, n, model) if a == "前段尾帧"] for n, sh in enumerate(sc_i["shots"])}
check("an insert does not chain, and the shot after it chains from the host, not the insert",
      tails["S04b"] == [] and tails["S05"] == ["out/E01/S04.last.png"], str(tails))
rc, out = run("compose", proj)
ins_items = load(os.path.join(proj, "post", "E01.cues.json"))["items"] if rc == 0 else []
host = [it for it in ins_items if it["file"].endswith("/S04.mp4")]
base_host = [it for it in base_items if it["file"].endswith("/S04.mp4")]
check("the host keeps its trim, its lines and their subtitle times exactly; the insert rides on it, picture only",
      rc == 0 and len(ins_items) == len(base_items) and host and host[0].get("bar") == base_host[0].get("bar")
      and host[0].get("trim") == base_host[0].get("trim") and host[0].get("cutaway", [{}])[0].get("t") == [1.6, 3.6],
      out[-400:] + json.dumps(host, ensure_ascii=False)[:400])
ins_music = [(st["file"], st["seconds"]) for st, _ in F.music_tracks(F.Film(proj))]
check("the bed is the same: each stretch keeps its length and its track (an insert adds no time to a stretch)",
      ins_music == base_music, str((base_music, ins_music)))
check("the cut runs exactly as long as without the insert", os.path.isfile(cut) and abs(probe(cut)[2] - probe(base_cut)[2]) < 0.02,
      "%s vs %s" % (probe(cut)[2] if os.path.isfile(cut) else None, probe(base_cut)[2]))
changed, reds = 0, 0
for k in range(int(dur * 4)):
    t = k / 4.0
    a, b = gray(cut, t), gray(base_cut, t)
    if apart(a, b) > 3:
        changed += 1
        mean = sum(a) / float(len(a))
        reds += sum(abs(x - mean) for x in a) / len(a) < 8 < apart(a, b)    # the flat red insert, not the busy test card
check("the picture changes for the insert's 2 s only, and what shows there is the insert (flat red, not the test card)",
      7 <= changed <= 9 and reds == changed, "changed %d samples, %d red" % (changed, reds))


def pcm(path):
    raw = subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    return [abs(int.from_bytes(raw[i:i + 2], "little", signed=True)) for i in range(0, len(raw) - 1, 2)]


qa, qb = pcm(quiet), pcm(base_quiet)
worst = max(abs(sum(qa[i:i + 800]) - sum(qb[i:i + 800])) / 800.0 for i in range(0, min(len(qa), len(qb)) - 800, 800))
check("the sound under the insert is the host's: the no-music cut sounds the same with and without it", worst < 30, "worst %.1f" % worst)
with_insert(lambda e: e["scenes"][1]["shots"][1]["over"].update(at=7.5))
rc, out = run("compose", proj)
check("an insert placed past the picture kept of its host is refused", rc != 0 and "outside the picture kept of the host" in out, out[-300:])
with_insert(lambda e: e["scenes"][1]["shots"][1].update(lines=[["村长", "当"]]))
rc, out = run("check", proj)
check("an insert has no lines of its own", rc != 0 and "an insert has no lines" in out, out[-300:])
with_insert(lambda e: e["scenes"][1]["shots"][1]["over"].update(shot="S09"))
rc, out = run("check", proj)
check("an insert names an earlier host", rc != 0 and "\"over\" is" in out, out[-300:])


def bell_said(e):
    sh = e["scenes"][1]["shots"][0]
    sh["lines"][0][1] = "钟响了第4回"
    sh["stages"][0]["text"] = sh["stages"][0]["text"].replace("这是第4回", "钟响了第4回")


e = json.loads(json.dumps(d))
bell_said(e)
save(os.path.join(proj, "film.json"), e)
rc, told = run("check", proj)
with_insert(bell_said)
rc_shown, shown_out = run("check", proj)
e["offscreen"] = {"钟": "the bell is heard from the next valley; it is never in sight"}
save(os.path.join(proj, "film.json"), e)
rc_off, off_out = run("check", proj)
check("a line that announces the turn event with no shot showing it is warned; an insert that shows it, or \"offscreen\", clears it",
      "warning: S04 says 「钟响了第4回」 but no shot shows the 钟" in told and "no shot shows" not in shown_out
      and "no shot shows" not in off_out and rc_shown == 0, told[-400:] + shown_out[-300:])
e = json.loads(json.dumps(d))
for sh in e["scenes"][0]["shots"]:
    sh["ending"] = "最后一帧停在村长胸口以上的平视近景上。"
save(os.path.join(proj, "film.json"), e)
rc, same = run("check", proj)
e["scenes"][0]["shots"][1]["ending"] = "最后一帧停在村长胸口以上的俯视近景上。"
save(os.path.join(proj, "film.json"), e)
rc, varied = run("check", proj)
check("three shots in a row on one size class and angle are warned at plan time; changing the angle of the middle one clears it",
      "warning: S01 to S03, 3 shots in a row, settle on the same framing (medium, level)" in same and "same framing" not in varied,
      same[-400:] + varied[-300:])
check("a film with payoffs and no climax marked is told to mark one", "no shot is marked \"climax\"" in out0, out0[-400:])


def climax(change):
    e = json.loads(json.dumps(d))
    sh = e["scenes"][2]["shots"][0]                     # S06: 9 s, stages of 4 and 5 s
    sh["climax"] = "车队进村"
    change(sh)
    save(os.path.join(proj, "film.json"), e)
    return run("check", proj)[1]


whole = climax(lambda sh: None)
brief = climax(lambda sh: (sh["stages"][0].update(seconds=8), sh["stages"][1].update(seconds=1, climax=True)))
bits = climax(lambda sh: sh.update(cut=[[0.5, 1.2], [5.0, None]], cut_why="the lunge and the frost"))
check("a climax beat of 2 s or more, kept whole, passes; a 1 s beat is warned",
      "climax" not in whole.split("payoffs at")[1] and "S06 stage 2, the climax beat, runs 1 s" in brief, whole[-300:] + brief[-300:])
check("a cut that leaves the climax shot in fragments, or drops the beat, is warned (film B's #7-#9)",
      "fragments (0.7 s)" in bits and "does not keep the climax beat (stage 2" in bits, bits[-500:])


def relay(change):
    e = json.loads(json.dumps(film))
    sh = e["scenes"][0]["shots"][0]                     # S01: 村长 on screen; I say 「到了」, heard in the room and in his phone
    sh["lines"].append(["我", "到了"])
    sh["stages"][1]["text"] += "画外响起主人公的声音：“到了”，同一个声音也从村长手里的手机里传出来。"
    change(sh)
    save(os.path.join(proj, "film.json"), e)
    return run("check", proj)


rc1, bare = relay(lambda sh: None)
rc2, loose = relay(lambda sh: sh.update(heard_through={"到了": "村长手里的手机"}))
rc3, shut = relay(lambda sh: (sh.update(heard_through={"到了": "村长手里的手机"}),
                              sh["stages"][1].update(text=sh["stages"][1]["text"] + "村长的嘴唇一直闭着不动。")))
rc4, onscreen = relay(lambda sh: (sh.update(heard_through={"你回来了1次": "我手里的手机"}),
                                  sh["stages"][1].update(text=sh["stages"][1]["text"] + "村长的嘴唇一直闭着不动。")))
check("a line heard through a phone as well as live stops check until it is named in heard_through", rc1 != 0
      and "S01 stage 2: a line is heard through a phone or speaker as well as live" in bare, bare[-400:])
check("  named, it stops until the stage says the listener's lips stay closed", rc2 != 0 and "keeps their lips closed" in loose, loose[-400:])
check("  with the lips closed and the speaker off screen (me), it passes", rc3 == 0 and "heard" not in shut.split("payoffs at")[1], shut[-400:])
check("  a speaker on screen may not be heard twice", rc4 != 0 and "says it off screen" in onscreen, onscreen[-400:])
e = json.loads(json.dumps(film))
e["scenes"][0]["shots"][0]["heard_through"] = {"到了": "村长手里的手机"}
items = F.look_items(F.Film(proj), e["scenes"][0], e["scenes"][0]["shots"][0])
check("  the look-through checklist asks that no mouth moves on it", any("到了" in x and "嘴唇一直闭着" in x for x in items), str(items))
save(os.path.join(proj, "film.json"), d)
os.remove(red)
run("compose", proj)

# ---------------------------------------------------------------- 4. the text: no strip, premise on the left
frame = os.path.join(work, "f.raw")
ff("-ss", "1.0", "-i", cut, "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", frame)
raw = open(frame, "rb").read()
rows = [raw[y * 1920:(y + 1) * 1920] for y in range(1080)]
check("no subtitle strip is drawn", not any(sum(1 for v in r if v < 12) > 1700 for r in rows[850:1000]))
premise = [y for y in range(480, 640) if sum(1 for v in rows[y][60:700] if v > 200) > 5]
check("the premise is drawn on the left in the middle of the frame", len(premise) > 30, str(premise[:3]))

# ---------------------------------------------------------------- 5. the judging kit and the test marker
rc, out = run("sheet", proj, "--cut", cut)
pack_path = os.path.join(proj, "review", "E01.draft", "pack.md")
pack = open(pack_path, encoding="utf-8").read() if os.path.isfile(pack_path) else ""
check("sheet writes the shot sheet and the transcript", rc == 0 and os.path.isfile(os.path.join(proj, "review", "E01.draft", "shots-1.jpg"))
      and "## shots" in pack and "这是第1回" in pack, out)
check("the pack does not name the film, the project or the pipeline", "回村" not in pack and "film" not in pack.lower().replace("film.", ""), pack[:300])
check("every command shows a test film is a test", out.startswith("TEST FILM: offline test of the 16:9 path"), out[:120])

# ---------------------------------------------------------------- 6. intake writes a 16:9 film
fresh = os.path.join(work, "fresh")
rc, out = run("intake", os.path.join(ROOT, "examples", "nvidia-2001", "source", "script.txt"), fresh)
made = load(os.path.join(fresh, "film.json")) if os.path.isfile(os.path.join(fresh, "film.json")) else {}
check("intake writes a new film as 16:9, 720p_up, the 16:9 timings, the warm look and a music skeleton",
      made.get("aspect") == "16:9" and made.get("finish") == "720p_up" and made.get("titles") == {"premise_seconds": 3, "date_seconds": 3}
      and made.get("styles", {}).get("warm") == F.WARM_LOOK and "stretches" in made.get("music", {}), out)
import develop  # noqa: E402
sheet_md = open(os.path.join(fresh, "DECISIONS.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(fresh, "DECISIONS.md")) else ""
check("intake prices its guess and sets the film's re-take rate from the study's measured 55% (films A-C), not a hoped 30%",
      develop.REROLL == 0.55 and made.get("reroll_rate") == develop.REROLL and "按 55% 重做估的" in sheet_md, sheet_md[-600:])
check("intake writes the reference-image style (styles.asset), so a fresh film does not depend on filling it by hand",
      made.get("styles", {}).get("asset") == F.ASSET_LOOK and F.ASSET_LOOK)

shutil.rmtree(work, ignore_errors=True)
print("\n" + ("all steps hold" if not failures else "%d step(s) failed: %s" % (len(failures), "; ".join(failures))))
sys.exit(1 if failures else 0)
