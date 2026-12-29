#!/usr/bin/env python3
"""Render the Brick wallpapers: stills, 6 s intros and seamless loops. Needs numpy, pillow, ffmpeg."""
import math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent / "backgrounds"
W, H, FPS, INTRO = 128, 72, 24, 6
GLASS = np.array([0xA9, 0xBA, 0x89], float)
GHOST = np.array([0xA2, 0xB3, 0x83], float)
INK = np.array([0x22, 0x2D, 0x18], float)
Y, X = np.mgrid[0:H, 0:W]
rng = np.random.default_rng(3310)

def clamp(v): return max(0.0, min(1.0, v))
def step(p, a, b): return clamp((p - a) / (b - a))

def put(g, x, y, v, w=1, h=1):
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 > x0 and y1 > y0:
        g[y0:y1, x0:x1] = np.maximum(g[y0:y1, x0:x1], v)

def line(g, x0, y0, x1, y1, v):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        put(g, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, v)

def sprite(g, rows, x, y, v, s=1):
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c == "#":
                put(g, x + i * s, y + j * s, v, s, s)

# ---------------- 1. signal ----------------
STARS = [(int(rng.integers(12, 116)), int(rng.integers(5, 30)), rng.random()) for _ in range(26)]

def signal(t, p):
    T, g = 12, np.zeros((H, W))
    for x, y, ph in STARS:
        if step(p, .55, .95) > ph:
            put(g, x, y, .12 + .38 * max(0, math.sin(2 * math.pi * (t / T * 2 + ph))) ** 3)
    back = 63 - 5 * np.exp(-((X - 30) / 22) ** 2) - 3 * np.exp(-((X - 72) / 14) ** 2)
    front = 69 - 4 * np.exp(-((X - 96) / 20) ** 2) - 2 * np.exp(-((X - 8) / 18) ** 2)
    rise = (1 - step(p, .08, .4)) * 16
    g[Y >= back + rise] = .28
    g[Y >= front + rise] = .62
    top, base, cx = 38, 65, 96
    grow = base - (base - top) * step(p, .3, .6)
    m = np.zeros_like(g)
    line(m, cx - 6, base, cx, top, .9); line(m, cx + 6, base, cx, top, .9)
    for k in range(5):
        a, b = base - k * 5, base - (k + 1) * 5
        wa, wb = 6 * (a - top) / (base - top), 6 * (b - top) / (base - top)
        line(m, cx - wa, a, cx + wb, b, .55); line(m, cx + wa, a, cx - wb, b, .55)
    m[Y < grow] = 0
    g = np.maximum(g, m)
    if p > .6:
        put(g, cx - 1, top - 2, .95, 3, 3)
        d = np.hypot(X - cx, Y - (top - 1))
        side = np.abs(Y - (top - 1)) < np.abs(X - cx) * .9
        for k in range(3):
            f = (t / 4 + k / 3) % 1
            r = 5 + f * 17
            g[side & (np.abs(d - r) < .6)] = np.maximum(g[side & (np.abs(d - r) < .6)], .75 * (1 - f) * step(p, .6, .8))
    # vertical signal and battery meters, placed where the 3310 had them
    for k in range(4):
        on = step(p, .62 + k * .07, .66 + k * .07)
        put(g, 3, 55 - k * 6, .8 * on, 2 + k, 4)
        put(g, 121, 55 - k * 6, .8 * on, 4, 4)
    return g

# ---------------- 2. snake ----------------
def build_path():
    pts = [(3, 3), (60, 3), (60, 31), (48, 31), (48, 28), (40, 28), (40, 32), (30, 32), (30, 29), (3, 29), (3, 3)]
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = abs(x1 - x0) + abs(y1 - y0)
        out += [(x0 + (x1 - x0) // n * i, y0 + (y1 - y0) // n * i) for i in range(n)]
    return out
PATH = build_path()           # coordinates in 2x2 blocks
FOOD = [int(len(PATH) * f) for f in (.14, .47, .81)]

def snake(t, p):
    T, g, n = 20, np.zeros((H, W)), len(PATH)
    b = step(p, .08, .45)
    for x in range(2, int(2 + 124 * b)):
        put(g, x, 2, .55); put(g, W - 1 - x, 69, .55)
    for y in range(2, int(2 + 68 * b)):
        put(g, 2, H - 1 - y, .55); put(g, 125, y, .55)
    head = int((t % T) / T * n)
    length = int(34 * step(p, .35, .85))
    for i in range(length):
        x, y = PATH[(head - i) % n]
        v = .9 if i < length - 6 else .9 - (i - length + 7) * .07
        put(g, x * 2, y * 2, v, 2, 2)
    for f in FOOD:
        gone = (head - f) % n          # eaten, then back once the tail has passed
        if gone > 52 and p > .7:
            x, y = PATH[f]
            sprite(g, [".#.", "#.#", ".#."], x * 2 - .5, y * 2 - .5, .85)
    return g

# ---------------- 3. message ----------------
def envelope(g, x, y, w, h, v):
    for a in ((x, y, x + w, y), (x, y + h, x + w, y + h), (x, y, x, y + h), (x + w, y, x + w, y + h),
              (x, y, x + w // 2, y + h // 2), (x + w, y, x + w // 2, y + h // 2),
              (x, y + h, x + w * .34, y + h * .5), (x + w, y + h, x + w * .66, y + h * .5)):
        line(g, *a, v)

def flight(u):
    return (-8 + 100 * u, 66 - 13 * math.sin(u * math.pi * 1.5) ** 2 - 8 * u)

def message(t, p):
    T, g = 12, np.zeros((H, W))
    trail = step(p, .1, .5)
    for i in range(48):
        u = i / 48
        if u < trail:
            x, y = flight(u)
            put(g, x, y, .22 + .4 * max(0, math.cos(2 * math.pi * (u * 4 - t / 3))) ** 6)
    if p < .62:
        u = step(p, .12, .62); u = u * u * (3 - 2 * u)
        x, y = flight(u)
        if u > 0: envelope(g, x - 4, y - 3, 9, 6, .85)
    else:
        for k in range(2):
            u = (t / T + k / 2) % 1
            x, y = flight(u)
            envelope(g, x - 3, y - 2, 7, 5, .75 * min(1, u * 8, (1 - u) * 8) * step(p, .62, .8))
    k = step(p, .58, .82)
    if k > 0:
        bob = round(math.sin(2 * math.pi * t / 6))
        w, h = int(28 * k), int(18 * k)
        envelope(g, 106 - w // 2, 52 - h // 2 + bob, max(w, 2), max(h, 2), .9)
    if p > .85:
        ring = (t % 3) / 3
        for dx, dy in ((-1, -1), (1, -1), (0, -1.4)):
            a, b = 3 + ring * 4, 5 + ring * 4
            line(g, 106 + dx * (15 + a), 43 + dy * a, 106 + dx * (15 + b), 43 + dy * b, .7 * (1 - ring))
    return g

# ---------------- 4. ringtone ----------------
NOTE = ["..#.", "..##", "..#.", "..#.", "###.", "###."]
# (column, staff step) - an original little tune, 128 columns long
TUNE = [(4, 4), (12, 2), (20, 3), (32, 5), (40, 4), (52, 1), (60, 2), (68, 6), (80, 4), (88, 5), (100, 3), (112, 2), (120, 0)]

def ringtone(t, p):
    T, g = 16, np.zeros((H, W))
    for i in range(5):
        put(g, 0, 50 + i * 4, .26, int(W * step(p, .08 + i * .05, .35 + i * .05)), 1)
    shift = (t % T) / T * W
    for k, (col, s) in enumerate(TUNE):
        if step(p, .4, .85) <= k / len(TUNE): continue
        x = (col - shift) % W
        y = 61 - s * 2 - 4
        near = max(0, 1 - abs(x + 1 - 22) / 7)
        for xx in (x, x - W):
            sprite(g, NOTE, xx, y, .55 + .4 * near)
    h = step(p, .5, .75)
    put(g, 22, 45, .5, 1, int(25 * h))
    for i in range(24):                       # level meter along the bottom
        a = 2 * math.pi * (t / T)
        v = .5 + .3 * math.sin(a * 8 + i * .7) + .2 * math.sin(a * 13 - i * 1.9)
        for j in range(int(v * 4 * step(p, .65, .95) + .5)):
            put(g, 40 + i * 2, 70 - j * 2, .3, 1, 1)
    return g

SCENES = [("1-signal", signal, 12), ("2-snake", snake, 20), ("3-message", message, 12), ("4-ringtone", ringtone, 16)]

# ---------------- LCD renderer ----------------
def make_renderer(cell, gap):
    w, h = W * cell, H * cell
    yy, xx = np.mgrid[0:h, 0:w]
    glow = 1.025 - .085 * (((xx / w - .5) ** 2 + (yy / h - .45) ** 2) * 2) 
    gapmask = ((xx % cell) >= cell - gap) | ((yy % cell) >= cell - gap)
    def render(levels, grid=1.0):
        ghost = GLASS + (GHOST - GLASS) * grid
        col = ghost + (INK - ghost) * levels[..., None]
        img = np.repeat(np.repeat(col, cell, 0), cell, 1)
        # the gaps keep a trace of the ink, so solid shapes still read as solid
        under = np.repeat(np.repeat(levels, cell, 0), cell, 1)
        gc = GLASS + (INK - GLASS) * (under[gapmask][:, None] * .55)
        img[gapmask] = gc
        return np.clip(img * glow[..., None] + .5, 0, 255).astype(np.uint8)
    return render

def encode(path, frames):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-tune", "animation",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "-an", str(path)],
        stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close()
    if p.wait(): sys.exit("ffmpeg failed")

def main():
    video, still = make_renderer(15, 1), make_renderer(30, 2)
    k = 1 - math.exp(-1 / (FPS * .09))          # slow liquid-crystal response
    for name, fn, T in SCENES:
        n = T * FPS
        targets = [fn(i / FPS, 1.0) for i in range(n)]
        state = targets[0].copy()
        for tg in targets: state += (tg - state) * k     # warm-up, so the seam is invisible
        loop = []
        for tg in targets:
            state = state + (tg - state) * k
            loop.append(state)
        Image.fromarray(still(loop[0])).save(ROOT / f"{name}.png", optimize=True)
        encode(ROOT / "loops" / f"{name}.mp4", (video(s) for s in loop))

        def intro():
            s = np.zeros((H, W))
            total = INTRO * FPS
            for i in range(total):
                p = i / (total - 1)
                tg = fn((T - INTRO + i / FPS) % T, p)
                sweep = step(p, .03, .34) * 220 - 10        # one soft segment test across the glass
                if p < .36:
                    tg = np.maximum(tg, .3 * np.clip(1 - np.abs(X + Y - sweep) / 7, 0, 1))
                s = s + (tg - s) * k
                b = step(p, .9, 1.0)
                yield video(s * (1 - b) + loop[0] * b, step(p, 0, .12))
        encode(ROOT / "intros" / f"{name}.mp4", intro())
        print(name, flush=True)

if __name__ == "__main__":
    main()
