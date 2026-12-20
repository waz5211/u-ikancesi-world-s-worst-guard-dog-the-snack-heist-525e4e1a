#!/usr/bin/env python3
"""The World's Worst Guard Dog: a wordless comedy scene.

Pure standard library. Draws on an RGB buffer at 2x supersampling,
downscales for anti-aliasing, and encodes a 1024x1024 PNG by hand.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024 * S
buf = bytearray(W * H * 3)


def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# palette
INK    = C('#3a2418')
CREAM  = C('#fff3d6')
PAPER  = C('#ffe9bd')
PEACH  = C('#f6c177')
WOOD   = C('#a9713f')
WOOD_D = C('#7d4f27')
TEAL   = C('#2e7d74')
TEAL_D = C('#1f5a54')
TEAL_L = C('#57a89b')
NAVY   = C('#27436e')
GOLD   = C('#f2b53a')
GOLD_L = C('#ffd66e')
RED    = C('#d9534a')
PINK   = C('#f49ac1')
PINK_L = C('#ffc2d4')
DOG    = C('#e8a558')
DOG_D  = C('#b96f2e')
DOG_L  = C('#f7cf96')
BROWN  = C('#8a5527')
GRAY   = C('#9aa3ad')
GRAY_D = C('#565e68')
GRAY_L = C('#d7dde3')
WHITE  = C('#ffffff')
COOKIE = C('#d99a4e')
COOKIE_D = C('#a96a2c')
CHOC   = C('#5b3517')
GLASS  = C('#bfe6ea')
GLASS_D = C('#7fc3cc')
NIGHT  = C('#22355e')
MOON   = C('#ffe9a3')


def _row(y, x0, x1, col):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0); x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    x0, y0 = int(x * S), int(y * S)
    x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
    for yy in range(max(0, y0), min(H, y1 + 1)):
        _row(yy, x0, x1, col)


def ellipse(cx, cy, rx, ry, col, outline=None, ow=5):
    if outline is not None:
        ellipse(cx, cy, rx + ow, ry + ow, outline)
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _row(yy, int(cx - dx), int(cx + dx), col)


def circle(cx, cy, r, col, outline=None, ow=5):
    ellipse(cx, cy, r, r, col, outline, ow)


def rellipse(cx, cy, rx, ry, deg, col, outline=None, ow=5):
    """Rotated ellipse (per-pixel, used for ears / limbs / jar parts)."""
    if outline is not None:
        rellipse(cx, cy, rx + ow, ry + ow, deg, outline)
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.hypot(rx, ry)
    x0, x1 = int((cx - ext) * S), int((cx + ext) * S)
    y0, y1 = int((cy - ext) * S), int((cy + ext) * S)
    for yy in range(max(0, y0), min(H, y1 + 1)):
        py = yy / S - cy
        base = yy * W * 3
        for xx in range(max(0, x0), min(W, x1 + 1)):
            px = xx / S - cx
            u = (px * ca + py * sa) / rx
            v = (-px * sa + py * ca) / ry
            if u * u + v * v <= 1.0:
                i = base + xx * 3
                buf[i:i + 3] = bytes(col)


def poly(pts, col, outline=None, ow=5):
    if outline is not None:
        for i in range(len(pts)):
            line(pts[i], pts[(i + 1) % len(pts)], ow * 2, outline)
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _row(yy, int(xs[i] * S), int(xs[i + 1] * S), col)


def line(p, q, w, col):
    dist = math.hypot(q[0] - p[0], q[1] - p[1])
    steps = max(2, int(dist / 3))
    for i in range(steps + 1):
        t = i / steps
        circle(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, w / 2, col)


def polyline(pts, w, col):
    for i in range(len(pts) - 1):
        line(pts[i], pts[i + 1], w, col)


def arc(cx, cy, r, a0, a1, w, col, ry=None):
    ry = r if ry is None else ry
    steps = max(8, int(abs(a1 - a0) * r / 3))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev, p, w, col)
        prev = p


def rrect(x, y, w, h, r, col, outline=None, ow=5):
    if outline is not None:
        rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def star(cx, cy, r, col, outline=None, ow=4, rot=-90):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = math.radians(rot + i * 36)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, col, outline, ow)


def heart(cx, cy, s, col):
    pts = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    poly(pts, col, INK, 3)


def sparkle(cx, cy, r, col=GOLD_L):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], col, INK, 3)


def cookie(cx, cy, r, chips=((-.4, -.2), (.3, -.45), (.45, .25), (-.15, .4), (.05, .02))):
    circle(cx, cy, r, COOKIE, COOKIE_D, 4)
    for dx, dy in chips:
        circle(cx + dx * r, cy + dy * r, max(3, r * 0.14), CHOC)


def background():
    # warm wall, gentle vertical gradient
    top, bot = C('#f9dcab'), C('#f0b47e')
    for y in range(0, 700):
        t = y / 700
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        rect(0, y, 1024, 1, col)
    # subtle wall dots
    for gy in range(40, 680, 92):
        for gx in range(46 + (gy // 92 % 2) * 46, 1024, 92):
            circle(gx, gy, 5, C('#eec28c'))
    # checkered floor
    for row in range(5):
        y = 700 + row * 66
        for col_i in range(9):
            x = col_i * 128 - row * 14
            rect(x, y, 128, 66, C('#c96f4a') if (row + col_i) % 2 else C('#e8a06c'))
    rect(0, 692, 1024, 12, WOOD_D)
    # rug under the dog
    ellipse(330, 942, 300, 62, RED, INK, 5)
    ellipse(330, 942, 238, 44, C('#e8836b'))
    ellipse(330, 942, 168, 30, C('#f2b183'))

    # window, top-left: night outside, moon and stars
    rrect(66, 58, 300, 330, 26, NIGHT, WOOD_D, 9)
    circle(292, 138, 42, MOON, INK, 4)
    circle(276, 126, 38, NIGHT)          # crescent bite
    for sx, sy, sr in ((120, 110, 7), (190, 86, 5), (150, 190, 6),
                       (250, 225, 5), (105, 285, 6), (320, 300, 5)):
        sparkle(sx, sy, sr, MOON)
    rect(206, 58, 14, 330, WOOD_D)       # mullions
    rect(66, 212, 300, 14, WOOD_D)
    # curtains
    poly([(66, 58), (150, 58), (128, 250), (96, 388), (66, 388)], RED, INK, 4)
    poly([(366, 58), (292, 58), (312, 250), (342, 388), (366, 388)], RED, INK, 4)
    for cx in (92, 116, 318, 342):
        line((cx, 80), (cx - 6, 360), 6, C('#b03a34'))
    rrect(52, 384, 328, 24, 10, WOOD, INK, 4)   # sill

    # shelf with jars, top-right (no labels, just shapes)
    rect(640, 252, 350, 18, WOOD, )
    rect(640, 252, 350, 6, WOOD_D)
    for jx, jw, jh, jc in ((668, 62, 96, GLASS), (752, 52, 74, C('#f2c94c')),
                           (826, 66, 108, GLASS), (916, 54, 82, C('#e8836b'))):
        rrect(jx, 252 - jh, jw, jh, 12, jc, INK, 4)
        rrect(jx + 6, 252 - jh - 16, jw - 12, 20, 7, WOOD_D, INK, 3)
        circle(jx + jw / 2 - 10, 252 - jh / 2, 11, COOKIE)
        circle(jx + jw / 2 + 12, 252 - jh / 2 + 18, 10, COOKIE_D)

    # hanging lamp with a warm glow
    ellipse(512, 140, 138, 96, C('#fbe3ae'))
    ellipse(512, 140, 96, 66, C('#fdf0c4'))
    line((512, 0), (512, 84), 8, INK)
    poly([(452, 150), (572, 150), (540, 82), (484, 82)], TEAL, INK, 5)
    circle(512, 158, 24, GOLD_L, INK, 4)


def counter():
    # cabinet block on the right, countertop slab on top
    rect(452, 632, 572, 292, TEAL)
    rect(452, 632, 572, 292, TEAL)  # base
    poly([(452, 632), (1024, 632), (1024, 924), (452, 924)], TEAL, INK, 5)
    for dx in (486, 676, 866):      # cabinet doors
        rrect(dx, 676, 156, 214, 14, TEAL_L, TEAL_D, 6)
        circle(dx + 128, 786, 11, GOLD, INK, 3)
    rrect(428, 588, 596, 52, 16, C('#f4e3c2'), INK, 5)   # countertop
    rect(428, 624, 596, 10, C('#d9bd8f'))
    # crumbs scattered on the countertop
    for cx, cy, cr in ((520, 606, 6), (612, 616, 5), (700, 604, 7),
                       (820, 614, 5), (880, 602, 6), (660, 622, 4)):
        circle(cx, cy, cr, COOKIE_D)


def limb(pts, w, col):
    polyline(pts, w + 12, INK)
    polyline(pts, w, col)


def dog():
    # wagging tail, with motion arcs
    limb([(215, 790), (128, 724), (84, 618)], 54, DOG)
    circle(84, 610, 34, CREAM, INK, 5)
    arc(120, 660, 118, 150, 235, 9, INK)
    arc(120, 660, 152, 155, 225, 9, C('#b98a5a'))
    # feet and body
    ellipse(248, 928, 78, 32, DOG, INK, 5)
    ellipse(428, 928, 78, 32, DOG, INK, 5)
    for fx in (222, 256, 402, 436):
        line((fx, 908), (fx, 934), 6, INK)
    ellipse(338, 705, 178, 228, DOG, INK, 6)
    ellipse(338, 748, 116, 168, CREAM)
    # guard vest panels + gold badge of office
    poly([(196, 566), (282, 538), (298, 842), (228, 868), (182, 706)], NAVY, INK, 5)
    poly([(480, 566), (394, 538), (378, 842), (448, 868), (494, 706)], NAVY, INK, 5)
    for by in (640, 716, 792):
        circle(272, by, 10, GOLD, INK, 3)
        circle(404, by, 10, GOLD, INK, 3)
    star(338, 622, 40, GOLD, INK, 4)
    circle(338, 622, 13, GOLD_L, INK, 3)
    # collar
    arc(338, 520, 118, 25, 155, 30, RED, ry=52)
    # left arm waving cheerfully
    limb([(212, 632), (128, 548), (102, 452)], 60, DOG)
    circle(100, 438, 42, CREAM, INK, 5)
    for tx in (82, 104, 126):
        line((tx, 408), (tx - 4, 436), 6, INK)
    arc(100, 438, 74, 195, 285, 8, INK)
    arc(100, 438, 100, 205, 275, 8, C('#b98a5a'))
    # right arm stretched out, helpfully holding the jar (paw drawn later)
    limb([(468, 632), (540, 566), (592, 518)], 60, DOG)

    # head: floppy ears, big dopey face
    rellipse(192, 398, 58, 138, 16, BROWN, INK, 6)
    rellipse(484, 398, 58, 138, -16, BROWN, INK, 6)
    ellipse(338, 378, 170, 158, DOG, INK, 6)
    ellipse(338, 262, 96, 46, DOG_L)                    # forehead sheen
    ellipse(208, 452, 36, 21, PINK_L)                   # cheeks
    ellipse(468, 452, 36, 21, PINK_L)
    # eyes, glancing adoringly toward the raccoon
    for ex in (270, 406):
        ellipse(ex, 348, 35, 44, WHITE, INK, 5)
        circle(ex + 15, 340, 17, INK)
        circle(ex + 21, 333, 6, WHITE)
    arc(270, 292, 42, 205, 320, 10, INK, ry=26)         # raised brows
    arc(406, 292, 42, 220, 335, 10, INK, ry=26)
    # muzzle, nose, huge open grin with tongue out
    ellipse(338, 448, 108, 66, CREAM, INK, 5)
    ellipse(338, 414, 44, 29, INK)
    ellipse(324, 404, 14, 8, WHITE)
    for fx, fy in ((282, 448), (302, 462), (392, 448), (374, 462)):
        circle(fx, fy, 4, DOG_D)
    ellipse(338, 508, 74, 50, C('#7a2e22'), INK, 5)     # open mouth
    rrect(292, 472, 92, 28, 10, WHITE, INK, 4)          # top teeth
    line((338, 476), (338, 498), 5, INK)
    ellipse(366, 552, 35, 50, PINK, INK, 5)             # lolling tongue
    line((366, 522), (366, 584), 6, C('#d96b93'))
    # jaunty guard cap, tilted, with a gold badge
    dome = [(338 + 152 * math.cos(math.radians(a)),
             276 + 98 * math.sin(math.radians(a))) for a in range(180, 361, 10)]
    poly(dome, NAVY, INK, 5)
    rellipse(414, 272, 108, 27, 9, C('#1b3050'), INK, 5)   # brim
    circle(338, 220, 27, GOLD, INK, 4)
    star(338, 220, 17, GOLD_L, INK, 3)


def raccoon():
    # big striped tail curling up behind
    limb([(842, 548), (928, 544), (972, 472), (962, 384), (918, 330)], 72, GRAY)
    for p, q in (((916, 572), (944, 516)), ((946, 496), (990, 462)),
                 ((932, 420), (982, 402)), ((900, 356), (946, 330))):
        line(p, q, 24, GRAY_D)
    circle(918, 330, 34, GRAY_D, INK, 4)
    # feet on the countertop + shadow
    ellipse(765, 602, 142, 17, C('#d9bd8f'))
    ellipse(700, 594, 46, 20, GRAY_D, INK, 4)
    ellipse(832, 594, 46, 20, GRAY_D, INK, 4)
    # body and belly
    ellipse(765, 508, 108, 98, GRAY, INK, 6)
    ellipse(765, 534, 64, 64, CREAM)
    # pointy ears with pink inners
    poly([(672, 306), (694, 202), (750, 272)], GRAY, INK, 5)
    poly([(858, 306), (836, 202), (780, 272)], GRAY, INK, 5)
    poly([(692, 282), (704, 230), (730, 268)], PINK)
    poly([(838, 282), (826, 230), (800, 268)], PINK)
    # head with cheek fluff
    poly([(660, 380), (624, 442), (688, 438)], GRAY_L, INK, 4)
    poly([(870, 380), (906, 442), (842, 438)], GRAY_L, INK, 4)
    ellipse(765, 368, 114, 100, GRAY, INK, 6)
    ellipse(765, 306, 66, 34, GRAY_L)
    # burglar mask across the eyes
    poly([(652, 352), (700, 316), (830, 316), (878, 352),
          (846, 396), (802, 374), (765, 392), (728, 374), (684, 396)],
         GRAY_D, INK, 5)
    # smug half-lidded eyes, glancing at the loot
    for ex in (718, 812):
        ellipse(ex, 354, 25, 29, WHITE, INK, 4)
        circle(ex - 9, 360, 12, INK)
        circle(ex - 13, 354, 4, WHITE)
        ellipse(ex, 334, 27, 15, GRAY_D)                # heavy lid
        line((ex - 26, 336), (ex + 26, 330), 7, INK)
    # muzzle, nose, self-satisfied smirk with one tooth
    ellipse(765, 428, 60, 42, CREAM, INK, 5)
    ellipse(765, 410, 21, 15, INK)
    ellipse(758, 404, 7, 4, WHITE)
    arc(758, 430, 36, 15, 150, 8, INK, ry=28)
    poly([(782, 452), (798, 450), (790, 472)], WHITE, INK, 3)
    ellipse(682, 428, 24, 14, PINK_L)
    ellipse(848, 428, 24, 14, PINK_L)
    # arms clutching an armful of cookies
    limb([(682, 500), (700, 548), (742, 562)], 42, GRAY)
    limb([(848, 500), (832, 548), (790, 562)], 42, GRAY)
    cookie(718, 500, 44)
    cookie(798, 486, 48)
    cookie(758, 544, 50)
    cookie(828, 538, 36)
    cookie(688, 548, 34)
    circle(700, 556, 24, GRAY_D, INK, 4)                # paws over the haul
    circle(832, 556, 24, GRAY_D, INK, 4)
    for px in (692, 708, 824, 840):
        line((px, 540), (px, 560), 5, INK)


def jar_and_loot():
    # the cookie jar, tilted open toward the raccoon, cookies inside
    rellipse(588, 462, 82, 98, -16, GLASS, INK, 6)
    cookie(562, 500, 34)
    cookie(618, 528, 30)
    cookie(596, 448, 32)
    rellipse(588, 462, 82, 98, -16, C('#d8f2f4'))       # glass sheen wash
    cookie(562, 500, 34)
    cookie(618, 528, 30)
    cookie(596, 448, 32)
    rellipse(560, 376, 74, 25, -16, GLASS_D, INK, 5)    # rim
    rellipse(560, 376, 56, 16, -16, C('#4a2c14'))       # dark opening
    arc(574, 404, 70, 25, 155, 10, GLASS_D, ry=30)      # neck band
    line((540, 420), (528, 510), 12, WHITE)             # highlight streak
    # lid popped off, flying, with motion arcs
    ellipse(618, 176, 52, 20, RED, INK, 5)
    circle(618, 158, 15, GOLD, INK, 4)
    arc(618, 202, 64, 35, 140, 8, INK, ry=38)
    arc(618, 202, 86, 45, 130, 8, C('#b98a5a'), ry=52)
    # the dog's paw proudly holding the jar up
    circle(606, 536, 40, CREAM, INK, 5)
    for tx in (586, 608, 630):
        line((tx, 512), (tx + 2, 538), 6, INK)
    # cookies escaping in a happy arc toward the raccoon
    cookie(648, 330, 34)
    cookie(706, 282, 28)
    cookie(612, 588, 28)                                # one dropped on the counter
    cookie(512, 884, 34)                                # and one on the floor
    for cx, cy in ((676, 368), (640, 404), (724, 330), (556, 640), (596, 664)):
        circle(cx, cy, 6, COOKIE_D)                     # crumbs in flight
    # pure joy: hearts and sparkles, not a word anywhere
    heart(508, 214, 36, RED)
    heart(898, 150, 28, PINK)
    heart(74, 556, 24, PINK)
    sparkle(660, 216, 26)
    sparkle(486, 392, 22)
    sparkle(908, 640, 24)
    sparkle(96, 780, 22)


def encode_png(path):
    # downscale 2x -> 1024x1024 with box averaging (anti-aliasing)
    out = bytearray(1024 * 1024 * 3)
    src, dst = buf, out
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            dst[j]     = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            dst[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            dst[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += out[y * 1024 * 3:(y + 1) * 1024 * 3]

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    background()
    counter()
    dog()
    raccoon()
    jar_and_loot()
    try:
        os.makedirs('/output', exist_ok=True)
        path = '/output/entry.png'
        size = encode_png(path)
    except OSError:
        path = os.path.join(os.getcwd(), 'entry.png')
        size = encode_png(path)
    print(f'wrote {path} ({size} bytes, 1024x1024)')


if __name__ == '__main__':
    main()
