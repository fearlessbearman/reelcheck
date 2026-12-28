"""Draws the two clips used in the README: the same little story told stiffly, then told well.

  python examples/make_demo.py OUTPUT_FOLDER
"""
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

W, H, FPS = 540, 960, 24
AA, BITS = cv2.LINE_AA, 4


def pt(x, y):
    return int(round(x * (1 << BITS))), int(round(y * (1 << BITS)))


def poly(img, points, colour):
    cv2.fillPoly(img, [np.int32([pt(*p) for p in points])], colour, AA, BITS)


def sky(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    return np.repeat((np.float32(top) * (1 - t) + np.float32(bottom) * t), W, 1).astype(np.uint8)


def boat(img, x, y, angle, scale, scared):
    c, s = math.cos(angle) * scale, math.sin(angle) * scale
    at = lambda px, py: (x + px * c - py * s, y + px * s + py * c)
    poly(img, [at(-95, 0), at(95, 0), at(62, 48), at(-62, 48)], (52, 74, 178))
    poly(img, [at(-3, 0), at(3, 0), at(3, -150), at(-3, -150)], (60, 80, 110))
    poly(img, [at(8, -145), at(82, -28), at(8, -28)], (235, 240, 245))
    head = at(-38, -26)
    cv2.circle(img, pt(*head), int(27 * scale) << BITS, (150, 205, 250), -1, AA, BITS)
    for dx in (-9, 9):
        cv2.circle(img, pt(*at(-38 + dx, -30)), int((7 if scared else 3.4) * scale * (1 << BITS)), (40, 30, 30), -1, AA, BITS)
    mouth = at(-38, -14)
    cv2.circle(img, pt(*mouth), int((7 if scared else 2.5) * scale * (1 << BITS)), (50, 40, 120), -1, AA, BITS)


def sea(img, t, level, height, colour, speed):
    xs = np.arange(0, W + 12, 12)
    ys = level + height * np.sin(xs / 74 + t * speed) + height * .4 * np.sin(xs / 31 - t * speed * 1.4)
    poly(img, [(0, H)] + list(zip(xs, ys)) + [(W, H)], colour)
    return lambda x: float(np.interp(x, xs, ys)), lambda x: float(np.interp(x + 20, xs, ys) - np.interp(x - 20, xs, ys)) / 40


CALM, STORM, DAWN = sky((190, 130, 60), (235, 205, 160)), sky((46, 26, 20), (92, 62, 48)), sky((120, 120, 235), (170, 215, 255))


def stiff(t):
    img = CALM.copy()
    level, _ = sea(img, 0, 620, 10, (150, 96, 40), 0)
    x = 270 if t < 5 else 270 + (t - 5) * 14
    boat(img, x, 588, 0, 1, False)
    return img


def lively(t):
    mix = min(max((t - .3) / .9, 0), 1) - min(max((t - 7.4) / .8, 0), 1)
    base = CALM if t < 6 else DAWN
    img = cv2.addWeighted(STORM, mix, base, 1 - mix, 0)
    size = 48 + 58 * mix
    sea(img, t, 560, size * .7, tuple(int(a + (b - a) * mix) for a, b in zip((190, 140, 80), (78, 52, 36))), 2.2)
    x = 180 + 180 * (t / 10) + 30 * math.sin(t * 2)
    probe = np.zeros((H, W, 3), np.uint8)
    y, tilt = sea(probe, t, 650, size, (0, 0, 0), 3.1)
    zoom = 1 + .55 * math.exp(-((t - 5.6) / .8) ** 2)
    boat(img, x, y(x) - 30, math.atan(tilt(x)) * .9, 1.05 * zoom, mix > .3)
    sea(img, t, 650, size, tuple(int(a + (b - a) * mix) for a, b in zip((150, 96, 40), (58, 36, 26))), 3.1)
    if mix > .3:
        rng = np.random.default_rng(3)
        for rx, ry, v in rng.random((90, 3)):
            yy = (ry * H + t * (900 + 500 * v)) % H
            xx = (rx * W - t * 160) % W
            cv2.line(img, pt(xx, yy), pt(xx - 6, yy + 34), (170, 150, 140), 1, AA, BITS)
    for flash in (1.4, 3.5, 5.5, 6.6):
        if 0 <= t - flash < .16:
            img = cv2.addWeighted(img, .35, np.full_like(img, 255), .65, 0)
    return img


def write(path, draw, music):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", music, "-t", "10", "-vf", "scale=1080:1920:flags=lanczos", "-af", "loudnorm=I=-14:TP=-1.5",
           "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(10 * FPS):
        p.stdin.write(draw(i / FPS).tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg failed")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    write(out / "stiff.mp4", stiff, "aevalsrc='if(lt(t,1),0,0.2*sin(2*PI*220*t))':d=10")
    write(out / "lively.mp4", lively, "aevalsrc='0.2*sin(2*PI*(196+30*sin(2*PI*0.5*t))*t)+0.05*random(0)':d=10")
