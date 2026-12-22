#!/usr/bin/env python3
"""Entry for make.fun's "The Cat Clearly Did Not Knock Over That Mug".

Writes /output/entry.png (1024x1024): an orange tabby sitting very
calmly beside a tipped-over coffee mug, halo on, whistling, eyes
firmly elsewhere -- while a trail of coffee paw prints leads from the
spill straight back to its paw.

Pure standard library: a small supersampling rasterizer (scanline
polygon/ellipse fills on a 2048x2048 buffer, box-downsampled) plus a
zlib PNG encoder, so it runs in the no-network sandbox as-is.
"""

import math
import os
import struct
import zlib

S = 2            # supersample factor
W = 1024 * S     # internal buffer size
OUT = 1024

buf = bytearray(W * W * 3)


def _span(y, x0, x1, rgb):
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, rgb):
    for y in range(int(y0 * S), int((y1 + 1) * S)):
        _span(y, int(x0 * S), int((x1 + 1) * S) - 1, rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            dy = (yy / S - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            _span(yy, int((cx - dx) * S), int((cx + dx) * S), rgb)
    else:
        pts = []
        for i in range(72):
            a = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                        cy + ex * math.sin(rot) + ey * math.cos(rot)))
        poly(pts, rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def poly(pts, rgb):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i] * S), int(xs[i + 1] * S), rgb)


def line(p0, p1, width, rgb):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    poly([(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny),
          (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)], rgb)
    circle(p0[0], p0[1], width / 2, rgb)
    circle(p1[0], p1[1], width / 2, rgb)


def curve(p0, p1, p2, width, rgb):
    """Quadratic Bezier stroke, stamped with circles."""
    steps = 90
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        circle(x, y, width / 2, rgb)


def arc(cx, cy, rx, ry, a0, a1, width, rgb, rot=0.0):
    steps = 90
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        x = cx + ex * math.cos(rot) - ey * math.sin(rot)
        y = cy + ex * math.sin(rot) + ey * math.cos(rot)
        circle(x, y, width / 2, rgb)


# palette
INK = (74, 44, 32)
WALL_TOP = (250, 231, 199)
WALL_BOT = (243, 205, 156)
TABLE = (176, 118, 72)
TABLE_D = (150, 96, 56)
RUG = (240, 214, 176)
ORANGE = (232, 137, 59)
ORANGE_D = (205, 108, 42)
CREAM = (255, 240, 214)
PINK = (244, 150, 150)
TEAL = (46, 140, 150)
TEAL_D = (34, 110, 120)
COFFEE = (92, 52, 30)
COFFEE_L = (128, 78, 44)
GOLD = (245, 190, 60)
WHITE = (255, 252, 246)


def paw_print(cx, cy, scale, rot, rgb):
    ellipse(cx, cy, 17 * scale, 13 * scale, rgb, rot)
    for dx, dy in ((-20, -13), (-7, -19), (7, -19), (20, -13)):
        x = cx + (dx * math.cos(rot) - dy * math.sin(rot)) * scale
        y = cy + (dx * math.sin(rot) + dy * math.cos(rot)) * scale
        ellipse(x, y, 6.5 * scale, 8 * scale, rgb, rot)


def draw():
    # wall gradient
    for y in range(0, 712):
        t = y / 712
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        rect(0, y, 1024, y, c)
    # table
    rect(0, 712, 1024, 1024, TABLE)
    rect(0, 712, 1024, 726, TABLE_D)
    for y in (800, 888, 968):
        rect(0, y, 1024, y + 5, TABLE_D)
    for x in (150, 470, 790):
        rect(x, 726, x + 5, 800, TABLE_D)
        rect(x + 180, 888, x + 185, 968, TABLE_D)
    # rug
    ellipse(512, 905, 470, 105, RUG)
    ellipse(512, 905, 430, 88, (233, 198, 152))

    # tilted picture frame on the wall (collateral damage)
    poly([(700, 96), (918, 60), (950, 252), (732, 292)], INK)
    poly([(716, 112), (904, 80), (932, 238), (744, 272)], (196, 224, 232))
    circle(872, 128, 26, GOLD)                       # sun
    poly([(744, 272), (812, 176), (868, 232), (902, 196), (932, 238)],
         (120, 172, 120))                            # hills
    # clock, stopped at the moment of the crime
    circle(124, 132, 66, INK)
    circle(124, 132, 56, WHITE)
    line((124, 132), (124, 92), 9, INK)
    line((124, 132), (158, 148), 9, INK)
    circle(124, 132, 8, INK)

    # shadows
    ellipse(368, 928, 240, 42, (196, 158, 112))
    ellipse(770, 905, 210, 36, (196, 158, 112))

    # ---- coffee spill (under mug, over rug) ----
    for cx, cy, rx, ry, rot in ((655, 902, 150, 40, -0.06),
                                (630, 930, 140, 32, 0.04),
                                (745, 868, 80, 24, -0.15)):
        ellipse(cx, cy, rx, ry, COFFEE, rot)
    ellipse(640, 894, 105, 26, COFFEE_L, -0.06)
    ellipse(625, 922, 100, 20, COFFEE_L, 0.04)
    for cx, cy, r in ((812, 928, 9), (852, 884, 6),
                      (700, 962, 8), (782, 952, 6)):
        circle(cx, cy, r, COFFEE)
    # paw-print trail across the rug: spill -> the cat's stained paw
    paw_print(545, 966, 0.95, -1.9, COFFEE)
    paw_print(478, 982, 0.9, -1.6, COFFEE)
    paw_print(424, 958, 0.88, -1.9, COFFEE_L)

    # ---- tipped mug, opening facing the cat ----
    # handle (behind body, sticking up)
    arc(828, 724, 62, 52, -2.6, 0.9, 30, TEAL_D)
    arc(828, 724, 62, 52, -2.6, 0.9, 15, (233, 198, 152))
    # body: a lying cylinder from mouth (left) to base (right)
    poly([(648, 706), (852, 722), (852, 868), (648, 884)], INK)
    poly([(656, 714), (844, 730), (844, 860), (656, 876)], TEAL)
    poly([(656, 714), (844, 730), (844, 776), (656, 762)], (84, 172, 180))
    ellipse(848, 795, 30, 68, TEAL_D)                # base
    ellipse(848, 795, 19, 52, TEAL)
    # mouth rim + coffee still inside
    ellipse(652, 795, 46, 90, INK)
    ellipse(652, 795, 38, 82, WHITE)
    ellipse(650, 795, 30, 72, COFFEE)
    ellipse(644, 762, 15, 34, COFFEE_L)
    # a drip escaping the rim
    curve((640, 868), (632, 896), (646, 918), 13, COFFEE)
    # heart decal, now sideways
    circle(742, 772, 21, (240, 110, 110))
    circle(778, 772, 21, (240, 110, 110))
    poly([(724, 784), (796, 784), (760, 838)], (240, 110, 110))
    # steam curls off the spill
    for x, y in ((620, 820), (700, 806)):
        curve((x, y), (x - 26, y - 44), (x + 4, y - 84), 9, (176, 190, 196))
        curve((x + 4, y - 84), (x + 30, y - 118), (x + 6, y - 150),
              9, (176, 190, 196))

    # ---- the cat ----
    # tail curling around the left side, tip up and twitching
    curve((215, 800), (78, 872), (128, 968), 58, INK)
    curve((215, 800), (78, 872), (128, 968), 44, ORANGE)
    for p0, p1 in (((112, 876), (150, 900)), ((112, 918), (152, 936))):
        line(p0, p1, 13, ORANGE_D)
    # haunches + body
    ellipse(205, 828, 92, 118, INK)
    ellipse(205, 828, 82, 108, ORANGE)
    ellipse(532, 828, 92, 118, INK)
    ellipse(532, 828, 82, 108, ORANGE)
    ellipse(368, 706, 216, 248, INK)
    ellipse(368, 706, 205, 237, ORANGE)
    ellipse(368, 772, 128, 168, CREAM)              # belly
    for i, y in enumerate((560, 612, 664)):          # flank stripes
        line((196, y), (252, y + 18), 15, ORANGE_D)
        line((540, y), (484, y + 18), 15, ORANGE_D)
    # front legs, paws neatly together (one is coffee-stained)
    for x in (306, 392):
        rect(x - 6, 742, x + 52, 922, INK)
        rect(x, 742, x + 46, 916, ORANGE)
        ellipse(x + 23, 922, 40, 26, INK)
        ellipse(x + 23, 920, 34, 21, CREAM)
        line((x + 12, 906), (x + 12, 928), 5, INK)
        line((x + 34, 906), (x + 34, 928), 5, INK)
    paw_print(415, 918, 0.62, 0.15, COFFEE)          # the smoking paw

    # ears
    poly([(222, 300), (196, 128), (348, 206)], INK)
    poly([(514, 300), (540, 128), (388, 206)], INK)
    poly([(232, 282), (214, 158), (332, 214)], ORANGE)
    poly([(504, 282), (522, 158), (404, 214)], ORANGE)
    poly([(240, 262), (230, 186), (308, 220)], PINK)
    poly([(496, 262), (506, 186), (428, 220)], PINK)
    # head
    circle(368, 392, 196, INK)
    circle(368, 392, 186, ORANGE)
    for dx in (-64, 0, 64):                          # forehead stripes
        line((368 + dx, 222), (368 + dx, 272), 16, ORANGE_D)
    line((206, 372), (262, 384), 14, ORANGE_D)       # cheek stripes
    line((530, 372), (474, 384), 14, ORANGE_D)
    # muzzle
    ellipse(318, 482, 74, 54, CREAM)
    ellipse(418, 482, 74, 54, CREAM)
    # huge innocent eyes, looking up and away from the mug
    for cx in (292, 444):
        ellipse(cx, 392, 56, 66, INK)
        ellipse(cx, 392, 49, 59, WHITE)
        circle(cx + 22, 364, 27, (40, 30, 28))       # pupil, far corner
        circle(cx + 31, 354, 9, WHITE)
        arc(cx, 330, 52, 30, 3.5, 5.9, 10, INK)      # raised brow
    # nose + whistling mouth
    poly([(348, 452), (388, 452), (368, 476)], (226, 110, 120))
    circle(368, 498, 15, INK)
    circle(368, 498, 9, (140, 70, 70))
    # blush
    ellipse(232, 472, 34, 18, (246, 170, 140), 0.2)
    ellipse(504, 472, 34, 18, (246, 170, 140), -0.2)
    # whiskers
    for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
        line((268, 466 + dy), (140, 466 + dy + tilt), 6, (150, 110, 88))
        line((468, 466 + dy), (596, 466 + dy + tilt), 6, (150, 110, 88))
    # halo, slightly crooked
    arc(368, 140, 104, 30, 0, 2 * math.pi, 17, GOLD, rot=-0.07)
    # whistled notes drifting away
    for x, y, s in ((612, 300, 1.0), (668, 238, 0.8)):
        ellipse(x, y, 17 * s, 13 * s, INK, -0.35)
        rect(x + 13 * s, y - 58 * s, x + 19 * s, y, INK)
        poly([(x + 13 * s, y - 58 * s), (x + 44 * s, y - 44 * s),
              (x + 44 * s, y - 22 * s), (x + 19 * s, y - 38 * s)], INK)


def encode_png():
    raw = bytearray()
    for y in range(OUT):
        raw.append(0)
        for x in range(OUT):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            raw += bytes((acc[0] // 4, acc[1] // 4, acc[2] // 4))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png()
    assert len(png) <= 1024 * 1024, "entry.png over the 1 MiB gate"
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    main()
