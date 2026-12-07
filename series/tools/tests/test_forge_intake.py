#!/usr/bin/env python3
"""Offline test of taking in the story agent's own output (studio-drama-pov-scriptwriter: output/<date>-<name>/
script.json) with forge_intake.py and `film.py intake`. Rents nothing, spends nothing.

    python3 tests/test_forge_intake.py      ends with "all steps hold"

Set FORGE_DIR to a clone of the story agent to also run its bundled examples (examples/*.json) through intake.
"""
import copy
import glob
import json
import os
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS)
import forge_intake  # noqa: E402

work = tempfile.mkdtemp(prefix="forge-")
failures = []


def check(what, ok, detail=""):
    print("%-4s %s%s" % ("ok" if ok else "FAIL", what, "" if ok or not detail else "  -> " + str(detail)[-500:]))
    if not ok:
        failures.append(what)


def run(*args):
    done = subprocess.run([sys.executable, os.path.join(TOOLS, "film.py")] + list(args), capture_output=True, text=True,
                          env=dict(os.environ, JIMENG_SERIES_HOME=os.path.join(work, "home")))
    return done.returncode, done.stdout + done.stderr


# The shape the story agent writes (its examples/layoff_twist_demo.json and life_sim_1977_2023_demo.json), invented here.
SCRIPT = {
    "meta": {"title": "《端盘子的人，是董事长》", "topic": "测试", "mode": "B", "target_duration_sec": 30, "aspect_ratio": "9:16", "form": "gag"},
    "bible": {
        "characters": [
            {"id": "char_me", "name": "我（第一人称POV主角）", "role": "protagonist", "voice_tone": "平静"},
            {"id": "char_li", "name": "李经理", "role": "antagonist", "voice_tone": "尖"},
            {"id": "char_crowd", "name": "宴会厅里的一众同事（前后反差）", "role": "crowd", "voice_tone": "杂"},
        ],
        "scenes": [
            {"id": "scene_hall", "name": "酒店宴会厅", "layout": "圆桌", "lighting": "暖", "ambience": "觥筹交错"},
            {"id": "scene_stage", "name": "宴会厅舞台", "layout": "台", "lighting": "追光", "ambience": "掌声"},
        ],
    },
    "shots": [
        {"shot_id": 1, "scene_id": "scene_hall", "characters": ["char_me", "char_li"], "visual_action": "李经理把托盘推到我手里。",
         "speaker": "char_li", "dialogue_tone": "（不耐烦）", "dialogue": "愣着干嘛？端稳了，别丢人。", "overlay_caption": "年会当晚",
         "sfx": "杯碟声", "bgm_cue": "轻"},
        {"shot_id": 2, "scene_id": "scene_hall", "characters": ["char_me"], "visual_action": "我低头看托盘上的香槟。",
         "speaker": "char_me", "dialogue_tone": "平静", "dialogue": "好，我端稳。", "overlay_caption": "*大事不妙"},
        {"shot_id": 3, "scene_id": "scene_hall", "characters": ["char_crowd"], "visual_action": "同事们哄笑。",
         "speaker": "char_crowd", "dialogue_tone": "起哄", "dialogue": "主持人说：董事长马上到！", "overlay_caption": ""},
        {"shot_id": 4, "scene_id": "scene_stage", "characters": ["char_me", "char_li"], "visual_action": "追光落在我身上。",
         "speaker": "char_me", "dialogue_tone": "", "dialogue": "李经理，托盘你来端。", "overlay_caption": "八点整"},
        {"shot_id": 5, "scene_id": "scene_stage", "characters": ["char_li"], "visual_action": "李经理手里的酒杯掉在地上。",
         "speaker": "", "dialogue_tone": "", "dialogue": "", "overlay_caption": ""},
    ],
}
DIALOGUE = [s["dialogue"] for s in SCRIPT["shots"] if s["dialogue"]]


def words(text):
    return "".join(ch for ch in text if ch.isalnum())


# 1. the conversion itself
text, notes, expected = forge_intake.convert(copy.deepcopy(SCRIPT))
again, _, _ = forge_intake.convert(copy.deepcopy(SCRIPT))
check("the same script.json gives the same text, byte for byte", text == again)
check("every line comes back from intake.parse word for word, speaker by speaker", forge_intake.verify(text, expected) == [],
      forge_intake.verify(text, expected))
check("片头 is the title split at its punctuation", "片头：端盘子的人 / 是董事长" in text, text[:80])
check("the protagonist speaks as 主人公", "主人公（平静）：好，我端稳。" in text, text)
check("a new scene where the scene changes, dated from its caption", "画面一：（年会当晚）" in text and "画面二：（八点整）" in text, text)
check("出场 lists everyone but me, named before any bracket", "出场：李经理、宴会厅里的" in text, text)
check("a caption that is not a time is listed, not carried", "*大事不妙" not in text and any("*大事不妙" in n for n in notes), notes)
check("a script under the series' 60 s is called SHORT, with how to ask again", any(n.startswith("SHORT") and "16:9" in n for n in notes), notes)
long_one = copy.deepcopy(SCRIPT)                                  # SHORT is judged by spoken characters, not its seconds
long_one["shots"][1]["dialogue"] = "好，我端稳。" * 30
check("  and a long enough one is not", not any(n.startswith("SHORT") for n in forge_intake.convert(long_one)[1]))
check("sound and music cues are listed as not carried", any("sfx, bgm_cue" in n for n in notes), notes)
check("a colon inside a line is written so it stays one line, and listed",
      "主持人说，董事长马上到！" in text and any("colon" in n for n in notes), notes)
named = copy.deepcopy(SCRIPT)                                      # film C: 新董事长, role 主角「我」, id char_me
named["bible"]["characters"][0].update(name="新董事长", role="主角「我」：被派去年会端盘子的董事长")
named_text, named_notes, _ = forge_intake.convert(named)
check("the protagonist is found by role 主角「我」 or id char_me, not only by name",
      "主人公（平静）：好，我端稳。" in named_text and "新董事长" not in named_text.split("出场：")[1].split("\n")[0]
      and not any("third person" in n for n in named_notes), named_text)
other = copy.deepcopy(named)
other["bible"]["characters"][0]["id"] = "char_ceo"
for sh in other["shots"]:
    sh["characters"] = ["char_ceo" if c == "char_me" else c for c in sh["characters"]]
    sh["speaker"] = "char_ceo" if sh["speaker"] == "char_me" else sh["speaker"]
lead = copy.deepcopy(SCRIPT)                                      # run 2: 新来的, role 主角：…, id xinlaide
lead["bible"]["characters"][0].update(id="xinlaide", name="新来的", role="主角：被当成行政部新人的新任董事长")
for sh in lead["shots"]:
    sh["characters"] = ["xinlaide" if c == "char_me" else c for c in sh["characters"]]
    sh["speaker"] = "xinlaide" if sh["speaker"] == "char_me" else sh["speaker"]
lead_text, lead_notes, _ = forge_intake.convert(lead)
check("the one character whose role is 主角 is 主人公 when nobody is 我, and that is noted",
      "主人公（平静）：好，我端稳。" in lead_text and any("one lead" in n for n in lead_notes), lead_notes)
check("action lines that film the lead from outside are counted and named THIRD PERSON",
      not any(n.startswith("THIRD PERSON") for n in lead_notes))
outside = copy.deepcopy(lead)
outside["shots"][1]["visual_action"] = "新来的面朝镜头，低头看托盘上的香槟。"
third = [n for n in forge_intake.convert(outside)[1] if n.startswith("THIRD PERSON")]
check("  (none in a script that keeps to what I see; one here)", len(third) == 1 and "1 of 5" in third[0] and "新来的" in third[0], third)
film_py = open(os.path.join(TOOLS, "film.py"), encoding="utf-8").read()
check("SHORT uses film.py's own density floor",
      "MIN_CHARS_PER_MIN = %d " % forge_intake.MIN_CHARS_PER_MIN in film_py)
check("  by role alone", "主人公（平静）：好，我端稳。" in forge_intake.convert(other)[0])
tampered = text.replace("别丢人", "别丢脸")
check("a line changed after conversion is caught", any("别丢人" in f for f in forge_intake.verify(tampered, expected)),
      forge_intake.verify(tampered, expected))
moved = text.replace("李经理（不耐烦）：", "主人公（不耐烦）：")
check("a line given to the wrong speaker is caught", any("speaker" in f for f in forge_intake.verify(moved, expected)),
      forge_intake.verify(moved, expected))
dropped = text.replace("主人公（平静）：好，我端稳。\n", "")
check("a dropped line is caught", forge_intake.verify(dropped, expected) != [])

# 2. film.py intake on the story agent's output folder
out_dir = os.path.join(work, "output", "2026-12-07-test")
os.makedirs(out_dir)
with open(os.path.join(out_dir, "script.json"), "w", encoding="utf-8") as handle:
    json.dump(SCRIPT, handle, ensure_ascii=False, indent=1)
with open(os.path.join(out_dir, "script.md"), "w", encoding="utf-8") as handle:
    handle.write("# 端盘子的人，是董事长\n")
for n, given in enumerate((out_dir, os.path.join(out_dir, "script.json"), os.path.join(out_dir, "script.md"))):
    proj = os.path.join(work, "film%d" % n)
    code, out = run("intake", given, proj)
    check("intake takes %s" % os.path.basename(given), code == 0, out)
    if code:
        continue
    film = json.load(open(os.path.join(proj, "film.json"), encoding="utf-8"))
    said = [s for sc in film["scenes"] for _, s in sc["lines"]]
    check("  film.json has every line of the script.json, in order, word for word (%s)" % os.path.basename(given),
          [words(s) for s in said] == [words(s) for s in DIALOGUE], said)
    check("  the script.json and the converted script are kept in source/",
          all(os.path.isfile(os.path.join(proj, "source", f)) for f in ("script.json", "script.txt", "forge-notes.txt"))
          and film["source"] == os.path.join("source", "script.txt"), film.get("source"))
    check("  the premise comes from the title", film["premise"] == ["端盘子的人", "是董事长"], film["premise"])

# 3. a script whose line would not come through stops the intake
bad = copy.deepcopy(SCRIPT)
bad["bible"]["characters"][1]["name"] = "画面"                     # intake reads 画面： as description, not a speaker
bad_path = os.path.join(work, "bad.json")
with open(bad_path, "w", encoding="utf-8") as handle:
    json.dump(bad, handle, ensure_ascii=False)
code, out = run("intake", bad_path, os.path.join(work, "film-bad"))
check("a line that would not come through word for word stops the intake", code != 0 and "word for word" in out, out)
check("  and writes no film.json", not os.path.exists(os.path.join(work, "film-bad", "film.json")))

# 4. the story agent's bundled examples, when a clone is at hand
forge = os.environ.get("FORGE_DIR", "")
for path in sorted(glob.glob(os.path.join(forge, "examples", "*.json"))) if forge else []:
    d = json.load(open(path, encoding="utf-8"))
    proj = os.path.join(work, "ex-" + os.path.basename(path)[:-5])
    code, out = run("intake", path, proj)
    check("bundled example %s goes through intake" % os.path.basename(path), code == 0, out)
    if code == 0:
        film = json.load(open(os.path.join(proj, "film.json"), encoding="utf-8"))
        said = [words(s) for sc in film["scenes"] for _, s in sc["lines"]]
        want = [words(s["dialogue"]) for s in d["shots"] if (s.get("dialogue") or "").strip()]
        check("  every one of its %d lines is in film.json word for word" % len(want), said == want)
if not forge:
    print("(set FORGE_DIR to a clone of studio-drama-pov-scriptwriter to run its bundled examples too)")

print("all steps hold" if not failures else "%d step(s) failed: %s" % (len(failures), "; ".join(failures)))
sys.exit(1 if failures else 0)
