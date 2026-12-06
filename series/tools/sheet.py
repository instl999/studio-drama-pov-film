#!/usr/bin/env python3
"""sheet.py: a shot sheet and transcript of a finished cut, for a blind review against a reference short.

    python3 film.py sheet PROJECT [--cut out/E01.mp4] [--out DIR]

Writes, by default into PROJECT/review/<cut name>/:
    shots-1.jpg ...   every shot of the cut as a cell of three frames (start, middle, end), labelled
                      "#n start len", three cells a row for a landscape cut, five for a vertical one
    pack.md           size and length, the measured shots (start, length), what is said (start-end text),
                      and the text on screen (first second, height from the top 0..1, text)

The shots are found in the picture, the way the reference study found them (series/REFS.md): ffmpeg's
per-frame scene score, a cut where the score is 0.32 or more, or 0.18 or more and four times its
neighbours. What is said and what is on screen come from the cut's own cue file (post/<episode>.cues.json),
read on the timeline the composer drew it on. Nothing in the pack names the film, the project or the
pipeline, so it can be labelled X or Y and handed to a reviewer who does not know which is which.

Standard library and ffmpeg only. One ffmpeg at a time.
"""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import env  # noqa: E402

LABEL_FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
PER_PAGE = 45


def scores_and_frames(cut, work):
    """One decode: per-frame scene scores (on a 256 px copy) and frames at 2 fps, 640 px wide."""
    os.makedirs(os.path.join(work, "f"), exist_ok=True)
    scores = os.path.join(work, "scores.txt")
    subprocess.run([env.ffmpeg(), "-nostdin", "-v", "error", "-y", "-i", cut, "-filter_complex",
                    "[0:v]split=2[a][b];[a]scale=256:-2,select='gte(scene,0)',metadata=print:key=lavfi.scene_score:file=%s[s];"
                    "[b]fps=2,scale=640:-2[f]" % scores.replace(":", "\\:"),
                    "-map", "[s]", "-f", "null", "-", "-map", "[f]", "-q:v", "4", os.path.join(work, "f", "%05d.jpg")], check=True)
    out, t = [], None
    for line in open(scores, encoding="utf-8"):
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"scene_score=([\d.]+)", line)
        if m and t is not None:
            out.append((t, float(m.group(1))))
    return out


def cuts(scores, hi=0.32, lo=0.18, ratio=4.0, gap=0.35):
    """The reference study's detector: high on its own, or standing out from its neighbours."""
    found = []
    for i, (t, s) in enumerate(scores):
        if s < lo:
            continue
        win = [x for _, x in scores[max(0, i - 8):i] + scores[i + 1:i + 9]]
        med = statistics.median(win) if win else 0
        if s >= hi or s > ratio * max(med, 0.01):
            if s < ratio * max(med, 0.01) and s < 0.5:
                continue                                # sustained motion, not a cut
            if found and t - found[-1][0] < gap:
                if s > found[-1][1]:
                    found[-1] = (t, s)
                continue
            found.append((t, s))
    return [t for t, _ in found]


def probe(cut):
    out = subprocess.run([env.ffprobe(), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                          "-of", "json", cut], capture_output=True, text=True).stdout
    d = json.loads(out)
    return d["streams"][0]["width"], d["streams"][0]["height"], float(d["format"]["duration"])


def sheets(work, shots, wide, out_dir):
    frames = sorted(os.listdir(os.path.join(work, "f")))
    n = len(frames)
    w, h = (200, 112) if wide else (110, 196)
    cols = 3 if wide else 5
    label = os.path.isfile(LABEL_FONT)
    made = []
    for page in range(0, len(shots), PER_PAGE):
        part = shots[page:page + PER_PAGE]
        cells = os.path.join(work, "cells%d" % page)
        os.makedirs(cells)
        for k, (a, b) in enumerate(part):
            ts = [a + 0.3, (a + b) / 2, b - 0.3] if b - a > 1.2 else [(a + b) / 2]
            picks = [os.path.join(work, "f", frames[min(n - 1, max(0, int(round(t * 2 - 0.6))))]) for t in ts]
            args = []
            for p in picks:
                args += ["-i", p]
            chain = "".join("[%d:v]scale=%d:%d[p%d];" % (i, w, h, i) for i in range(len(picks)))
            chain += ("".join("[p%d]" % i for i in range(len(picks))) + "hstack=inputs=%d[row];" % len(picks)) if len(picks) > 1 else "[p0]null[row];"
            chain += "[row]pad=%d:%d:0:20:color=0x141414" % (3 * w + 6, h + 20)
            if label:
                chain += ",drawtext=fontfile='%s':text='#%d  %.1fs  len %.1fs':x=3:y=3:fontsize=15:fontcolor=0xFFDC50" % (
                    LABEL_FONT, page + k + 1, a, b - a)
            subprocess.run([env.ffmpeg(), "-nostdin", "-v", "error", "-y"] + args + ["-filter_complex", chain, "-frames:v", "1",
                                                                                  os.path.join(cells, "%03d.png" % k)], check=True)
        rows = (len(part) + cols - 1) // cols
        out = os.path.join(out_dir, "shots-%d.jpg" % (page // PER_PAGE + 1))
        subprocess.run([env.ffmpeg(), "-nostdin", "-v", "error", "-y", "-framerate", "1", "-i", os.path.join(cells, "%03d.png"),
                        "-vf", "tile=%dx%d:color=0x141414" % (cols, rows), "-frames:v", "1", "-q:v", "3", out], check=True)
        made.append(out)
    return made


def from_cues(cue_path, height):
    """-> (speech [(start, end, text)], screen text [(t, y 0..1, h 0..1, text)]) on the cut's own timeline."""
    import compose_episode as ce
    _, ffprobe = ce.find_ffmpeg(None)
    episode, rep = ce.load_cues(cue_path, ce.Media(ffprobe), None)
    if rep.errors:
        return [], []
    layers = ce.LAYOUTS[episode["layout"]]
    speech, screen = [], []
    for layer, _, line_no, f0, f1, text, y, _ in sorted(ce.collect_events(episode), key=lambda e: e[3]):
        spec = layers[layer]
        size = ce.fitted_size(episode["layout"], spec, text)
        mid = (spec.get("mid") if y is None else y) if "mid" in spec else ((spec["top"] if y is None else y) + line_no * spec.get("pitch", 0) + size / 2.0)
        screen.append((f0 / float(ce.FPS), mid / float(height), size * 1.4 / float(height), text))
        if layer == "bar":
            speech.append((f0 / float(ce.FPS), f1 / float(ce.FPS), text))
    return speech, screen


def main(film, cut=None, out_dir=None):
    cut = os.path.abspath(cut) if cut else film.path("out", film.episode + ".mp4")
    if not os.path.isfile(cut):
        cut = film.path("out", film.episode + ".draft.mp4")
    if not os.path.isfile(cut):
        sys.exit("sheet: no cut to look at (out/%s.mp4); make one with film.py compose, or name it with --cut" % film.episode)
    name = os.path.splitext(os.path.basename(cut))[0]
    out_dir = os.path.abspath(out_dir) if out_dir else film.path("review", name)
    os.makedirs(out_dir, exist_ok=True)
    width, height, duration = probe(cut)
    work = tempfile.mkdtemp(prefix="sheet_")
    try:
        found = cuts(scores_and_frames(cut, work))
        edges = [0.0] + found + [duration]
        shots = [(a, b) for a, b in zip(edges, edges[1:]) if b - a > 0.05]
        pages = sheets(work, shots, width >= height, out_dir)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    lengths = [b - a for a, b in shots]
    early = [b - a for a, b in shots if a < 15]
    speech, screen = from_cues(film.path("post", film.episode + ".cues.json"), height)
    chars = sum(len(re.sub(r"\W", "", t)) for _, _, t in speech)
    lines = ["# cut", "size %dx%d, %.1f s" % (width, height, duration), "", "## measured",
             "shots: %d" % len(shots), "asl: %.2f" % (duration / len(shots)), "median_shot: %.2f" % statistics.median(lengths),
             "longest: %.2f" % max(lengths), "pace_first_15s: %.2f" % (sum(early) / len(early) if early else 0),
             "speech_lines: %d" % len(speech), "chars_per_min: %d" % round(chars * 60.0 / duration), "",
             "## shots (start, length)"]
    lines += ["#%d %.1fs len %.1f" % (i + 1, a, b - a) for i, (a, b) in enumerate(shots)]
    lines += ["", "## speech (start-end text)"] + ["[%.1f-%.1f] %s" % s for s in speech]
    lines += ["", "## on-screen text, first second each string appears (t, y-from-top 0..1, height, text)"]
    seen = set()
    for t, y, h, text in screen:
        if text not in seen:
            seen.add(text)
            lines.append("%.0f  y%.2f h%.3f  %s" % (t, y, h, text))
    with open(os.path.join(out_dir, "pack.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("wrote %s and %d sheet page(s) in %s: %d shots, %.1f s average" % ("pack.md", len(pages), out_dir, len(shots), duration / len(shots)))
    return 0
