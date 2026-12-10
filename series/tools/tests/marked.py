"""Stamp Jimeng's free-tier watermark (the masks in ../watermark.jimeng.json, white at 70%) onto a clip, for the tests."""
import json
import os
import subprocess

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def stamp(ffmpeg, src, dst):
    m = json.load(open(os.path.join(TOOLS, "watermark.jimeng.json"), encoding="utf-8"))
    w, h = m["grid"]
    alpha = bytearray(w * h)
    for k, (x0, y0, x1, y1) in m["boxes"].items():
        for yy, row in enumerate(m["masks"][k]):
            for xx, c in enumerate(row):
                if c == "1":
                    alpha[(y0 + yy) * w + x0 + xx] = 178
    pgm = dst + ".mask.pgm"
    with open(pgm, "wb") as handle:
        handle.write(b"P5\n%d %d\n255\n" % (w, h) + bytes(alpha))
    subprocess.run([ffmpeg, "-v", "error", "-y", "-i", src, "-loop", "1", "-i", pgm, "-filter_complex",
                    "[1][0]scale2ref[m][v];[m]format=gray[a];[v]split[v1][v2];[v2]drawbox=color=white:t=fill[w];"
                    "[w][a]alphamerge[logo];[v1][logo]overlay=shortest=1,format=yuv420p", "-map", "0:a?", "-c:a", "copy",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", dst], check=True)
    os.remove(pgm)
    return dst
