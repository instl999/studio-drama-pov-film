#!/usr/bin/env python3
"""A script from the story agent (studio-drama-pov-scriptwriter, its `/drama` command), turned into this series'
script format (series/DEVELOP.md, section 6), so `film.py intake` reads it without guessing.

    python3 forge_intake.py OUTPUT_DIR | script.json [--out E01.txt]     print or write the script, and a report

The story agent writes `output/<date>-<name>/script.json`: `bible.characters` and `bible.scenes`, and `shots`, each
with a scene, a speaker (a character id), one line (`dialogue`) with how it is said (`dialogue_tone`), what is seen
(`visual_action`) and an on-screen caption (`overlay_caption`). Each becomes:

    片头：<the title, split at its punctuation, when each part is 9 characters or fewer>
    集：E01
    画面N：（<the date caption>）     a new scene where the story agent's scene changes, or a caption names a new time
                                     (its first number or time word: 1977年·冬 and 1977·参加高考 stay one scene)
    地点：<the scene's name>，<its ambience>
    出场：<everyone but me who is seen or speaks in it>
    △ <visual_action>
    <speaker>（<dialogue_tone>）：<dialogue>          the protagonist (a first-person / POV character) is 主人公

Deterministic: the same script.json gives the same text, byte for byte. Every line is carried word for word: the
text is read back with intake.parse before it is given out, and any line whose words or speaker came back different
stops the conversion (`verify`). What has no place in this format (sound and music cues, captions that are not a
time, the hook variants, the story agent's own aspect and length) is listed in the report, not dropped silently;
so is a colon inside a line, written as 「，」 because intake starts a new line at every colon.
A script.md is not read: its script.json beside it is.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import intake  # noqa: E402

POV = re.compile(r"第一人称|POV|主人公|^我|[「“\"『]我[」”\"』]", re.I)
                                    # the story agent's own test (第一人称|POV), plus 主人公, a name 我…, a role 主角「我」
POV_ID = "char_me"                  # the id the story agent gives the protagonist
TIME = re.compile(r"\d+|[零一二三四五六七八九十两半]+(?:年|月|日|天|点|时|小时|分钟)|年代|"
                  r"当晚|今晚|当天|次日|翌日|第二天|深夜|凌晨|清晨|傍晚|夜里|午后|中午|早上|晚上")
                                                             # a caption that names a time; "*..." is flower text
SERIES_MIN, SERIES_ASK = 60, 75                               # this series' shortest film, and the length to ask for
MIN_CHARS_PER_MIN = 132     # film.py's density floor: at fewer spoken characters a minute, check says cut silent action
OUTSIDE = re.compile(r"镜头|前景|后景|画面[左右上下中]|侧身|背对|越过[^，。；]{0,6}肩")   # where a body sits in the frame
LEAD_ROLE = re.compile(r"^\s*主角|主角\s*$")                    # a role "主角：…" or "打工人主角": the story's lead
NAME_MAX = 6                                                 # intake reads a speaker label of 6 characters or fewer
CN = "零一二三四五六七八九"


def cn(n):
    """1..99 -> 一..九十九, the way the series numbers its scenes."""
    tens, ones = divmod(n, 10)
    return ((CN[tens] if tens > 1 else "") + "十" if tens else "") + (CN[ones] if ones or not tens else "")


def load(path):
    """An output folder, its script.json or the script.md beside it. -> (the script, the file it came from)."""
    if os.path.isdir(path):
        path = os.path.join(path, "script.json")
    elif path.lower().endswith(".md"):
        path = os.path.join(os.path.dirname(path), "script.json")
    if not os.path.isfile(path):
        sys.exit("forge_intake: no script.json at %s" % path)
    with open(path, encoding="utf-8") as handle:
        return json.load(handle), path


def flat(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def words(text):
    return "".join(ch for ch in str(text) if ch.isalnum())


def cast_of(d):
    """-> ({id: label}, {ids of the protagonist}, [notes]). A label is the name before any bracket; one longer than
    intake reads becomes its first NAME_MAX characters, and is listed to settle."""
    labels, pov, notes = {}, set(), []
    for ch in (d.get("bible") or {}).get("characters", []):
        cid, name = ch.get("id", ""), flat(ch.get("name", ""))
        if cid == POV_ID or POV.search(name) or POV.search(flat(ch.get("role", ""))):
            pov.add(cid)
            labels[cid] = "主人公"
            continue
        label = re.split(r"[（(【\[]", name)[0].strip() or cid
        if len(label) > NAME_MAX:
            notes.append("speaker %s 「%s」 is shortened to 「%s」 for intake; settle who says each of its lines"
                         % (cid, name, label[:NAME_MAX]))
            label = label[:NAME_MAX]
        labels[cid] = label
    if not pov:                     # no 我 anywhere: this series is first person, so the one lead is me
        leads = [ch for ch in (d.get("bible") or {}).get("characters", []) if LEAD_ROLE.search(flat(ch.get("role", "")))]
        if len(leads) == 1:
            cid = leads[0].get("id", "")
            notes.append("「%s」 (role 「%s」) is the story's one lead, so this first-person series makes them 主人公; "
                         "give intake --camera third to film them from outside"
                         % (labels.get(cid, cid), flat(leads[0].get("role", ""))[:30]))
            pov.add(cid)
            labels[cid] = "主人公"
    return labels, pov, notes


def label_for(speaker, labels, notes):
    if speaker in labels:
        return labels[speaker]
    label = re.sub(r"^char_", "", speaker)[:NAME_MAX] or "旁白"
    note = "speaker %r is not in bible.characters; written as 「%s」" % (speaker, label)
    if note not in notes:
        notes.append(note)
    return label


def convert(d):
    """-> (the script in the series' format, [report lines], [(speaker label, words)] in order)."""
    meta, bible = d.get("meta") or {}, d.get("bible") or {}
    labels, pov, notes = cast_of(d)
    places = {s.get("id"): s for s in bible.get("scenes", [])}
    out, report, expected = [], [], []
    title = re.sub(r"[《》]", "", flat(meta.get("title")))
    parts = [p for p in re.split(r"[，,：:、；;！!？?。 ·]+", title) if p]
    if title and 1 <= len(parts) <= 2 and all(len(p) <= 9 for p in parts):
        out.append("片头：" + " / ".join(parts))
    else:
        report.append("片头: the title 「%s」 does not split into one or two lines of 9 characters or fewer; write the "
                      "premise in film.json" % title)
    out += ["集：E01", ""]
    scenes, current = [], None
    for sh in d.get("shots", []):
        caption = flat(sh.get("overlay_caption"))
        when = TIME.search(caption) if caption and not caption.startswith("*") else None
        dated = bool(when)
        if current is None or sh.get("scene_id") != current["scene"] or (when and when.group(0) != current["when"]):
            current = {"scene": sh.get("scene_id"), "date": caption if dated else "", "when": when.group(0) if when else "",
                       "shots": []}
            scenes.append(current)
        elif when and caption != current["date"]:
            report.append("shot %s: caption 「%s」 names the same time as its scene's 「%s」; the scene keeps one date"
                          % (sh.get("shot_id"), caption, current["date"]))
        current["shots"].append(sh)
        if caption and not dated:
            report.append("shot %s: caption 「%s」 is not a time; not carried (16:9 shows no flower text)" % (sh.get("shot_id"), caption))
    for n, sc in enumerate(scenes, 1):
        place = places.get(sc["scene"]) or {}
        where = "，".join(x for x in (flat(place.get("name")) or sc["scene"] or "", flat(place.get("ambience"))) if x)
        seen = []
        for sh in sc["shots"]:
            for cid in list(sh.get("characters") or []) + [sh.get("speaker")]:
                if cid and cid not in pov:
                    label = label_for(cid, labels, notes)
                    if label not in seen:
                        seen.append(label)
        out.append("画面%s：%s" % (cn(n), "（%s）" % sc["date"] if sc["date"] else ""))
        out.append("地点：" + where)
        out.append("出场：" + ("、".join(seen) or "无"))
        for sh in sc["shots"]:
            action = flat(sh.get("visual_action"))
            if action:
                out.append("△ " + action)
            said = flat(sh.get("dialogue"))
            if said:
                who = label_for(sh.get("speaker") or "", labels, notes) if sh.get("speaker") else "旁白"
                if not sh.get("speaker"):
                    report.append("shot %s: a line with no speaker is written as 旁白 (text only in this series)" % sh.get("shot_id"))
                tone = re.sub(r"[（）()：:]", "", flat(sh.get("dialogue_tone")))
                if re.search(r"[：:]", said):          # intake starts a new line at every colon
                    said = re.sub(r"[：:]", "，", said)
                    report.append("shot %s: the colon inside the line is written as 「，」 so it reads as one line "
                                  "(its words are unchanged)" % sh.get("shot_id"))
                out.append("%s%s：%s" % (who, "（%s）" % tone if tone else "", said))
                expected.append((who, said))
        out.append("")
    skipped = [k for k in ("sfx", "bgm_cue") if any(sh.get(k) for sh in d.get("shots", []))]
    if skipped:
        report.append("not carried: %s (this series lays its own sound in the shots and its bed in the edit)" % ", ".join(skipped))
    report.append("the story agent planned %s at %s s, mode %s, form %s; this series makes 16:9, 60 to 110 s"
                  % (meta.get("aspect_ratio", "?"), meta.get("target_duration_sec", "?"), meta.get("mode", "?"), meta.get("form", "?")))
    spoken = sum(len(words(said)) for _, said in expected)
    if spoken * 60.0 / MIN_CHARS_PER_MIN < SERIES_MIN:      # judged by this series' pace, not the story agent's seconds
        report.append("SHORT: the lines hold %d spoken characters, under %d s even at this series' slowest pace (%d a "
                      "minute), and lines may not be padded. Ask the story agent again in this series' shape (/drama "
                      "<topic> 16:9，%d 秒左右，剧情 — it reads a length and aspect from the request) before planning shots"
                      % (spoken, SERIES_MIN, MIN_CHARS_PER_MIN, SERIES_ASK))
    if not pov:
        report.append("no first-person character in bible.characters: the script is written third person")
    else:                           # the story agent stages its lead from outside; this series sees through their eyes
        names = [n for n in (re.split(r"[（(【\[]", flat(ch.get("name", "")))[0].strip()
                             for ch in bible.get("characters", []) if ch.get("id") in pov) if n and n != "我"]
        outside = [flat(sh.get("visual_action")) for sh in d.get("shots", []) if any(
            n in flat(sh.get("visual_action")) for n in names) and OUTSIDE.search(flat(sh.get("visual_action")))]
        if outside:
            report.append("THIRD PERSON: %d of %d action lines film %s from outside (e.g. 「%s」); this series sees through "
                          "their eyes, so restage each as what 主人公 sees and does (the lines stay as written), or give "
                          "intake --camera third" % (len(outside), sum(1 for sh in d.get("shots", []) if flat(sh.get("visual_action"))),
                                                     "、".join(names), outside[0][:40]))
    return "\n".join(out).rstrip("\n") + "\n", notes + report, expected


def verify(text, expected):
    """Read the text back as intake will, and compare every line with the story agent's, word for word, speaker by
    speaker. -> [fault]; empty when every line came through."""
    _, scenes = intake.parse(text)
    got = [(who.rstrip("?"), said) for sc in scenes for who, said in sc["lines"]]
    want = [(intake.LEAD if who == "主人公" else who, said) for who, said in expected]
    faults = []
    if len(got) != len(want):
        faults.append("%d lines read back, %d in the script" % (len(got), len(want)))
    for k, ((gw, gs), (ww, ws)) in enumerate(zip(got, want), 1):
        if words(gs) != words(ws):
            faults.append("line %d: 「%s」 read back as 「%s」" % (k, ws, gs))
        elif gw != ww:
            faults.append("line %d 「%s」: speaker %s read back as %s" % (k, ws, ww, gw))
    return faults


def to_script(path):
    """-> (text, report, source path). Stops when a line would not come through word for word."""
    d, source = load(path)
    text, report, expected = convert(d)
    faults = verify(text, expected)
    if faults:
        sys.exit("forge_intake: the converted script does not carry every line word for word:\n  " + "\n  ".join(faults[:10]))
    return text, report, source


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) < 1:
        sys.exit(__doc__)
    text, report, source = to_script(args[0])
    if "--out" in argv:
        target = argv[argv.index("--out") + 1]
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(text)
        print("wrote %s from %s" % (target, source))
    else:
        sys.stdout.write(text)
    for line in report:
        print("note: " + line, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
