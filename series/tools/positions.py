"""Where the people are in a take, measured (the owner, 2026-12-11: a clean script can still come back with someone moved across
a cut, or drifting inside a take). The writing is held by the scene's "blocking" and each shot's "state_after" (FILM.md); this
holds the takes. Every 0.25 s of a take, macOS Vision's body-pose detector (positions.swift, built once into ~/.cache/first-pov)
finds the bodies; the shot's named people are the bodies with a head that stand nearest (widest shoulders), as many as it names,
read left to right. Four findings, each with its time:

    (a) "side"   at the head, someone is not on their blocking side (左/中/右, read while the shot faces the scene's view)
    (b) "cut"    against the tail of the chained shot before, someone's place or nearness jumps, or the gap between two opens
                 or closes, with no move recorded ("state_after" of the shot before, or the first stage moving them)
    (c) "drift"  inside the take the gap between two people changes, or one person moves on a still camera, with no stage
                 that moves them (the gap, not x: my own head turn moves everyone alike)
    (d) "gone"   a person goes missing for GONE_S or more on a still camera with no stage taking them out

Values are medians of neighbouring samples, so a figure passing for a frame does not fire. Without macOS Vision (not macOS,
no swiftc) nothing is measured and `qc` says so.
"""
import hashlib
import itertools
import os
import re
import shutil
import statistics
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
SWIFT = os.path.join(TOOLS, "positions.swift")
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "first-pov")

STEP = 0.25              # seconds between samples
MIN_JOINTS = 5           # a body needs this many joints Vision is sure of ...
MIN_HEIGHT = 0.12        # ... this much of the frame's height, and a head joint (else it is my own arm at the bottom edge)
HEAD = (0.25, 1.25)      # where a chained shot is cut in: the bridge from the shot before is trimmed off its head
TAIL_SAMPLES = 3         # the shot before's last 0.75 s
WINDOW = 2               # samples either side in the median of neighbours (1 s across)
# Set on films A-D's 49 takes (2026-12-11, ~/first-pov-study/gate/NOTE.md). Across a chained cut with no move written, a
# person's place moved 0.04 at most on a clean cut and 0.38 on the true jump (film C S03/S04); nearness changed x1.51 at most
# on a clean cut and x1.93, x2.04, x4.8 on the true ones (B S07/S08, C S07/S08, C S03/S04). Inside a take with no move
# written, the gap between two people changed 0.18 at most. No clean take has two people across a chained cut, so GAP_JUMP
# rests on one true case (0.13, caught by JUMP_X anyway) and stays wide.
JUMP_X = 0.20            # (b) a person's place across a cut, in frame widths
JUMP_NEAR = 1.7          # (b) a person's nearness across a cut (face height, else shoulder width), as a ratio
GAP_JUMP = 0.25          # (b) the gap between two people across a cut
GAP_DRIFT = 0.25         # (c) the gap between two people inside a take
X_DRIFT = 0.25           # (c) one person's place inside a take, on a still camera
GONE_S = 1.0             # (d)
SIDE_BANDS = (0.4, 0.6)  # (a) x under the first is 左, over the second 右
FACE_OVER = 0.08         # a face this close in x to a body's centre is that body's face

MOVE = re.compile(r"(?:走|退|挪|移|跑|冲|绕|凑|靠|跨|蹭)(?:到|过|进|出|开|近|向|回|上|下来|了一步|一步|半步)|挤(?:到|过|进|开|向)|上前|让开|离开|站起|坐下|蹲下|跪下|出画|入画|进门|出门")
OUT_IN = re.compile(r"出画|入画|走出|走进|离开|进来|出去|退出|消失|走开")
CAMERA_MOVES = re.compile(r"转|摇|扫|移|跟着|回头|抬头|低头|侧头|偏头|看向|望向|走|站起|蹲|俯|后退|前倾|起身|推|拉")


def helper():
    """The measuring program, built from positions.swift on first use -> its path, or None where it cannot run."""
    if sys.platform != "darwin" or not shutil.which("swiftc") or not os.path.isfile(SWIFT):
        return None
    with open(SWIFT, "rb") as handle:
        sha = hashlib.sha1(handle.read()).hexdigest()[:12]
    exe = os.path.join(CACHE, "positions-" + sha)
    if not os.path.isfile(exe):
        os.makedirs(CACHE, exist_ok=True)
        done = subprocess.run(["swiftc", "-O", SWIFT, "-o", exe + ".tmp"], capture_output=True, text=True)
        if done.returncode or not os.path.isfile(exe + ".tmp"):
            return None
        os.replace(exe + ".tmp", exe)
    return exe


def measure(clip, seconds, tail_only=False):
    """-> the helper's output for the take, a sample every STEP (only its last TAIL_SAMPLES with tail_only); None where Vision
    cannot run."""
    exe = helper()
    if not exe:
        return None
    end = round(max(0.0, seconds - 0.05), 3)
    times = [round(k * STEP, 3) for k in range(int(end / STEP) + 1)] + [end]
    if tail_only:
        times = times[-TAIL_SAMPLES:]
    return subprocess.run([exe, clip] + ["%.3f" % t for t in times], capture_output=True, text=True, timeout=900).stdout


def parse(text, n):
    """-> [(t, [(x, nearness, face), ...] left to right)]: the n nearest bodies with a head at each sample; face is the height
    of the face over the body (0 when none is seen: a back, a profile)."""
    rows = []
    for line in (text or "").splitlines():
        t, _, rest = line.partition("\t")
        if not t:
            continue
        body_text, _, face_text = rest.partition("\t")
        faces = [tuple(float(x) for x in part.split(",")) for part in face_text.split(";") if part.count(",") == 1]
        bodies = []
        for part in body_text.split(";"):
            v = [float(x) for x in part.split(",")] if part else []
            if len(v) >= 6 and v[3] >= MIN_JOINTS and v[4] >= 1 and v[0] >= MIN_HEIGHT:
                over = [f for f in faces if abs(f[1] - v[1]) < FACE_OVER]
                bodies.append((v[1], v[5] or v[0] / 4.0, max(over, key=lambda f: f[0])[0] if over else 0.0))
        bodies = sorted(bodies, key=lambda b: -max(b[1], b[2]))[:n]
        rows.append((float(t), sorted(bodies)))
    return rows


def _median_at(rows, n):
    ok = [b for _, b in rows if len(b) == n]
    if not ok:
        return None
    return [tuple(statistics.median(b[k][i] for b in ok) for i in range(3)) for k in range(n)]


def _smooth(values):
    return [statistics.median(values[max(0, k - WINDOW):k + WINDOW + 1]) for k in range(len(values))]


def moves_in(texts, names):
    """Whether a sentence of these texts moves one of these people: a move word in the clause that names them or the clauses
    after it, up to one that turns to the camera (镜头……移 is my head, not them), to me (主人公) or to someone else."""
    for text in texts:
        for sentence in re.split(r"[。；]", text):
            clauses = re.split(r"[，：]", sentence)
            for who in names:
                tag = "{{%s}}" % who
                for k, clause in enumerate(clauses):
                    at = clause.find(tag)
                    if at < 0 or "镜头" in clause[:at]:
                        continue
                    run = [clause[at:]]
                    for nxt in clauses[k + 1:]:
                        if re.match(r"(?:镜头|主人公|\{\{)", nxt) and not nxt.startswith(tag):
                            break
                        run.append(nxt)
                    if MOVE.search("，".join(run)):
                        return True
    return False


def camera_still(sh):
    path = sh.get("camera", "") + "".join(x for x in sh.get("setup", []) if x.startswith("镜头路径"))
    return not CAMERA_MOVES.search(path)


def findings(sh, rows, prev=None, prev_rows=None, sides=None, fps=24):
    """-> [(kind, t, frame, what)] for one take. rows: parse()d samples of this take for its named people; prev: the chained shot
    before (a dict) and prev_rows its samples, parsed for the people in both; sides: {person: 左/中/右} at the head, read while
    the shot faces the scene's view (the blocking, or where the shot before's state_after left them)."""
    names = list(sh.get("people", {}))
    n = len(names)
    stages = [st.get("text", "") for st in sh.get("stages", [])]
    out = []
    head = [r for r in rows if HEAD[0] <= r[0] <= HEAD[1]]
    at_head = _median_at(head, n) if n else None
    t_head = head[0][0] if head else HEAD[0]
    # (a) the head against the blocking. The bodies are anonymous, matched to the people by their blocking order, so two who
    # swap sides are not seen here (Vision's feature prints did not tell film C's two apart: 1.10 against 1.16)
    if sides and at_head and len(sides) == n:
        rank = {"左": 0, "中": 1, "右": 2}
        order = sorted(names, key=lambda who: rank.get(sides.get(who), 1))
        for who, (x, _, _) in zip(order, at_head):
            want = sides.get(who)
            got = "左" if x < SIDE_BANDS[0] else "右" if x > SIDE_BANDS[1] else "中"
            if {want, got} == {"左", "右"}:
                out.append(("side", t_head, int(t_head * fps), "{{%s}} opens on the %s (x %.2f); the blocking has them on the %s" % (who, got, x, want)))
    # (b) across the cut from the chained shot before
    if prev is not None and prev_rows:
        common = [who for who in names if who in prev.get("people", {})]
        opening = [x for x in sh.get("setup", []) if x.startswith("人物的起始状态")] or sh.get("setup", [])[:1]
        excused = bool(set(common) & set(prev.get("state_after") or {})) or moves_in(stages[:1] + opening, common)
        m = len(common)
        tail = _median_at(prev_rows[-TAIL_SAMPLES:], m) if m and not excused else None
        if tail:
            now = _median_at(head, n) if n else None
            if now and m < n:                           # who of this shot's people was in the shot before: those who best continue its tail
                now = min((list(c) for c in itertools.combinations(now, m)), key=lambda c: sum(abs(a[0] - b[0]) for a, b in zip(tail, c)))
            if now:
                jump = max(abs(a[0] - b[0]) for a, b in zip(tail, now))
                ratio = lambda p, q: max(p, q) / max(min(p, q), 1e-3)
                near = max(ratio(a[2], b[2]) if a[2] and b[2] else ratio(a[1], b[1]) for a, b in zip(tail, now))
                gap = abs((tail[-1][0] - tail[0][0]) - (now[-1][0] - now[0][0])) if m > 1 else 0.0
                if jump > JUMP_X:
                    out.append(("cut", t_head, int(t_head * fps), "a person's place jumps %.2f of the frame from %s's tail, with no move recorded" % (jump, prev.get("id"))))
                elif near > JUMP_NEAR:
                    out.append(("cut", t_head, int(t_head * fps), "a person comes x%.1f %s than at %s's tail, with no move recorded"
                                % (near, "nearer" if max(now[0][1:]) > max(tail[0][1:]) else "further", prev.get("id"))))
                elif gap > GAP_JUMP:
                    out.append(("cut", t_head, int(t_head * fps), "the gap between two people changes %.2f from %s's tail, with no move recorded" % (gap, prev.get("id"))))
    # (c) drift inside the take, and (d) someone going missing
    moved = moves_in(stages + ([x for x in sh.get("setup", []) if x.startswith("人物的起始状态")] or sh.get("setup", [])[:1]), names)
    still = camera_still(sh)
    body = [(t, b) for t, b in rows if t >= HEAD[0]]
    full = [(t, b) for t, b in body if len(b) == n]
    if n >= 2 and len(full) > 2 * WINDOW and not moved:
        gaps = _smooth([b[-1][0] - b[0][0] for _, b in full])
        k0 = min(range(len(gaps)), key=lambda k: gaps[k])
        k1 = max(range(len(gaps)), key=lambda k: gaps[k])
        if gaps[k1] - gaps[k0] > GAP_DRIFT:
            t = full[max(k0, k1)][0]
            out.append(("drift", t, int(t * fps), "the gap between two people changes %.2f of the frame inside the take, and no stage moves them" % (gaps[k1] - gaps[k0])))
    if n == 1 and still and len(full) > 2 * WINDOW and not moved:
        xs = _smooth([b[0][0] for _, b in full])
        if max(xs) - min(xs) > X_DRIFT:
            t = full[max(range(len(xs)), key=lambda k: abs(xs[k] - xs[0]))][0]
            out.append(("drift", t, int(t * fps), "{{%s}} moves %.2f of the frame on a still camera, and no stage moves them" % (names[0], max(xs) - min(xs))))
    if n and still and not any(OUT_IN.search(x) for x in stages):
        run = start = 0
        seen = False                                    # missing means seen first: a take where nobody is found is not judged
        for t, b in body:
            seen = seen or len(b) == n
            if len(b) < n and seen:
                start = t if not run else start
                run += 1
                if run * STEP >= GONE_S:
                    out.append(("gone", start, int(start * fps), "someone named in the shot is missing from %.2f s on a still camera, and no stage takes them out" % start))
                    break
            else:
                run = 0
    return out
