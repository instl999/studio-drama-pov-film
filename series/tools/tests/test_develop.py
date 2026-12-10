#!/usr/bin/env python3
"""Replay the idea-to-script flow on a copy of examples/bitcoin-2010-develop. Spends nothing.

    python3 series/tools/tests/test_develop.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(TOOLS))
EXAMPLE = os.path.join(REPO, "examples", "bitcoin-2010-develop")
failures = []


def run(*args):
    done = subprocess.run([sys.executable, os.path.join(TOOLS, "film.py")] + list(args), capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def check(what, ok, detail=""):
    print("%-4s %s%s" % ("ok" if ok else "FAIL", what, "" if ok else "  -> " + detail[-300:]))
    if not ok:
        failures.append(what)


work = tempfile.mkdtemp(prefix="develop-test-")
try:
    s = os.path.join(work, "s")
    shutil.copytree(EXAMPLE, s)
    script = os.path.join(s, "story", "E01.txt")
    rc, out = run("script-check", script)
    check("the example script is ready for intake", rc == 0 and "ready for intake" in out, out)
    rc, out = run("intake", script, os.path.join(s, "E01"))
    check("intake refuses a developed script the owner has not approved", rc != 0 and "not approved" in out, out)
    rc, out = run("develop", s, "--approve", "")
    check("an approval needs the owner's words", rc != 0, out)
    rc, out = run("develop", s, "--approve", "可以")
    check("the owner's yes is recorded", rc == 0, out)
    rc, out = run("intake", script, os.path.join(s, "E01"))
    check("intake takes the approved script", rc == 0 and "0 to settle" in out, out)
    film = json.load(open(os.path.join(s, "E01", "film.json"), encoding="utf-8"))
    check("title lines and episode come from the script's header", film["premise"] == ["假如你在2010年", "买了一万块比特币"] and film["episode"] == "E01")
    check("narration lines are proposed, not taken as speech",
          any(sc.get("narration_proposed") for sc in film["scenes"]) and not any(w == "旁白" for sc in film["scenes"] for w, _ in sc["lines"]))
    with open(script, "a", encoding="utf-8") as handle:
        handle.write("△ 一个后加的动作。\n")
    rc, out = run("intake", script, os.path.join(s, "E01b"))
    check("a script changed after the yes is refused", rc != 0 and "changed since" in out, out)
    bad = os.path.join(work, "bad.txt")
    with open(bad, "w", encoding="utf-8") as handle:
        handle.write("画面一：（今天）\n△ 主人公的脸出现在镜子里。\n主人公（os）：我好累。\n小王：你来了\n")
    rc, out = run("script-check", bad)
    check("script-check catches a missing header, place, cast, a seen face, an inner voice and an unlisted speaker",
          rc != 0 and all(k in out for k in ("片头", "集", "地点", "出场", "never seen", "no voiceover", "not on the 出场")), out)
    palm = os.path.join(work, "palm.txt")
    with open(palm, "w", encoding="utf-8") as handle:
        handle.write("片头：假如你 / 回到那天：\n集：E01\n\n画面一：（那天）\n地点：院子，日\n出场：老王\n△ 主人公的手心里托着一块碎玉。\n△ 老王心里一沉。\n老王：你来了。\n")
    rc, out = run("script-check", palm)
    check("a thing held in the palm (手心里) is not taken for a thought; 心里 still is",
          out.count("describes a thought") == 1 and "老王心里一沉" in out, out)
    quiet = os.path.join(work, "quiet.txt")
    with open(quiet, "w", encoding="utf-8") as handle:
        handle.write("片头：假如你 / 回到那天：\n集：E01\n\n画面一：（那天）\n地点：院子，日\n出场：老王\n△ 主人公的手推开院门。\n"
                     "△ 主人公的手拎起水桶。\n△ 主人公的手把水倒进缸里。\n老王：你来了。\n△ 主人公的手接过茶碗。\n△ 主人公的手放下茶碗。\n老王：坐。\n")
    rc, out = run("script-check", quiet)
    check("script-check notes three action lines in a row with nothing said, once, and a script under 132 spoken characters a minute",
          out.count("action lines in a row") == 1 and "spoken characters a minute" in out, out)
    check("script-check notes a first scene that takes more than one action line to its first word (the stakes in 3 s)",
          out.count("before the first word") == 1, out)
    cold = os.path.join(work, "cold.txt")
    with open(cold, "w", encoding="utf-8") as handle:
        handle.write("片头：假如你 / 回到那天：\n集：E01\n\n"
                     "画面一：（2006年）\n地点：工地，日\n出场：陈工\n△ 陈工冲过来。\n陈工：别乱动！\n陈工：那是施工图！\n\n"
                     "画面二：（2006年）\n地点：工地，日\n出场：老王\n△ 主人公的手搬起砖。\n老王：一天四十。\n老王：干不动就滚。\n\n"
                     "画面三：（2006年）\n地点：工地，日\n出场：陈工\n△ 主人公的手拿起图纸。\n陈工：别乱动！\n陈工：那是施工图！\n\n"
                     "画面四：（2026年）\n地点：楼顶，傍晚\n出场：老王\n△ 主人公的手递出安全帽。\n我：一天四十。\n老王：你是那个十六的？\n")
    rc, out = run("script-check", cold)
    check("a cold open that replays later is refused, once; one line echoed later is not",
          rc != 0 and out.count("play the same exchange") == 1 and "画面一 and 画面三" in out and "画面二 and 画面四" not in out, out)
    check("one action line before the first word is not noted", "before the first word" not in out, out)
    t = os.path.join(work, "t")
    rc, out = run("develop", t, "假如你16岁在工地搬砖", "--test", "refs-tighten blind test, film A")
    brief = open(os.path.join(t, "story", "brief.md"), encoding="utf-8").read() if rc == 0 else ""
    check("a test film's brief says its premise is the test plan's, not the owner's",
          "不是片主的原话" in brief and "## 1. 片主的原话" not in brief and "TEST FILM" in brief and "refs-tighten blind test" in brief, out + brief[:400])
    o = os.path.join(work, "o")
    run("develop", o, "假如你回到1998年")
    brief = open(os.path.join(o, "story", "brief.md"), encoding="utf-8").read()
    check("an owner's brief keeps the owner's words under 「片主的原话」", "## 1. 片主的原话\n\n假如你回到1998年" in brief and "TEST FILM" not in brief)
    rc, out = run("develop", o, "x", "--test", " ")
    check("--test needs a reason", rc != 0, out)
    # a test film whose brief still claims the owner's words is refused at the yes
    m = os.path.join(work, "m")
    shutil.copytree(EXAMPLE, m)
    bpath = os.path.join(m, "story", "brief.md")
    with open(bpath, "a", encoding="utf-8") as handle:
        handle.write("\n这是测试片（TEST FILM，不发布）。\n")
    rc, out = run("develop", m, "--approve", "test approved (lead, on the owner's behalf)")
    check("a TEST FILM brief headed 「片主的原话」 is refused at the yes", rc != 0 and "never said" in out, out)
    rc, out = run("develop", m)
    check("status names the same fault", "never said" in out, out)
    text = open(bpath, encoding="utf-8").read().replace("## 1. 片主的原话", "## 1. 题目从哪来（TEST FILM：测试计划的题目，不是片主的原话）")
    with open(bpath, "w", encoding="utf-8") as handle:
        handle.write(text)
    rc, out = run("develop", m, "--approve", "test approved (lead, on the owner's behalf)")
    check("with the heading fixed, the test film's yes is recorded", rc == 0, out)
    # film D's gaps: the test mark, the re-take rate, the brief's length, a command's own help
    check("a test film's brief prices at the re-take rate everything else uses (55%)", "含 55% 重拍" in open(os.path.join(t, "story", "brief.md"), encoding="utf-8").read())
    n = os.path.join(work, "n")
    shutil.copytree(EXAMPLE, n)
    npath = os.path.join(n, "story", "brief.md")
    text = open(npath, encoding="utf-8").read().replace(
        "## 1. 片主的原话", "## 1. 题目从哪来（TEST FILM：测试计划的题目，不是片主的原话）\n\n> 测试：film D's gap 8。下面这句题目是开发这一步按测试计划自己定的，片主没有说过。")
    with open(npath, "w", encoding="utf-8") as handle:
        handle.write(text)
    run("develop", n, "--approve", "test approved")
    rc, out = run("intake", os.path.join(n, "story", "E01.txt"), os.path.join(n, "E01"))
    marked = json.load(open(os.path.join(n, "E01", "film.json"), encoding="utf-8")).get("test") if rc == 0 else None
    check("intake carries a TEST FILM brief's mark into film.json (\"test\")", marked == "film D's gap 8", out + str(marked))
    with open(npath, "w", encoding="utf-8") as handle:     # an estimate of 110 s against a brief of 75-100 s
        handle.write(text.replace("单集时长：90-120 秒", "单集时长：75-100 秒"))
    rc, out = run("script-check", os.path.join(n, "story", "E01.txt"))
    check("script-check notes a script longer than the brief asks, even by 10%", "the brief asks for 75-100 s" in out, out)
    rc, out = run("intake", "--help")
    check("a command's --help prints its own usage, not the whole help", "film.py intake" in out and "film.py compose" not in out, out[:300])
finally:
    shutil.rmtree(work, ignore_errors=True)
print("all steps hold" if not failures else "%d failed" % len(failures))
sys.exit(1 if failures else 0)
