"""Batch 3: seven new non-liquid formats.

usage: python3 batch3_videos.py <name> <out.mp4>
names: afterimage stroop numbers memory mindread wyr gifts
"""
import math
import random
import sys

import cairo
import numpy as np

from common import (W, H, VideoWriter, Mixer, mux, text, text_width, rounded_rect, hex2rgb,
                    ease_out_back, ease_out, pluck, bell, kick, tick, whoosh, pad, midi,
                    noise_burst)
from cta import pop, cta_pill, end_actions, icon_heart
from bed import music_bed, riser, boom, bloop

FPS = 30
YELLOW = hex2rgb("#ffd23b")
PINK = hex2rgb("#ff3b5c")


def grad(c, top, bottom):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bottom)
    c.set_source(g)
    c.paint()


def fit(c, s, size, maxw=960, font="Inter Display Black"):
    w = text_width(c, s, size, font)
    return size if w <= maxw else size * maxw / w


def timer_bar(c, frac, y=1560, col=YELLOW, x=120, w=840):
    rounded_rect(c, x, y, w, 30, 15)
    c.set_source_rgba(1, 1, 1, 0.18)
    c.fill()
    if frac > 0.01:
        rounded_rect(c, x, y, max(30, w * frac), 30, 15)
        c.set_source_rgb(*col)
        c.fill()


def render_frames(out, total, draw):
    vw = VideoWriter(out + ".video.mp4", FPS)
    n = int(total * FPS)
    for f in range(n):
        c = vw.ctx()
        draw(c, f / FPS)
        vw.write()
    vw.close()
    return n / FPS


def finish(out, mx, total):
    mx.save(out + ".wav", total)
    mux(out + ".video.mp4", out + ".wav", out)
    print(out, "duration", round(total, 2))


# =====================================================================
# 1. Afterimage illusion: stare at a negative image, then it turns "colour"
# =====================================================================
def scene_picture(c, xf, x0=60, y0=470, w=960, h=1000):
    """A bright countryside picture drawn through colour transform xf."""
    c.save()
    rounded_rect(c, x0, y0, w, h, 40)
    c.clip()
    g = cairo.LinearGradient(0, y0, 0, y0 + h * 0.6)
    g.add_color_stop_rgb(0, *xf((0.10, 0.45, 0.95)))
    g.add_color_stop_rgb(1, *xf((0.55, 0.80, 1.00)))
    c.set_source(g)
    c.paint()
    # sun
    c.set_source_rgb(*xf((1.0, 0.85, 0.1)))
    c.arc(x0 + w * 0.75, y0 + h * 0.18, 85, 0, 2 * math.pi)
    c.fill()
    # mountains
    c.set_source_rgb(*xf((0.45, 0.30, 0.65)))
    c.move_to(x0, y0 + h * 0.55)
    c.line_to(x0 + w * 0.25, y0 + h * 0.28)
    c.line_to(x0 + w * 0.45, y0 + h * 0.50)
    c.line_to(x0 + w * 0.65, y0 + h * 0.32)
    c.line_to(x0 + w, y0 + h * 0.55)
    c.line_to(x0 + w, y0 + h)
    c.line_to(x0, y0 + h)
    c.close_path()
    c.fill()
    # hills
    c.set_source_rgb(*xf((0.15, 0.75, 0.20)))
    c.move_to(x0, y0 + h * 0.62)
    c.curve_to(x0 + w * 0.3, y0 + h * 0.52, x0 + w * 0.6, y0 + h * 0.70, x0 + w, y0 + h * 0.58)
    c.line_to(x0 + w, y0 + h)
    c.line_to(x0, y0 + h)
    c.close_path()
    c.fill()
    # lake
    c.set_source_rgb(*xf((0.05, 0.55, 0.90)))
    c.save()
    c.translate(x0 + w * 0.30, y0 + h * 0.84)
    c.scale(1, 0.32)
    c.arc(0, 0, 230, 0, 2 * math.pi)
    c.restore()
    c.fill()
    # house
    hx, hy = x0 + w * 0.66, y0 + h * 0.66
    c.set_source_rgb(*xf((0.90, 0.10, 0.10)))
    c.rectangle(hx, hy, 200, 150)
    c.fill()
    c.set_source_rgb(*xf((0.45, 0.20, 0.05)))
    c.move_to(hx - 25, hy)
    c.line_to(hx + 100, hy - 95)
    c.line_to(hx + 225, hy)
    c.close_path()
    c.fill()
    c.set_source_rgb(*xf((1.0, 0.9, 0.3)))
    c.rectangle(hx + 30, hy + 40, 45, 45)
    c.fill()
    c.set_source_rgb(*xf((0.3, 0.15, 0.05)))
    c.rectangle(hx + 120, hy + 60, 50, 90)
    c.fill()
    # trees
    for tx in (x0 + 90, x0 + 180, x0 + 830):
        ty = y0 + h * 0.66
        c.set_source_rgb(*xf((0.40, 0.22, 0.05)))
        c.rectangle(tx - 10, ty, 20, 70)
        c.fill()
        c.set_source_rgb(*xf((0.0, 0.55, 0.15)))
        c.arc(tx, ty - 20, 55, 0, 2 * math.pi)
        c.fill()
    # flowers
    rnd = random.Random(4)
    for _ in range(40):
        fx = x0 + rnd.uniform(20, w - 20)
        fy = y0 + h * rnd.uniform(0.70, 0.98)
        if abs(fx - (x0 + w * 0.30)) < 240 and abs(fy - (y0 + h * 0.84)) < 80:
            continue
        c.set_source_rgb(*xf(rnd.choice([(1, 0.2, 0.6), (1, 0.9, 0.1), (1, 0.4, 0.1)])))
        c.arc(fx, fy, 9, 0, 2 * math.pi)
        c.fill()
    c.restore()


def neg(rgb):
    return tuple(1 - v for v in rgb)


def gray(rgb):
    l = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    return (l, l, l)


def afterimage(out):
    HOOK, STARE = 2.5, 16.0
    SWITCH = HOOK + STARE
    total = SWITCH + 9.0
    dot = (540, 470 + 520)

    def draw(c, t):
        grad(c, (0.04, 0.04, 0.07), (0.01, 0.01, 0.02))
        if t < SWITCH:
            scene_picture(c, neg)
        else:
            scene_picture(c, gray)
        # fixation dot
        c.set_source_rgb(1, 0, 0) if t < SWITCH else c.set_source_rgb(0.1, 0.1, 0.1)
        c.arc(*dot, 13, 0, 2 * math.pi)
        c.fill()
        c.set_source_rgb(1, 1, 1)
        c.set_line_width(4)
        c.arc(*dot, 17, 0, 2 * math.pi)
        c.stroke()
        if t < HOOK:
            s = pop(t)
            text(c, "STARE AT THE", W / 2, 200, 96 * s, stroke=12)
            text(c, "RED DOT", W / 2, 320, 120 * s, PINK, stroke=14)
            text(c, "for 15 seconds. Don't look away.", W / 2, 1580, 46, font="Inter", stroke=8)
        elif t < SWITCH:
            remain = math.ceil(SWITCH - t)
            text(c, str(remain), W / 2, 260, 150, (1, 1, 1), stroke=14)
            text(c, "keep staring...", W / 2, 1580, 46, font="Inter", stroke=8, alpha=0.8)
            # thin ring countdown around the dot
            frac = (t - HOOK) / STARE
            c.set_source_rgba(1, 1, 1, 0.8)
            c.set_line_width(5)
            c.arc(*dot, 32, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac)
            c.stroke()
        else:
            a = t - SWITCH
            if a < 3.0:
                text(c, "KEEP LOOKING AT THE DOT", W / 2, 260, 64, (1, 1, 1), stroke=10)
            else:
                s = ease_out_back((a - 3.0) / 0.4)
                text(c, "THIS PHOTO IS", W / 2, 210, 90 * s, stroke=12)
                text(c, "BLACK & WHITE", W / 2, 320, 100 * s, YELLOW, stroke=14)
            if a > 4.2:
                end_actions(c, a - 4.2, 1560, [("comment", "Did you see colors?")])
                if a > 5.4:
                    cta_pill(c, a - 5.4, "share", "Send this to a friend", 1680, dur=3.6)

    total = render_frames(out, total, draw)
    mx = Mixer(total + 1)
    mx.add(0, whoosh(0.8), 0.4)
    mx.add(0.0, pad([midi(57), midi(64), midi(69)], HOOK + STARE, vol=0.12), 1)
    for k in range(int(STARE)):
        mx.add(HOOK + k, tick(), 0.25 + 0.03 * k)
    mx.add(SWITCH - 1.5, riser(1.5), 0.4)
    mx.add(SWITCH, bell(midi(81), 2.0), 0.6)
    mx.add(SWITCH, pad([midi(60), midi(64), midi(67), midi(72)], 8.5, vol=0.14), 1)
    mx.add(SWITCH + 3.0, boom(), 0.6)
    finish(out, mx, total)


# =====================================================================
# 2. Stroop test
# =====================================================================
COLORS = {"RED": "#ff3b3b", "BLUE": "#3b7bff", "GREEN": "#2ee86e", "YELLOW": "#ffe03b",
          "PURPLE": "#b25bff", "ORANGE": "#ff9a2e"}


def stroop(out):
    rnd = random.Random(11)
    names = list(COLORS)
    rounds = [(6, 1.5, "ROUND 1", "EASY"), (8, 1.0, "ROUND 2", "FAST"),
              (10, 0.62, "ROUND 3", "IMPOSSIBLE")]
    HOOK = 3.2
    seq = []  # (t0, dur, word, colour, round)
    t = HOOK
    banners = []
    for ri, (n, d, label, sub) in enumerate(rounds):
        banners.append((t, label, sub))
        t += 1.1
        prev = None
        for _ in range(n):
            w = rnd.choice(names)
            col = rnd.choice([x for x in names if x != w and x != prev])
            prev = col
            seq.append((t, d, w, col, ri))
            t += d
    END = t
    total = END + 5.0

    def draw(c, t):
        grad(c, (0.07, 0.07, 0.10), (0.02, 0.02, 0.03))
        if t < HOOK:
            s = pop(t)
            text(c, "SAY THE COLOR", W / 2, 360, 100 * s, stroke=12)
            text(c, "NOT THE WORD", W / 2, 480, 100 * s, YELLOW, stroke=12)
            if t > 0.8:
                b = ease_out_back((t - 0.8) / 0.35)
                text(c, "RED", W / 2, 860, 200 * b, hex2rgb(COLORS["BLUE"]))
                text(c, "you say: \"BLUE\"", W / 2, 1040, 60 * b, font="Inter", stroke=8)
            if t > 1.6:
                text(c, "Out loud. Don't stop.", W / 2, 1250, 52, font="Inter",
                     alpha=min(1, (t - 1.6) * 3))
            return
        if t >= END:
            a = t - END
            s = ease_out_back(a / 0.4)
            text(c, "HOW FAR", W / 2, 520, 120 * s, stroke=14)
            text(c, "DID YOU GET?", W / 2, 650, 120 * s, YELLOW, stroke=14)
            if a > 0.5:
                end_actions(c, a - 0.5, 860, [("comment", "Comment Round 1, 2 or 3"),
                                              ("share", "Make a friend try it"),
                                              ("follow", "Follow for Part 2")])
            return
        for (t0, label, sub) in banners:
            if t0 <= t < t0 + 1.1:
                a = t - t0
                s = ease_out_back(a / 0.3)
                text(c, label, W / 2, 860, 140 * s, stroke=14)
                rounded_rect(c, W / 2 - 200, 960, 400, 90, 45)
                c.set_source_rgb(*(PINK if sub == "IMPOSSIBLE" else YELLOW))
                c.fill()
                text(c, sub, W / 2, 1005, 52, (0.05, 0.05, 0.08))
                return
        for (t0, d, w, col, ri) in seq:
            if t0 <= t < t0 + d:
                a = (t - t0) / 0.12
                s = ease_out_back(min(1, a))
                text(c, w, W / 2, 900, fit(c, w, 220) * s, hex2rgb(COLORS[col]))
                text(c, rounds[ri][2], W / 2, 280, 60, (1, 1, 1), alpha=0.6)
                # progress
                idx = [x for x in seq if x[4] == ri].index((t0, d, w, col, ri))
                n = rounds[ri][0]
                for k in range(n):
                    c.set_source_rgba(1, 1, 1, 1 if k <= idx else 0.25)
                    c.arc(W / 2 - (n - 1) * 22 + k * 44, 360, 10, 0, 2 * math.pi)
                    c.fill()
                if ri == 0 and idx < 2:
                    cta_pill(c, t - seq[0][0], "comment", "Comment how far you got", 1560,
                             dur=3.0)
                return

    total = render_frames(out, total, draw)
    mx = Mixer(total + 1)
    mx.add(0, whoosh(0.7), 0.4)
    for i, (t0, label, sub) in enumerate(banners):
        mx.add(t0, whoosh(0.5, seed=i), 0.4)
        mx.add(t0 + 0.05, kick(), 0.5)
    music_bed(mx, 0, total, bpm=90, vol=0.35, drums=False)
    bpms = [90, 120, 160]
    for ri in range(3):
        rs = [x for x in seq if x[4] == ri]
        music_bed(mx, rs[0][0], rs[-1][0] + rs[-1][1], bpm=bpms[ri], vol=0.5, chords_on=False)
    for (t0, d, w, col, ri) in seq:
        mx.add(t0, tick(), 0.5)
    for j, n in enumerate([72, 76, 79, 84]):
        mx.add(END + j * 0.1, pluck(midi(n), 1.2), 0.5)
    finish(out, mx, total)


# =====================================================================
# 3. Hidden number dot plates
# =====================================================================
def number_mask(s, size=800):
    surf = cairo.ImageSurface(cairo.FORMAT_A8, size, size)
    c = cairo.Context(surf)
    text(c, s, size / 2, size / 2, 560 if len(s) == 2 else 640, (1, 1, 1),
         font="Inter Display Black")
    surf.flush()
    stride = surf.get_stride()
    arr = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(size, stride)[:, :size]
    return arr > 127


def pack_circles(R=380, seed=0):
    rnd = random.Random(seed)
    cell = 34
    grid = {}
    circles = []
    for rad in [17, 15, 13, 11, 9, 7.5, 6]:
        for _ in range(9000):
            a = rnd.uniform(0, 2 * math.pi)
            d = R * math.sqrt(rnd.random())
            x, y = d * math.cos(a), d * math.sin(a)
            if d + rad > R:
                continue
            gx, gy = int(x // cell), int(y // cell)
            ok = True
            for i in range(gx - 1, gx + 2):
                for j in range(gy - 1, gy + 2):
                    for (cx, cy, cr) in grid.get((i, j), ()):
                        if (cx - x) ** 2 + (cy - y) ** 2 < (cr + rad + 2.5) ** 2:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if ok:
                grid.setdefault((gx, gy), []).append((x, y, rad))
                circles.append((x, y, rad))
    return circles


PLATES = [  # number, inside palette, outside palette
    ("12", ["#e8742c", "#f08a3a", "#d9632a", "#f2a15a"], ["#7fa83a", "#94b84a", "#6b9632", "#a8c060"]),
    ("74", ["#e3a22e", "#d88c2a", "#eeb44a", "#c97f28"], ["#8fae4c", "#a0b85a", "#7d9e44", "#b0c472"]),
    ("6", ["#d4544a", "#c9483f", "#e0645a", "#bf4a42"], ["#a69a50", "#b5a95e", "#9a8e48", "#c2b870"]),
    ("29", ["#c88a4a", "#bd7f42", "#d39652", "#b47a40"], ["#a4954c", "#b0a058", "#988a46", "#bcae66"]),
    ("45", ["#bf9a4c", "#c8a458", "#b69146", "#cfad62"], ["#9ea450", "#a9af5c", "#949a4a", "#b3b968"]),
]


def numbers(out):
    HOOK, SHOW, REVEAL = 2.2, 3.6, 1.6
    seg = SHOW + REVEAL
    cx, cy, R = 540, 960, 400
    plates = []
    for i, (num, inside, outside) in enumerate(PLATES):
        mask = number_mask(num)
        circ = pack_circles(R - 10, seed=i)
        rnd = random.Random(100 + i)
        items = []
        for (x, y, r) in circ:
            mx_, my_ = int((x / (R - 10)) * 380 + 400), int((y / (R - 10)) * 380 + 400)
            inn = mask[min(799, max(0, my_)), min(799, max(0, mx_))]
            col = hex2rgb(rnd.choice(inside if inn else outside))
            j = rnd.uniform(-0.04, 0.04)
            col = tuple(min(1, max(0, v + j)) for v in col)
            items.append((x, y, r, col))
        plates.append((num, items))
    total = HOOK + seg * len(PLATES) + 5.0

    def draw(c, t):
        grad(c, (0.10, 0.10, 0.12), (0.03, 0.03, 0.04))
        if t < HOOK:
            s = pop(t)
            text(c, "WHAT NUMBER", W / 2, 230, 100 * s, stroke=12)
            text(c, "DO YOU SEE?", W / 2, 345, 100 * s, YELLOW, stroke=12)
            num, items = plates[0]
        elif t < HOOK + seg * len(PLATES):
            i = int((t - HOOK) // seg)
            num, items = plates[i]
            a = (t - HOOK) - i * seg
            text(c, f"PLATE {i + 1}/5", W / 2, 230, 80, stroke=10)
            labels = ["EASY", "EASY", "MEDIUM", "HARD", "THE HARDEST ONE"]
            text(c, labels[i], W / 2, 330, 50, PINK if i == 4 else YELLOW, font="Inter")
            if a < SHOW:
                timer_bar(c, 1 - a / SHOW, y=1440)
            if i == 1 and a < SHOW:
                cta_pill(c, a, "comment", "Comment every number you see", 1540, dur=SHOW)
        else:
            a = t - HOOK - seg * len(PLATES)
            s = ease_out_back(a / 0.4)
            text(c, "HOW MANY", W / 2, 560, 120 * s, stroke=14)
            text(c, "DID YOU SEE?", W / 2, 690, 120 * s, YELLOW, stroke=14)
            text(c, "Answers: 12  74  6  29  45", W / 2, 820, 54 * s, font="Inter", stroke=8)
            if a > 0.6:
                end_actions(c, a - 0.6, 980, [("comment", "Comment your score /5"),
                                              ("share", "Test your friends"),
                                              ("follow", "Follow for Part 2")])
            return
        # plate
        c.set_source_rgb(0.93, 0.91, 0.86)
        c.arc(cx, cy, R + 12, 0, 2 * math.pi)
        c.fill()
        for (x, y, r, col) in items:
            c.set_source_rgb(*col)
            c.arc(cx + x, cy + y, r, 0, 2 * math.pi)
            c.fill()
        if t >= HOOK:
            i = int((t - HOOK) // seg)
            a = (t - HOOK) - i * seg
            if a >= SHOW:
                b = ease_out_back((a - SHOW) / 0.3)
                c.set_source_rgba(0, 0, 0, 0.35)
                c.arc(cx, cy, R + 12, 0, 2 * math.pi)
                c.fill()
                text(c, num, cx, cy, (300 if len(num) == 2 else 360) * b, YELLOW, stroke=16)

    total = render_frames(out, total, draw)
    mx = Mixer(total + 1)
    music_bed(mx, 0, total, bpm=96, prog=(52, 48, 55, 50), vol=0.5)
    mx.add(0, whoosh(0.7), 0.4)
    for i in range(len(PLATES)):
        t0 = HOOK + i * seg
        mx.add(t0, whoosh(0.4, seed=i), 0.35)
        for k in range(3):
            mx.add(t0 + 0.6 + k * 1.0, tick(), 0.4)
        mx.add(t0 + SHOW, bell(midi(84), 1.2), 0.5)
    finish(out, mx, total)


# =====================================================================
# 4. Memory test: what changed?
# =====================================================================
SHAPES = ["circle", "square", "triangle", "star", "heart", "diamond"]
SHAPE_COLS = ["#ff3b5c", "#3b8bff", "#2ee86e", "#ffd23b", "#b36bff", "#ff8a3b"]


def draw_shape(c, kind, x, y, s, col):
    c.save()
    c.translate(x, y)
    c.set_source_rgb(*hex2rgb(col))
    if kind == "circle":
        c.arc(0, 0, s, 0, 2 * math.pi)
    elif kind == "square":
        rounded_rect(c, -s * 0.9, -s * 0.9, s * 1.8, s * 1.8, s * 0.2)
    elif kind == "triangle":
        c.move_to(0, -s)
        c.line_to(s, s * 0.8)
        c.line_to(-s, s * 0.8)
        c.close_path()
    elif kind == "diamond":
        c.move_to(0, -s)
        c.line_to(s * 0.8, 0)
        c.line_to(0, s)
        c.line_to(-s * 0.8, 0)
        c.close_path()
    elif kind == "star":
        for k in range(10):
            r = s if k % 2 == 0 else s * 0.45
            a = -math.pi / 2 + k * math.pi / 5
            (c.move_to if k == 0 else c.line_to)(r * math.cos(a), r * math.sin(a))
        c.close_path()
    elif kind == "heart":
        c.restore()
        icon_heart(c, x, y + s * 0.05, s * 2.1, hex2rgb(col))
        return
    c.fill()
    c.restore()


def memory(out):
    rnd = random.Random(21)
    rounds = []
    for ri, (cols, rows, change) in enumerate([(3, 3, "color"), (4, 3, "shape"), (4, 4, "swap")]):
        items = [(rnd.choice(SHAPES), rnd.choice(SHAPE_COLS)) for _ in range(cols * rows)]
        after = list(items)
        if change == "color":
            k = rnd.randrange(len(items))
            after[k] = (items[k][0], rnd.choice([x for x in SHAPE_COLS if x != items[k][1]]))
            changed = [k]
        elif change == "shape":
            k = rnd.randrange(len(items))
            after[k] = (rnd.choice([x for x in SHAPES if x != items[k][0]]), items[k][1])
            changed = [k]
        else:
            while True:
                a, b = rnd.sample(range(len(items)), 2)
                if items[a] != items[b]:
                    break
            after[a], after[b] = items[b], items[a]
            changed = [a, b]
        rounds.append((cols, rows, items, after, changed))
    HOOK, MEM, BLANK, FIND, REV = 2.4, 4.0, 0.5, 5.0, 1.8
    seg = 0.9 + MEM + BLANK + FIND + REV
    total = HOOK + seg * 3 + 5.0

    def grid_pos(cols, rows, k):
        cw, ch = 900 / cols, 900 / rows
        return 90 + cw * (k % cols + 0.5), 520 + ch * (k // cols + 0.5), min(cw, ch) * 0.33

    def draw(c, t):
        grad(c, (0.08, 0.06, 0.16), (0.02, 0.02, 0.04))
        if t < HOOK:
            s = pop(t)
            text(c, "MEMORY TEST", W / 2, 700, 120 * s, YELLOW, stroke=14)
            text(c, "Memorize it. Then spot", W / 2, 860, 56 * s, font="Inter", stroke=8)
            text(c, "what changed.", W / 2, 940, 56 * s, font="Inter", stroke=8)
            text(c, "3 rounds. Gets harder.", W / 2, 1060, 46 * s, PINK, font="Inter")
            return
        if t >= HOOK + seg * 3:
            a = t - HOOK - seg * 3
            s = ease_out_back(a / 0.4)
            text(c, "HOW MANY", W / 2, 560, 120 * s, stroke=14)
            text(c, "DID YOU GET?", W / 2, 690, 120 * s, YELLOW, stroke=14)
            if a > 0.5:
                end_actions(c, a - 0.5, 880, [("comment", "Comment your score /3"),
                                              ("share", "Challenge a friend"),
                                              ("follow", "Follow for Part 2")])
            return
        ri = int((t - HOOK) // seg)
        a = (t - HOOK) - ri * seg
        cols, rows, items, after, changed = rounds[ri]
        text(c, f"ROUND {ri + 1}/3", W / 2, 230, 84, stroke=10)
        if a < 0.9:
            s = ease_out_back(a / 0.3)
            text(c, ["EASY", "MEDIUM", "HARD"][ri], W / 2, 900, 130 * s,
                 [hex2rgb("#2ee86e"), YELLOW, PINK][ri], stroke=14)
            return
        a -= 0.9
        rounded_rect(c, 70, 500, 940, 940, 40)
        c.set_source_rgba(1, 1, 1, 0.06)
        c.fill()
        if a < MEM:
            text(c, "MEMORIZE", W / 2, 340, 70, YELLOW, stroke=10)
            for k, (sh, col) in enumerate(items):
                x, y, s = grid_pos(cols, rows, k)
                draw_shape(c, sh, x, y, s * min(1, ease_out_back(a / 0.3 - k * 0.03)), col)
            timer_bar(c, 1 - a / MEM)
        elif a < MEM + BLANK:
            c.set_source_rgba(1, 1, 1, 0.9 * (1 - (a - MEM) / BLANK))
            c.paint()
        else:
            b = a - MEM - BLANK
            text(c, "WHAT CHANGED?", W / 2, 340, 70, PINK, stroke=10)
            for k, (sh, col) in enumerate(after):
                x, y, s = grid_pos(cols, rows, k)
                draw_shape(c, sh, x, y, s, col)
            if b < FIND:
                timer_bar(c, 1 - b / FIND, col=PINK)
                if ri == 0:
                    cta_pill(c, b, "like", "Double-tap if you spot it", 1680, dur=FIND)
            else:
                r = ease_out((b - FIND) / 0.4)
                for k in changed:
                    x, y, s = grid_pos(cols, rows, k)
                    c.set_source_rgb(*YELLOW)
                    c.set_line_width(9)
                    c.arc(x, y, s * 1.55, -math.pi / 2, -math.pi / 2 + 2 * math.pi * r)
                    c.stroke()
                text(c, ["Color changed!", "Shape changed!", "Two swapped!"][ri], W / 2,
                     1560, 56, YELLOW, font="Inter", stroke=8)

    total = render_frames(out, total, draw)
    mx = Mixer(total + 1)
    music_bed(mx, 0, total, bpm=100, prog=(53, 50, 46, 48), vol=0.5)
    for ri in range(3):
        t0 = HOOK + ri * seg
        mx.add(t0, whoosh(0.5, seed=ri), 0.4)
        m0 = t0 + 0.9
        for k in range(4):
            mx.add(m0 + k, tick(), 0.4)
        mx.add(m0 + MEM, noise_burst(0.3, 12), 0.3)
        mx.add(m0 + MEM + BLANK, bloop(400), 0.5)
        for k in range(5):
            mx.add(m0 + MEM + BLANK + k, tick(), 0.45)
        mx.add(m0 + MEM + BLANK + FIND, bell(midi(84), 1.2), 0.55)
    finish(out, mx, total)


# =====================================================================
# 5. Mind-reading trick
# =====================================================================
def mindread(out):
    steps = [
        ("Think of a number", "from 1 to 10", 3.6),
        ("Multiply it by 9", "", 3.4),
        ("Add the two digits", "together  (e.g. 27 → 2 + 7)", 4.2),
        ("Subtract 5", "", 3.0),
        ("Turn it into a letter", "1 = A   2 = B   3 = C   4 = D ...", 4.2),
        ("Think of a COUNTRY", "that starts with that letter", 4.0),
        ("Take its 2nd letter", "Think of an ANIMAL starting with it", 4.6),
        ("Think of the color", "of that animal", 3.4),
    ]
    HOOK = 2.4
    t = HOOK
    sched = []
    for s in steps:
        sched.append((t, *s))
        t += s[2]
    REV = t
    total = REV + 9.5

    def draw(c, t):
        hue_shift = 0.5 + 0.5 * math.sin(t * 0.3)
        grad(c, (0.10 + 0.08 * hue_shift, 0.04, 0.22 - 0.06 * hue_shift), (0.01, 0.01, 0.03))
        # floating sparkles
        rr = random.Random(2)
        for _ in range(50):
            x, y, sp = rr.uniform(0, W), rr.uniform(0, H), rr.uniform(10, 40)
            c.set_source_rgba(1, 1, 1, 0.12 + 0.1 * math.sin(t * 2 + x))
            c.arc(x, (y - t * sp) % H, 2.5, 0, 2 * math.pi)
            c.fill()
        if t < HOOK:
            s = pop(t)
            text(c, "I CAN READ", W / 2, 760, 120 * s, stroke=14)
            text(c, "YOUR MIND", W / 2, 890, 130 * s, YELLOW, stroke=14)
            text(c, "Follow every step. Don't skip.", W / 2, 1040, 50, font="Inter", stroke=8,
                 alpha=min(1, t * 2))
            return
        if t < REV:
            for i, (t0, a1, a2, d) in enumerate(sched):
                if t0 <= t < t0 + d:
                    a = t - t0
                    s = ease_out_back(a / 0.35)
                    text(c, f"STEP {i + 1}", W / 2, 640, 50, PINK, font="Inter")
                    text(c, a1, W / 2, 800, fit(c, a1, 92) * s, stroke=12)
                    if a2:
                        text(c, a2, W / 2, 920, fit(c, a2, 54, font="Inter") * s, YELLOW,
                             font="Inter", stroke=8)
                    timer_bar(c, 1 - a / d, y=1120, col=(1, 1, 1), x=240, w=600)
                    for k in range(len(sched)):
                        c.set_source_rgba(1, 1, 1, 1 if k <= i else 0.22)
                        c.arc(W / 2 - (len(sched) - 1) * 20 + k * 40, 1220, 9, 0, 2 * math.pi)
                        c.fill()
                    if i == 1:
                        cta_pill(c, a, "save", "Save this to try on friends", 1450, dur=d)
            return
        a = t - REV
        if a < 1.6:
            text(c, "Are you thinking of a...", W / 2, 900, 70 * ease_out_back(a / 0.4),
                 font="Inter", stroke=8)
            return
        b = a - 1.6
        s = ease_out_back(b / 0.35)
        text(c, "GRAY", W / 2, 640, 150 * s, (0.75, 0.75, 0.8), stroke=14)
        text(c, "ELEPHANT", W / 2, 790, 150 * s, (0.75, 0.75, 0.8), stroke=14)
        if b > 0.9:
            s2 = ease_out_back((b - 0.9) / 0.35)
            text(c, "in DENMARK?", W / 2, 960, 110 * s2, YELLOW, stroke=14)
        if b > 2.0:
            end_actions(c, b - 2.0, 1150, [("comment", "Comment if I got you"),
                                           ("share", "Try it on a friend"),
                                           ("follow", "Follow for more tricks")])

    total = render_frames(out, total, draw)
    mx = Mixer(total + 1)
    mx.add(0, whoosh(0.8), 0.4)
    mx.add(0.2, bell(midi(76), 1.5), 0.3)
    dur = REV - HOOK
    for i, ch in enumerate([[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 55, 59]] * 3):
        t0 = HOOK + i * 3.0
        if t0 < REV:
            mx.add(t0, pad([midi(n) for n in ch], min(3.2, REV - t0 + 0.4), vol=0.13), 1)
    for (t0, a1, a2, d) in sched:
        mx.add(t0, bell(midi(88), 1.0), 0.25)
        k = 0.5
        while k < d:
            mx.add(t0 + k, tick(), 0.18)
            k += 0.5
    mx.add(REV, riser(1.6), 0.5)
    mx.add(REV + 1.6, boom(), 0.8)
    mx.add(REV + 1.6, pad([midi(48), midi(55), midi(60), midi(64)], total - REV - 1.6, vol=0.15), 1)
    mx.add(0.0, pad([midi(57), midi(60), midi(64)], HOOK + 0.4, vol=0.13), 1)
    mx.add(REV + 2.5, bell(midi(84), 1.5), 0.5)
    finish(out, mx, total)


# =====================================================================
# 6. Would you rather: rapid fire
# =====================================================================
WYR = [
    ("Be able to fly", "Be invisible"),
    ("$1,000,000 right now", "$10,000 every month forever"),
    ("Never use social media again", "Never watch a movie again"),
    ("Always be 10 min late", "Always be 20 min early"),
    ("Talk to animals", "Speak every language"),
    ("Live without music", "Live without your phone"),
    ("Be the funniest in the room", "Be the smartest in the room"),
]


def wrap(c, s, size, maxw, font="Inter Display Black"):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_width(c, trial, size, font) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def wyr(out):
    HOOK, Q = 2.6, 5.0
    total = HOOK + Q * len(WYR) + 5.0
    top_col, bot_col = hex2rgb("#e8304f"), hex2rgb("#2f6bff")

    def draw(c, t):
        if t < HOOK:
            grad(c, (0.15, 0.05, 0.12), (0.03, 0.05, 0.15))
            s = pop(t)
            text(c, "WOULD YOU", W / 2, 720, 130 * s, stroke=14)
            text(c, "RATHER?", W / 2, 860, 140 * s, YELLOW, stroke=14)
            text(c, "Remember your A's & B's", W / 2, 1020, 54, font="Inter", stroke=8,
                 alpha=min(1, t * 2))
            text(c, "7 questions. 5 seconds each.", W / 2, 1100, 46, PINK, font="Inter",
                 alpha=min(1, max(0, t - 0.5) * 2))
            return
        if t >= HOOK + Q * len(WYR):
            grad(c, (0.15, 0.05, 0.12), (0.03, 0.05, 0.15))
            a = t - HOOK - Q * len(WYR)
            s = ease_out_back(a / 0.4)
            text(c, "COMMENT YOUR", W / 2, 520, 100 * s, stroke=12)
            text(c, "ANSWERS", W / 2, 640, 120 * s, YELLOW, stroke=14)
            text(c, "like:  A B B A B A A", W / 2, 770, 58 * s, font="Inter", stroke=8)
            if a > 0.5:
                end_actions(c, a - 0.5, 940, [("comment", "Find someone with your combo"),
                                              ("share", "Send to your best friend"),
                                              ("follow", "Follow for Part 2")])
            return
        i = int((t - HOOK) // Q)
        a = (t - HOOK) - i * Q
        A, B = WYR[i]
        slide = ease_out(a / 0.3)
        c.rectangle(0, 0, W, H / 2)
        c.set_source_rgb(*top_col)
        c.fill()
        c.rectangle(0, H / 2, W, H / 2)
        c.set_source_rgb(*bot_col)
        c.fill()
        text(c, f"{i + 1}/{len(WYR)}", W / 2, 170, 54, (1, 1, 1), alpha=0.85)
        for (lab, opt, cy, dx) in (("A", A, 560, -1), ("B", B, 1300, 1)):
            off = (1 - slide) * 900 * dx
            text(c, lab, W / 2 + off, cy - 200, 110, (1, 1, 1), alpha=0.35)
            lines = wrap(c, opt.upper(), 92, 900)
            size = 92 if len(lines) <= 2 else 74
            lines = wrap(c, opt.upper(), size, 900)
            y0 = cy - (len(lines) - 1) * size * 0.55
            for k, ln in enumerate(lines):
                text(c, ln, W / 2 + off, y0 + k * size * 1.1, size, stroke=10)
        # OR badge
        s = ease_out_back(a / 0.35)
        c.set_source_rgb(1, 1, 1)
        c.arc(W / 2, H / 2, 85 * s, 0, 2 * math.pi)
        c.fill()
        text(c, "OR", W / 2, H / 2, 64 * s, (0.08, 0.08, 0.1))
        # timer ring around badge
        c.set_source_rgb(*YELLOW)
        c.set_line_width(10)
        c.arc(W / 2, H / 2, 100, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - a / Q))
        c.stroke()
        if i == 1:
            cta_pill(c, a, "comment", "Comment your answers at the end", 1720, dur=Q)

    total = render_frames(out, total, draw)
    mx = Mixer(total + 1)
    music_bed(mx, 0, total, bpm=112, prog=(48, 55, 57, 53), minor=False, vol=0.6)
    mx.add(0, whoosh(0.8), 0.4)
    for i in range(len(WYR)):
        t0 = HOOK + i * Q
        mx.add(t0, whoosh(0.4, seed=i), 0.45)
        mx.add(t0 + 0.15, pluck(midi(76), 0.5), 0.4)
        for k in (2, 3, 4):
            mx.add(t0 + k, tick(), 0.4)
    for j, n in enumerate([72, 76, 79, 84]):
        mx.add(HOOK + Q * len(WYR) + j * 0.1, pluck(midi(n), 1.2), 0.5)
    finish(out, mx, total)


# =====================================================================
# 7. Pick a gift
# =====================================================================
GIFTS = [
    ("#ff3b5c", "#ffd23b", "$10,000", "CASH"),
    ("#3b8bff", "#ffffff", "A PET", "DRAGON"),
    ("#2ee86e", "#ff3b5c", "ONE (1)", "SOCK"),
    ("#b36bff", "#2ee86e", "FREE PIZZA", "FOR LIFE"),
]


def gift_box(c, x, y, s, box, ribbon, lid_off=0.0, lid_rot=0.0, num=None):
    w, h = 300 * s, 230 * s
    c.save()
    c.translate(x, y)
    rounded_rect(c, -w / 2, -h / 2 + 30 * s, w, h, 16 * s)
    c.set_source_rgb(*hex2rgb(box))
    c.fill()
    c.set_source_rgb(*hex2rgb(ribbon))
    c.rectangle(-22 * s, -h / 2 + 30 * s, 44 * s, h)
    c.fill()
    # lid (fades out as it flies off)
    lid_alpha = max(0.0, 1 - lid_off / (140 * s))
    c.push_group()
    c.save()
    c.translate(lid_off * 0.6, -h / 2 + 10 * s - lid_off)
    c.rotate(lid_rot)
    rounded_rect(c, -w / 2 - 18 * s, -30 * s, w + 36 * s, 60 * s, 14 * s)
    c.set_source_rgb(*[min(1, v * 1.15) for v in hex2rgb(box)])
    c.fill()
    c.set_source_rgb(*hex2rgb(ribbon))
    c.rectangle(-22 * s, -30 * s, 44 * s, 60 * s)
    c.fill()
    for d in (-1, 1):
        c.save()
        c.scale(d, 1)
        c.move_to(0, -30 * s)
        c.curve_to(40 * s, -110 * s, 110 * s, -60 * s, 0, -30 * s)
        c.set_source_rgb(*hex2rgb(ribbon))
        c.fill()
        c.restore()
    c.restore()
    c.pop_group_to_source()
    c.paint_with_alpha(lid_alpha)
    if num is not None:
        c.set_source_rgba(0, 0, 0, 0.25)
        c.arc(0, 50 * s, 58 * s, 0, 2 * math.pi)
        c.fill()
        text(c, str(num), 0, 50 * s, 90 * s, (1, 1, 1))
    c.restore()


def gifts(out):
    HOOK, PICK, OPEN = 1.8, 5.0, 2.8
    total = HOOK + PICK + OPEN * 4 + 5.0
    pos = [(285, 760), (795, 760), (285, 1240), (795, 1240)]

    def draw(c, t):
        grad(c, (0.20, 0.06, 0.18), (0.04, 0.03, 0.10))
        if t < HOOK + PICK:
            s = pop(t)
            text(c, "PICK A GIFT", W / 2, 230, 120 * s, YELLOW, stroke=14)
            text(c, "No changing your answer!", W / 2, 350, 52, font="Inter", stroke=8)
            for k, (box, rib, *_r) in enumerate(GIFTS):
                wob = math.sin(t * 6 + k) * 0.04 if t > HOOK else 0
                x, y = pos[k]
                c.save()
                c.translate(x, y)
                c.rotate(wob)
                gift_box(c, 0, 0, ease_out_back(t / 0.4 - k * 0.15), box, rib, num=k + 1)
                c.restore()
            if t > HOOK:
                n = math.ceil(HOOK + PICK - t)
                text(c, str(n), W / 2, 1000, 120, (1, 1, 1), stroke=14)
                cta_pill(c, t - HOOK, "comment", "Comment your number NOW", 1560, dur=PICK)
            return
        if t < HOOK + PICK + OPEN * 4:
            a = t - HOOK - PICK
            cur = int(a // OPEN)
            b = a - cur * OPEN
            text(c, "OPENING...", W / 2, 230, 90, YELLOW, stroke=12)
            for k, (box, rib, l1, l2) in enumerate(GIFTS):
                x, y = pos[k]
                if k < cur or (k == cur and b > 0.5):
                    bb = b - 0.5 if k == cur else 9
                    gift_box(c, x, y + 60, 0.75, box, rib, lid_off=min(260, bb * 900),
                             lid_rot=min(0.9, bb * 2))
                    s = ease_out_back(bb / 0.35)
                    rounded_rect(c, x - 230, y - 160, 460, 170, 28)
                    c.set_source_rgba(0, 0, 0, 0.55)
                    c.fill()
                    text(c, str(k + 1), x - 190, y - 130, 40, (1, 1, 1), alpha=0.7)
                    text(c, l1, x, y - 112, fit(c, l1, 64, 420) * s, YELLOW, stroke=8)
                    text(c, l2, x, y - 45, fit(c, l2, 70, 420) * s, stroke=8)
                    if k == cur and bb < 1.2:
                        rr = random.Random(k)
                        for _ in range(40):
                            ang = rr.uniform(0, 2 * math.pi)
                            sp = rr.uniform(200, 600)
                            px = x + math.cos(ang) * sp * bb
                            py = y + math.sin(ang) * sp * bb + 600 * bb * bb
                            c.set_source_rgba(*hex2rgb(rr.choice(SHAPE_COLS)), 1 - bb / 1.2)
                            c.rectangle(px, py, 12, 7)
                            c.fill()
                else:
                    shake = math.sin(t * 40) * 0.08 if k == cur else 0
                    c.save()
                    c.translate(x, y)
                    c.rotate(shake)
                    gift_box(c, 0, 0, 0.9, box, rib, num=k + 1)
                    c.restore()
            return
        a = t - HOOK - PICK - OPEN * 4
        s = ease_out_back(a / 0.4)
        text(c, "WHAT DID", W / 2, 560, 130 * s, stroke=14)
        text(c, "YOU GET?", W / 2, 700, 130 * s, YELLOW, stroke=14)
        if a > 0.5:
            end_actions(c, a - 0.5, 900, [("comment", "Comment what you got"),
                                          ("share", "Make a friend pick one"),
                                          ("follow", "Follow for Part 2")])

    total = render_frames(out, total, draw)
    mx = Mixer(total + 1)
    music_bed(mx, 0, total, bpm=118, prog=(48, 53, 55, 48), minor=False, vol=0.6)
    mx.add(0, whoosh(0.7), 0.4)
    for k in range(5):
        mx.add(HOOK + k, tick(), 0.5)
    for k in range(4):
        t0 = HOOK + PICK + k * OPEN
        mx.add(t0, noise_burst(0.4, 10, seed=k), 0.2)
        mx.add(t0 + 0.5, whoosh(0.3, seed=k), 0.4)
        sting = [[72, 76, 79, 84], [74, 78, 81, 86], [60, 59, 58], [72, 77, 81, 84]][k]
        for j, n in enumerate(sting):
            mx.add(t0 + 0.55 + j * 0.08, pluck(midi(n), 0.8), 0.5)
    finish(out, mx, total)


NAMES = {"afterimage": afterimage, "stroop": stroop, "numbers": numbers, "memory": memory,
         "mindread": mindread, "wyr": wyr, "gifts": gifts}

if __name__ == "__main__":
    NAMES[sys.argv[1]](sys.argv[2])
