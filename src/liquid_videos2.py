"""Batch 5: ten more liquid-simulation videos.

usage: python3 liquid_videos2.py <scene> <out.mp4> [--preview]
"""
import math
import sys

import cairo
import numpy as np

from common import (W, H, VideoWriter, Mixer, mux, text, text_width, rounded_rect, hex2rgb,
                    ease_out_back, ease_out, pluck, bell, kick, tick, whoosh, midi)
from cta import pop, cta_pill, end_actions
from fluid import Fluid, draw_liquid
from bed import music_bed, pour_sound, splash, riser, boom, bloop

FPS = 30
SUB = 5
DT = 1 / (FPS * SUB)
YELLOW = hex2rgb("#ffd23b")
WHITE = (1, 1, 1)
BLUE, YEL, RED, GREEN = (0.15, 0.45, 1.0), (1.0, 0.82, 0.08), (0.95, 0.15, 0.2), (0.15, 0.85, 0.35)
PURPLE, CYAN, PINK = (0.65, 0.3, 1.0), (0.2, 0.85, 0.9), (1.0, 0.35, 0.65)


def hsv(h, s, v):
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    return [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]


def lattice(x0, y0, x1, y1, sp=10.0, jitter=0.6, seed=0):
    rng = np.random.default_rng(seed)
    xs, ys = np.meshgrid(np.arange(x0, x1, sp), np.arange(y0, y1, sp * 0.95))
    xs = xs + (np.arange(xs.shape[0])[:, None] % 2) * sp / 2
    p = np.column_stack([xs.ravel(), ys.ravel()])
    p = p[p[:, 0] < x1]
    return p + rng.uniform(-jitter, jitter, p.shape)


def in_poly(p, poly):
    poly = np.asarray(poly, float)
    x, y = p[:, 0], p[:, 1]
    inside = np.zeros(len(p), bool)
    for (x1, y1), (x2, y2) in zip(poly, np.roll(poly, -1, axis=0)):
        cond = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1)
        inside ^= cond
    return inside


def fill_poly(poly, n, sp=10.0, seed=0, margin=12):
    xs = [a for a, _ in poly]
    ys = [b for _, b in poly]
    p = lattice(min(xs), min(ys), max(xs), max(ys), sp, seed=seed)
    p = p[in_poly(p, poly)]
    # keep away from the walls a little: shrink toward centroid test
    c = np.mean(poly, axis=0)
    p = p[in_poly(c + (p - c) * (1 + margin / 200), poly)]
    p = p[np.argsort(-p[:, 1])][:n]  # fill from the bottom
    return p


def draw_tap(c, x, y, on):
    rounded_rect(c, x - 26, y - 70, 52, 70, 10)
    c.set_source_rgb(0.85, 0.88, 0.95)
    c.fill()
    rounded_rect(c, x - 70, y - 92, 140, 32, 12)
    c.set_source_rgb(0.72, 0.75, 0.84)
    c.fill()
    (c.set_source_rgb(0.3, 0.9, 0.5) if on else c.set_source_rgb(0.9, 0.3, 0.3))
    c.arc(x + 44, y - 76, 8, 0, 2 * math.pi)
    c.fill()


def poly_fill(c, pts, alpha=0.07, rgb=(0.8, 0.9, 1.0)):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    c.set_source_rgba(*rgb, alpha)
    c.fill()


# =====================================================================
class Scene:
    title = ("", "")
    bg_top = (0.10, 0.08, 0.20)
    HOOK = 1.4
    END_HOLD = 3.8
    end_items = []
    cta_list = []          # (t0, kind, label, y, dur)
    music = dict(bpm=100)

    def __init__(self):
        self.fl = Fluid()
        self.taps = []     # dict(x, y, vy, rate, color, t0, n, spread, emitted, end, tag)
        self.events = []   # (t, kind)
        self.glass = []    # polygons to tint
        self.result = None  # (big, small)
        self.result_t = None
        self.end_t = None
        self.rng = np.random.default_rng(1)
        self.build()

    # --- hooks for subclasses
    def build(self):
        pass

    def logic(self, t):
        pass

    def overlay(self, c, t):
        pass

    def decide(self, t):
        """Return (big, small) when the outcome is known."""
        return None

    # --- helpers
    def tap(self, x, y, color, t0, n, rate=10, vy=400, spread=18, tag=0, show=True):
        self.taps.append(dict(x=x, y=y, color=color, t0=t0, n=n, rate=rate, vy=vy,
                              spread=spread, emitted=0, end=None, tag=tag, show=show))

    def open_gate(self, idx, t):
        for i in (idx if isinstance(idx, (list, tuple)) else [idx]):
            self.fl.remove_wall(i)
        self.events.append((t, "gate"))

    def wall(self, x1, y1, x2, y2, r=9):
        self.fl.add_wall(x1, y1, x2, y2, r)
        return len(self.fl.segs) - 1

    def poly(self, pts, r=9):
        for a, b in zip(pts, pts[1:]):
            self.wall(*a, *b, r=r)

    def settle(self, steps=150):
        steps = max(steps, 360)
        for k in range(steps):
            self.fl.step(DT)
            self.fl.v *= 0.9 if k < steps - 60 else 0.97

    def count(self, x0, x1, y0, y1, tag=None):
        x = self.fl.x
        m = (x[:, 0] > x0) & (x[:, 0] < x1) & (x[:, 1] > y0) & (x[:, 1] < y1)
        if tag is not None:
            m &= self.fl.tag == tag
        return int(m.sum())

    # --- per frame
    def update(self, t):
        for tp in self.taps:
            if t >= tp["t0"] and tp["emitted"] < tp["n"] and self.result is None:
                self.fl.emit(tp["x"], tp["y"] + 14, 0, tp["vy"], tp["rate"], spread=tp["spread"],
                             rng=self.rng, color=tp["color"], tag=tp["tag"])
                tp["emitted"] += tp["rate"]
                if tp["emitted"] >= tp["n"]:
                    tp["end"] = t
        self.logic(t)
        for _ in range(SUB):
            self.substep(t)
            self.fl.step(DT)
        if self.result is None and t > self.HOOK:
            r = self.decide(t)
            if r:
                self.result = r
                self.result_t = t
                for tp in self.taps:
                    if tp["end"] is None and tp["t0"] <= t:
                        tp["end"] = t
                self.end_t = t + getattr(self, "RESULT_DELAY", 1.2)

    def substep(self, t):
        pass

    def done(self, t):
        return self.end_t is not None and t > self.end_t + self.END_HOLD

    def draw(self, c, t):
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, *self.bg_top)
        g.add_color_stop_rgb(1, 0.02, 0.02, 0.05)
        c.set_source(g)
        c.paint()
        for p in self.glass:
            poly_fill(c, p)
        self.underlay(c, t)
        draw_liquid(c, self.fl)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for x1, y1, x2, y2, r in self.fl.segs:
            if x1 < -1000:
                continue
            if x1 == x2 and y1 == y2:
                gg = cairo.RadialGradient(x1 - 4, y1 - 4, 1, x1, y1, r + 1)
                gg.add_color_stop_rgb(0, 1, 1, 1)
                gg.add_color_stop_rgb(1, 0.6, 0.65, 0.8)
                c.set_source(gg)
                c.arc(x1, y1, r, 0, 2 * math.pi)
                c.fill()
                continue
            c.set_source_rgba(0.88, 0.9, 1.0, 0.95)
            c.set_line_width(2 * r)
            c.move_to(x1, y1)
            c.line_to(x2, y2)
            c.stroke()
        for tp in self.taps:
            if tp["show"]:
                on = tp["t0"] <= t and (tp["end"] is None or t < tp["end"])
                draw_tap(c, tp["x"], tp["y"], on)
        self.overlay(c, t)
        s = pop(t)
        l1, l2 = self.title
        size1 = min(96, 96 * 980 / text_width(c, l1, 96))
        size2 = min(110, 110 * 980 / text_width(c, l2, 110))
        text(c, l1, W / 2, 195, size1 * s, stroke=12)
        text(c, l2, W / 2, 305, size2 * s, YELLOW, stroke=14)
        if self.result is None:
            for (t0, kind, label, y, dur) in self.cta_list:
                cta_pill(c, t - t0, kind, label, y, dur=dur)
        if self.end_t is not None and t >= self.end_t:
            a = t - self.end_t
            c.set_source_rgba(0, 0, 0, min(0.62, a * 1.5))
            c.paint()
            s = ease_out_back(a / 0.4)
            big, small = self.result
            text(c, big, W / 2, 720, min(140, 140 * 980 / text_width(c, big, 140)) * s, YELLOW,
                 stroke=16)
            if small:
                text(c, small, W / 2, 860, min(80, 80 * 980 / text_width(c, small, 80)) * s,
                     stroke=12)
            if a > 0.6:
                end_actions(c, a - 0.6, 1010, self.end_items)

    def underlay(self, c, t):
        pass

    def audio(self, mx, total):
        music_bed(mx, 0.0, total, vol=0.5, **self.music)
        import realsfx
        if realsfx.available():
            mx.add(0.0, realsfx.loop_to(realsfx.load("bubbles_loop"), total) * 0.10, 1.0)
        mx.add(0, whoosh(0.7), 0.4)
        for k, tp in enumerate(self.taps):
            if tp["end"] and tp["show"]:
                d = tp["end"] - tp["t0"]
                if d > 0.2:
                    mx.add(tp["t0"], pour_sound(d + 0.5, seed=k), 0.35)
        for (t0, kind) in self.events:
            if kind == "gate":
                mx.add(t0, whoosh(0.5, False), 0.45)
                mx.add(t0 + 0.1, splash(1.2, seed=3), 0.5)
            elif kind == "drop":
                mx.add(t0, riser(0.8), 0.3)
            elif kind == "splash":
                mx.add(t0, splash(1.2), 0.8)
                mx.add(t0, boom(0.8), 0.4)
        if self.result_t:
            mx.add(self.result_t, bell(midi(84), 1.4), 0.6)
            for j, n in enumerate([72, 76, 79, 84]):
                mx.add(self.end_t + j * 0.1, pluck(midi(n), 1.2), 0.55)


def std_end(q):
    return [("comment", q), ("share", "Send this to a friend"), ("follow", "Follow for Part 2")]


# =====================================================================
# 1. Which ball makes it overflow?
class BallsOverflow(Scene):
    title = ("WHICH BALL MAKES", "IT OVERFLOW?")
    end_items = std_end("Did you guess right?")
    LEVEL = 760

    def build(self):
        self.g = [(300, 980), (312, 1480), (768, 1480), (780, 980)]
        self.poly(self.g, r=16)
        self.glass = [self.g]
        self.fl.fill_points(lattice(332, self.LEVEL, 748, 1460), BLUE)
        self.settle(1100)
        self.balls = [dict(r=60, x=420, rest=1360, col="#ff8a3b"),
                      dict(r=72, x=650, rest=1350, col="#2ee86e"),
                      dict(r=95, x=540, rest=1195, col="#ff3b5c")]
        for i, b in enumerate(self.balls):
            b.update(y=760.0, vy=0.0, t_show=self.HOOK + 1.0 + i * 3.2, t_drop=self.HOOK + 2.2 + i * 3.2,
                     splashed=False)
        self.cta_list = [(self.HOOK + 0.2, "comment", "Comment 1, 2 or 3", 1590, 4.5)]
        self.current = 0

    def substep(self, t):
        circ = []
        for i, b in enumerate(self.balls):
            if t >= b["t_drop"]:
                inw = b["y"] + b["r"] > 1060
                b["vy"] += (1800 if not inw else 600) * DT
                b["vy"] = min(b["vy"], 650)
                if inw:
                    b["vy"] = min(b["vy"], 230)
                    if not b["splashed"]:
                        b["splashed"] = True
                        self.events.append((t, "splash"))
                b["y"] = min(b["y"] + b["vy"] * DT, b["rest"])
                circ.append((b["x"], b["y"], b["r"]))
                self.current = i
        self.fl.circles = circ

    def spilled(self):
        if not hasattr(self, "N0"):
            return 0
        x = self.fl.x
        n = int(((x[:, 0] < 290) | (x[:, 0] > 790) | (x[:, 1] > 1500)).sum()) + (self.N0 - len(x))
        return max(0, n - getattr(self, "base_spill", 0))

    def logic(self, t):
        if not hasattr(self, "N0") and t >= self.HOOK:
            self.N0 = len(self.fl.x)
            x = self.fl.x
            self.base_spill = int(((x[:, 0] < 290) | (x[:, 0] > 790)).sum())

    def decide(self, t):
        if self.spilled() > 40:
            return (f"BALL {self.current + 1}!", "made it overflow")
        if t > self.balls[-1]["t_drop"] + 4:
            return ("NO OVERFLOW!", "it held everything")

    def overlay(self, c, t):
        c.set_source_rgba(1, 1, 1, 0.35)
        c.set_dash([14, 10])
        c.set_line_width(3)
        c.move_to(250, 980)
        c.line_to(830, 980)
        c.stroke()
        c.set_dash([])
        text(c, "RIM", 205, 980, 32, font="Inter", alpha=0.6)
        for i, b in enumerate(self.balls):
            if t < b["t_show"]:
                continue
            y = b["y"] if t >= b["t_drop"] else 760 + 8 * math.sin(t * 6)
            x = b["x"]
            gg = cairo.RadialGradient(x - b["r"] * 0.3, y - b["r"] * 0.35, 4, x, y, b["r"])
            col = hex2rgb(b["col"])
            gg.add_color_stop_rgb(0, *[min(1, v + 0.4) for v in col])
            gg.add_color_stop_rgb(1, *[v * 0.75 for v in col])
            c.set_source(gg)
            c.arc(x, y, b["r"], 0, 2 * math.pi)
            c.fill()
            text(c, str(i + 1), x, y, b["r"] * 0.9, WHITE, stroke=6)
        sp = self.spilled()
        if sp > 40:
            text(c, f"SPILLED: {sp} drops", W / 2, 1560, 52, (1, 0.4, 0.45), font="Inter", stroke=8)


# =====================================================================
# 2. Plinko part 2: 7 bins, pour from the left
class Plinko7(Scene):
    title = ("WHERE DOES MOST", "OF IT LAND?")
    bg_top = (0.06, 0.10, 0.18)
    BINS = list(np.linspace(80, 1000, 8))
    FLOOR, DIV = 1420, 1210
    N = 2500
    RESULT_DELAY = 0.8
    end_items = std_end("Did you call it?")
    music = dict(bpm=108)

    def build(self):
        x0, x1 = self.BINS[0], self.BINS[-1]
        self.wall(x0, 470, x0, self.FLOOR, 10)
        self.wall(x1, 470, x1, self.FLOOR, 10)
        self.wall(x0, self.FLOOR, x1, self.FLOOR, 10)
        for bx in self.BINS[1:-1]:
            self.wall(bx, self.DIV, bx, self.FLOOR, 6)
        for row in range(8):
            y = 560 + row * 74
            off = 0 if row % 2 == 0 else 46
            for k in range(11):
                x = 120 + off + k * 92
                if x0 + 22 < x < x1 - 22:
                    self.wall(x, y, x, y, 11)
        self.hue0 = 0.55
        self.tap(340, 470, (0, 0, 0), self.HOOK, self.N, rate=12, vy=350)
        self.cta_list = [(2.0, "comment", "Comment A to G", 1575, 4.0),
                         (9.0, "like", "Double-tap if you're winning", 1575, 3.5)]

    def logic(self, t):
        self.taps[0]["color"] = hsv((self.hue0 + (t - self.HOOK) * 0.08) % 1, 0.75, 1.0)

    def counts(self):
        return [self.count(a, b, self.DIV - 40, 2000) for a, b in zip(self.BINS, self.BINS[1:])]

    def decide(self, t):
        tp = self.taps[0]
        if tp["end"] and t > tp["end"] + 3.2:
            cnt = self.counts()
            w = int(np.argmax(cnt))
            return (f"BIN {'ABCDEFG'[w]} WINS!", f"{round(100 * cnt[w] / max(1, sum(cnt)))}% of the liquid")

    def overlay(self, c, t):
        cnt = self.counts()
        tot = max(1, sum(cnt))
        lead = int(np.argmax(cnt)) if tot > 60 else -1
        for i, (a, b) in enumerate(zip(self.BINS, self.BINS[1:])):
            cx = (a + b) / 2
            col = YELLOW if i == lead else WHITE
            text(c, "ABCDEFG"[i], cx, self.FLOOR + 50, 50, col, stroke=8)
            if tot > 60:
                text(c, f"{round(100 * cnt[i] / tot)}%", cx, self.DIV - 28, 32, col, font="Inter",
                     stroke=6)


# =====================================================================
# 3. Which cup fills first? (part 2: one tank, three exits)
class Cups2(Scene):
    title = ("WHICH CUP", "FILLS FIRST? PT.2")
    bg_top = (0.05, 0.12, 0.14)
    CUPS = [(100, 320), (430, 650), (760, 980)]
    TOP, BOT = 1150, 1420
    end_items = std_end("Did you get it right?")

    def build(self):
        # central tank: low small hole on the left wall, big high hole on the right wall
        self.poly([(380, 560), (380, 715)])
        self.poly([(380, 742), (380, 820), (700, 820), (700, 640)])
        self.wall(700, 600, 700, 520)
        self.glass = [[(380, 560), (380, 820), (700, 820), (700, 560)]]
        self.fl.g = 1200
        # wedges between cups so nothing is lost
        self.poly([(320, self.TOP), (375, self.TOP - 70), (430, self.TOP)])
        self.poly([(650, self.TOP), (705, self.TOP - 70), (760, self.TOP)])
        for a, b in self.CUPS:
            self.poly([(a, self.TOP), (a + 8, self.BOT), (b - 8, self.BOT), (b, self.TOP)])
        self.glass += [[(a, self.TOP), (a + 8, self.BOT), (b - 8, self.BOT), (b, self.TOP)]
                       for a, b in self.CUPS]
        self.tap(540, 470, (0.95, 0.35, 0.55), self.HOOK, 4000, rate=9, vy=300)
        self.cap = (self.BOT - self.TOP) * 200 / 63 * 0.85
        self.cta_list = [(2.5, "comment", "Comment A, B or C", 1575, 4.0),
                         (10, "like", "Double-tap if you're right", 1575, 3.5)]

    def counts(self):
        return [self.count(a, b, self.TOP - 10, self.BOT) for a, b in self.CUPS]

    def decide(self, t):
        for i, n in enumerate(self.counts()):
            if n >= self.cap:
                return (f"CUP {'ABC'[i]}", "FILLS FIRST!")

    def overlay(self, c, t):
        cnt = self.counts()
        for i, (a, b) in enumerate(self.CUPS):
            cx = (a + b) / 2
            col = YELLOW if self.result and self.result[0].endswith("ABC"[i]) else WHITE
            text(c, "ABC"[i], cx, self.BOT + 55, 60, col, stroke=8)
            text(c, f"{min(100, round(100 * cnt[i] / self.cap))}%", cx, self.TOP - 35, 38, col,
                 font="Inter", stroke=7)


# =====================================================================
# 4. Colour race down four obstacle lanes
class LaneRace(Scene):
    title = ("WHICH COLOR", "REACHES THE BOTTOM?")
    bg_top = (0.08, 0.06, 0.14)
    LANES = [70, 290, 510, 730, 950]
    COLS = [RED, BLUE, GREEN, YEL]
    NAMES = ["RED", "BLUE", "GREEN", "YELLOW"]
    GOAL = 1330
    end_items = std_end("Comment your color")
    music = dict(bpm=120)

    def build(self):
        L = self.LANES
        for x in L:
            self.wall(x, 470, x, 1470, 8)
        self.wall(L[0], 1470, L[-1], 1470, 8)
        self.gates = []
        designs = [
            [("L", 760, 70), ("R", 900, 70), ("L", 1040, 70), ("R", 1180, 60)],
            [("L", 740, 25), ("R", 830, 25), ("L", 920, 25), ("R", 1010, 25), ("L", 1100, 25), ("R", 1190, 25)],
            [("R", 780, 45), ("L", 940, 45), ("P", 1060, 0), ("R", 1160, 45)],
            [("L", 800, 12), ("R", 1000, 12), ("L", 1180, 30)],
        ]
        for k, (a, b) in enumerate(zip(L, L[1:])):
            self.fl.fill_points(lattice(a + 14, 500, b - 14, 655, seed=k), self.COLS[k], tag=k)
            self.gates.append(self.wall(a, 665, b, 665, 8))
            for side, y, dy in designs[k]:
                if side == "L":
                    self.wall(a, y, a + 150, y + dy, 8)
                elif side == "R":
                    self.wall(b, y, b - 150, y + dy, 8)
                else:
                    self.wall((a + b) / 2, y, (a + b) / 2, y, 18)
        self.settle(120)
        self.n_each = [int((self.fl.tag == k).sum()) for k in range(4)]
        self.fl.g = 950
        self.opened = False
        self.HOOK = 3.2
        self.cta_list = [(0.8, "comment", "Pick a color NOW", 1670, 2.4)]

    def logic(self, t):
        if not self.opened and t >= self.HOOK:
            self.opened = True
            self.open_gate(self.gates, t)

    def counts(self):
        return [self.count(a, b, self.GOAL, 2000, tag=k)
                for k, (a, b) in enumerate(zip(self.LANES, self.LANES[1:]))]

    def decide(self, t):
        for k, n in enumerate(self.counts()):
            if n >= 0.5 * self.n_each[k]:
                return (f"{self.NAMES[k]} WINS!", "first to fill the finish line")

    def underlay(self, c, t):
        for k, (a, b) in enumerate(zip(self.LANES, self.LANES[1:])):
            c.set_source_rgba(1, 1, 1, 0.08)
            for i in range(0, int(b - a), 30):
                c.rectangle(a + i, self.GOAL - 6, 15, 12)
            c.fill()

    def overlay(self, c, t):
        cnt = self.counts()
        for k, (a, b) in enumerate(zip(self.LANES, self.LANES[1:])):
            cx = (a + b) / 2
            text(c, self.NAMES[k], cx, 1520, 36, self.COLS[k], stroke=6)
            pct = min(100, round(100 * cnt[k] / (0.5 * self.n_each[k])))
            text(c, f"{pct}%", cx, 1575, 34, WHITE, font="Inter", stroke=6)
        if t < self.HOOK and t > 0.6:
            n = math.ceil(self.HOOK - t)
            text(c, str(n), W / 2, 420, 90, WHITE, stroke=12)


# =====================================================================
# 5. Guess the final colour (subtractive paint mixing)
class ColorMix(Scene):
    title = ("GUESS THE", "FINAL COLOR")
    bg_top = (0.12, 0.10, 0.12)
    end_items = [("comment", "What color did you guess?"), ("save", "Save & rewatch"),
                 ("follow", "Follow for Part 2")]
    music = dict(bpm=92, drums=False)
    RESULT_DELAY = 0.3

    def build(self):
        self.fl.mix = 0.0035
        g = [(320, 860), (334, 1480), (746, 1480), (760, 860)]
        self.poly(g, r=10)
        self.glass = [g]
        self.tap(420, 520, (0.08, 0.32, 0.98), self.HOOK, 1150, rate=7, vy=350, spread=14)
        self.tap(660, 520, (1.0, 0.86, 0.05), self.HOOK, 1150, rate=7, vy=350, spread=14)
        self.t_red = self.HOOK + 1150 / 7 / FPS + 2.5
        self.tap(540, 520, (0.95, 0.10, 0.12), self.t_red, 650, rate=8, vy=350, spread=14)
        self.cta_list = [(2.0, "comment", "Comment your guess NOW", 1580, 4.0)]

    def decide(self, t):
        tp = self.taps[2]
        if tp["end"] and t > tp["end"] + 3.0:
            return ("MUDDY BROWN!", "blue + yellow + red")

    def overlay(self, c, t):
        if self.HOOK + 1150 / 7 / FPS + 0.3 < t < self.t_red - 0.8:
            text(c, "blue + yellow = ?", W / 2, 1580, 60, WHITE, font="Inter", stroke=8)
        if self.t_red - 0.8 < t < self.t_red + 2.0:
            text(c, "now add RED...", W / 2, 1580, 64, (1, 0.4, 0.4), font="Inter", stroke=8)
        if self.result:
            x = self.fl.x
            m = (x[:, 1] > 900) & (x[:, 0] > 330) & (x[:, 0] < 750)
            col = tuple(self.fl.col[m].mean(0)) if m.any() else (0.5, 0.4, 0.3)
            rounded_rect(c, W / 2 - 110, 1530, 220, 90, 24)
            c.set_source_rgb(*col)
            c.fill()


# =====================================================================
# 6. Liquid hourglass: how long until it empties?
class Hourglass(Scene):
    title = ("HOW LONG UNTIL", "IT EMPTIES?")
    bg_top = (0.14, 0.06, 0.16)
    END_HOLD = 4.0
    RESULT_DELAY = 0.6
    music = dict(bpm=84, drums=False)

    def build(self):
        L = [(330, 500), (330, 700), (518, 930), (518, 960), (330, 1190), (330, 1430)]
        R = [(750, 500), (750, 700), (562, 930), (562, 960), (750, 1190), (750, 1430)]
        self.poly(L, r=8)
        self.poly(R, r=8)
        self.wall(330, 1430, 750, 1430, 8)
        self.wall(330, 500, 750, 500, 8)
        self.gate = self.wall(518, 945, 562, 945, 8)
        top = [(345, 515), (345, 700), (520, 925), (560, 925), (735, 700), (735, 515)]
        self.glass = [L + R[::-1]]
        self.fl.fill_points(fill_poly(top, 1500), PINK)
        self.settle(150)
        self.N = len(self.fl.x)
        self.fl.g = 700
        self.HOOK = 3.0
        self.opened = False
        self.cta_list = [(0.5, "comment", "Comment your guess in seconds", 1600, 2.5)]
        self.end_items = [("comment", "How close was your guess?"), ("share", "Send to a friend"),
                          ("follow", "Follow for Part 2")]

    def logic(self, t):
        if not self.opened and t >= self.HOOK:
            self.opened = True
            self.open_gate(self.gate, t)

    def decide(self, t):
        left = self.count(0, W, 0, 935)
        if left <= 0.01 * self.N:
            self.secs = t - self.HOOK
            return (f"{self.secs:.1f} SECONDS", "Did you guess it?")

    def overlay(self, c, t):
        if t >= self.HOOK:
            el = (self.result_t if self.result else t) - self.HOOK
            text(c, f"{el:05.2f}s", W / 2, 1540, 90, YELLOW, stroke=12)
        else:
            text(c, "Guess before it starts!", W / 2, 1540, 56, WHITE, font="Inter", stroke=8)

    def audio(self, mx, total):
        super().audio(mx, total)
        k = 1
        while self.HOOK + k < (self.result_t or total):
            mx.add(self.HOOK + k, tick(), 0.45)
            k += 1
        mx.add(self.HOOK, pour_sound((self.result_t or total) - self.HOOK, seed=2), 0.3)


# =====================================================================
# 7. Which glass holds more?
class WhichMore(Scene):
    title = ("WHICH GLASS", "HOLDS MORE?")
    bg_top = (0.05, 0.08, 0.18)
    end_items = [("comment", "Did you say A or B?"), ("share", "Test a friend"),
                 ("follow", "Follow for Part 2")]

    def build(self):
        N = 750
        A = [(170, 470), (170, 1010)]
        self.poly([(170, 430), (170, 1010)])
        self.poly([(330, 1010), (330, 430)])
        self.gA = self.wall(170, 1010, 330, 1010)
        self.poly([(560, 800), (560, 1010)])
        self.poly([(960, 1010), (960, 800)])
        self.gB = self.wall(560, 1010, 960, 1010)
        self.wall(560, 1010, 670, 1110)
        self.wall(960, 1010, 850, 1110)
        self.cyl = [(160, 340), (670, 850)]
        for a, b in self.cyl:
            self.poly([(a, 1120), (a, 1480), (b, 1480), (b, 1120)])
        self.glass = [[(170, 430), (170, 1010), (330, 1010), (330, 430)],
                      [(560, 800), (560, 1010), (960, 1010), (960, 800)]] + \
                     [[(a, 1120), (a, 1480), (b, 1480), (b, 1120)] for a, b in self.cyl]
        pa = lattice(182, 300, 318, 1000)
        pa = pa[np.argsort(-pa[:, 1])][:N]
        pb = lattice(572, 600, 948, 1000)
        pb = pb[np.argsort(-pb[:, 1])][:N]
        self.fl.fill_points(pa, CYAN, tag=0)
        self.fl.fill_points(pb, PURPLE, tag=1)
        self.settle(150)
        self.fl.g = 900
        self.HOOK = 4.0
        self.opened = False
        self.cta_list = [(0.8, "comment", "Comment A or B", 1590, 3.0)]

    def logic(self, t):
        if not self.opened and t >= self.HOOK:
            self.opened = True
            self.open_gate([self.gA, self.gB], t)

    def levels(self):
        out = []
        for k, (a, b) in enumerate(self.cyl):
            x = self.fl.x
            m = (x[:, 0] > a) & (x[:, 0] < b) & (x[:, 1] > 1120)
            out.append(float(np.percentile(x[m, 1], 2)) if m.sum() > 30 else 1480)
        return out

    def decide(self, t):
        if self.opened and t > self.HOOK + 4.5:
            na = self.count(160, 340, 1110, 1490)
            nb = self.count(670, 850, 1110, 1490)
            if abs(na - nb) <= 0.08 * max(na, nb):
                return ("THE SAME!", "exactly the same amount")
            return ("A HAD MORE!" if na > nb else "B HAD MORE!", "")

    def overlay(self, c, t):
        text(c, "A", 250, 390, 70, WHITE, stroke=8)
        text(c, "B", 760, 760, 70, WHITE, stroke=8)
        for (a, b) in self.cyl:
            for k in range(1, 7):
                y = 1480 - k * 55
                c.set_source_rgba(1, 1, 1, 0.5)
                c.set_line_width(3)
                c.move_to(b - 30, y)
                c.line_to(b - 8, y)
                c.stroke()
        if self.opened:
            la, lb = self.levels()
            if la < 1470 and lb < 1470:
                c.set_source_rgba(1, 0.85, 0.2, 0.8)
                c.set_dash([12, 8])
                c.set_line_width(4)
                y = (la + lb) / 2
                c.move_to(140, y)
                c.line_to(870, y)
                c.stroke()
                c.set_dash([])


# =====================================================================
# 8. Dam break: which house floods first?
class DamBreak(Scene):
    title = ("WHICH HOUSE", "FLOODS FIRST?")
    bg_top = (0.05, 0.10, 0.16)
    end_items = std_end("Did you pick the right house?")

    def build(self):
        self.poly([(60, 620), (60, 1440), (1020, 1440), (1020, 1060)])
        self.gate = self.wall(370, 620, 370, 1440)
        # hill for house 1
        self.poly([(420, 1440), (450, 1200), (600, 1200), (630, 1440)])
        # low wall then platform for house 2
        self.wall(680, 1440, 680, 1350)
        self.wall(700, 1385, 830, 1385)
        # house 3 on ground far right
        self.houses = [(465, 585, 1200), (705, 825, 1385), (880, 1000, 1440)]
        self.fl.fill_points(lattice(74, 690, 356, 1428), BLUE)
        self.settle(150)
        self.HOOK = 3.0
        self.opened = False
        self.flooded = None
        self.cta_list = [(0.5, "comment", "Comment 1, 2 or 3", 1590, 2.5)]

    def logic(self, t):
        if not self.opened and t >= self.HOOK:
            self.opened = True
            self.open_gate(self.gate, t)

    def hcount(self, i):
        a, b, base = self.houses[i]
        return self.count(a, b, base - 95, base)

    def decide(self, t):
        for i in range(3):
            if self.hcount(i) > 60:
                return (f"HOUSE {i + 1}", "FLOODED FIRST!")
        if t > self.HOOK + 12:
            return ("ALL SAFE!", "nobody flooded")

    def draw_house(self, c, a, b, base, num, wet):
        w = b - a
        c.set_source_rgb(*(hex2rgb("#e8d9b5") if not wet else hex2rgb("#7aa6d6")))
        c.rectangle(a + 8, base - 90, w - 16, 82)
        c.fill()
        c.set_source_rgb(*hex2rgb("#c0392b"))
        c.move_to(a, base - 88)
        c.line_to((a + b) / 2, base - 150)
        c.line_to(b, base - 88)
        c.close_path()
        c.fill()
        c.set_source_rgb(*hex2rgb("#5a3a22"))
        c.rectangle((a + b) / 2 - 14, base - 52, 28, 44)
        c.fill()
        text(c, str(num), (a + b) / 2, base - 205, 60, YELLOW if wet else WHITE, stroke=8)

    def underlay(self, c, t):
        for i, (a, b, base) in enumerate(self.houses):
            self.draw_house(c, a, b, base, i + 1, self.result is not None and self.result[0].endswith(str(i + 1)))
        poly_fill(c, [(420, 1440), (450, 1200), (600, 1200), (630, 1440)], 0.5, (0.35, 0.28, 0.2))
        c.rectangle(700, 1385, 130, 55)
        c.set_source_rgba(0.35, 0.28, 0.2, 0.5)
        c.fill()

    def overlay(self, c, t):
        if t < self.HOOK:
            text(c, "DAM", 215, 700, 56, WHITE, stroke=8)


# =====================================================================
# 9. Funnel race: which empties first?
class FunnelRace(Scene):
    title = ("WHICH FUNNEL", "EMPTIES FIRST?")
    bg_top = (0.10, 0.06, 0.08)
    end_items = std_end("Did you guess it?")
    NECK = 1000

    def build(self):
        shapes = [
            [(70, 560), (182, 1000)], [(330, 560), (218, 1000)],
            [(420, 470), (420, 860), (522, 1000)], [(660, 470), (660, 860), (558, 1000)],
            [(740, 800), (862, 1000)], [(1010, 800), (898, 1000)],
        ]
        for s in shapes:
            self.poly(s)
        polys = [[(80, 560), (186, 990), (214, 990), (320, 560)],
                 [(430, 470), (430, 860), (526, 990), (554, 990), (650, 860), (650, 470)],
                 [(752, 800), (866, 990), (894, 990), (998, 800)]]
        self.glass = [[(70, 560), (182, 1000), (218, 1000), (330, 560)],
                      [(420, 470), (420, 860), (522, 1000), (558, 1000), (660, 860), (660, 470)],
                      [(740, 800), (862, 1000), (898, 1000), (1010, 800)]]
        self.gates = [self.wall(182, 1000, 218, 1000), self.wall(522, 1000, 558, 1000),
                      self.wall(862, 1000, 898, 1000)]
        self.necks = [(150, 250), (490, 590), (830, 930)]
        for k, (p, col) in enumerate(zip(polys, [RED, GREEN, BLUE])):
            self.fl.fill_points(fill_poly(p, 650, seed=k), col, tag=k)
        # beakers below
        for a, b in [(90, 310), (430, 650), (770, 990)]:
            self.poly([(a, 1170), (a, 1470), (b, 1470), (b, 1170)])
        self.settle(150)
        self.n_each = [int((self.fl.tag == k).sum()) for k in range(3)]
        self.fl.g = 650
        self.HOOK = 3.0
        self.opened = False
        self.cta_list = [(0.5, "comment", "Comment 1, 2 or 3", 1590, 2.5)]

    def logic(self, t):
        if not self.opened and t >= self.HOOK:
            self.opened = True
            self.open_gate(self.gates, t)

    def remaining(self, k):
        return self.count(0, W, 0, self.NECK - 5, tag=k)

    def decide(self, t):
        for k in range(3):
            if self.remaining(k) <= 0.015 * self.n_each[k]:
                return (f"FUNNEL {k + 1}", "EMPTIED FIRST!")

    def overlay(self, c, t):
        for k, (cx, y) in enumerate([(200, 500), (540, 420), (875, 740)]):
            text(c, str(k + 1), cx, y, 66, WHITE, stroke=8)
            rem = self.remaining(k)
            pct = round(100 * rem / self.n_each[k])
            text(c, f"{pct}% left", (self.necks[k][0] + self.necks[k][1]) / 2, 1090, 36, YELLOW,
                 font="Inter", stroke=6)


# =====================================================================
# 10. Which shape fills first?
class ShapesFill(Scene):
    title = ("WHICH SHAPE", "FILLS FIRST?")
    bg_top = (0.06, 0.12, 0.10)
    TOP, BOT = 880, 1280
    end_items = std_end("Did you guess right?")
    RESULT_DELAY = 1.0

    def build(self):
        self.shapes = [
            [(60, self.TOP), (210, self.BOT), (360, self.TOP)],
            [(420, self.TOP), (420, self.BOT), (660, self.BOT), (660, self.TOP)],
            [(835, self.TOP), (750, self.BOT), (990, self.BOT), (905, self.TOP)],
        ]
        for s in self.shapes:
            self.poly(s)
        self.glass = [s for s in self.shapes]
        self.ranges = [(60, 360), (420, 660), (750, 990)]
        for k, x in enumerate([210, 540, 870]):
            self.tap(x, 640, [GREEN, CYAN, PINK][k], self.HOOK, 99999, rate=6, vy=300, spread=10,
                     tag=k)
        self.cta_list = [(2.0, "comment", "Comment 1, 2 or 3", 1590, 4.0),
                         (8.0, "like", "Double-tap if you're right", 1590, 3.0)]

    def full(self, k):
        a, b = self.ranges[k]
        x, v = self.fl.x, self.fl.v
        m = ((x[:, 0] > a) & (x[:, 0] < b) & (x[:, 1] > self.TOP - 30) & (x[:, 1] < self.TOP + 25)
             & (self.fl.tag == k) & (np.abs(v[:, 1]) < 250))
        return int(m.sum()) > 14

    def decide(self, t):
        for k in range(3):
            if self.full(k):
                return (f"SHAPE {k + 1}", "FILLED FIRST!")

    def overlay(self, c, t):
        for k, (a, b) in enumerate(self.ranges):
            text(c, str(k + 1), (a + b) / 2, self.BOT + 70, 66, WHITE, stroke=8)


SCENES = {"balls": BallsOverflow, "plinko7": Plinko7, "cups2": Cups2, "lanes": LaneRace,
          "colormix": ColorMix, "hourglass": Hourglass, "whichmore": WhichMore,
          "dam": DamBreak, "funnels": FunnelRace, "shapes": ShapesFill}


def run(name, out, preview=False, max_t=60):
    sc = SCENES[name]()
    vw = None if preview else VideoWriter(out + ".video.mp4", FPS)
    f = 0
    while True:
        t = f / FPS
        sc.update(t)
        if vw:
            c = vw.ctx()
            sc.draw(c, t)
            vw.write()
        elif f % (FPS * 2) == 0 or sc.done(t):
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            sc.draw(cairo.Context(surf), t)
            surf.write_to_png(f"{out}_{f:04d}.png")
        f += 1
        if sc.done(t) or t > max_t:
            break
    total = f / FPS
    print(name, "duration", round(total, 2), "result", sc.result,
          "at", None if sc.result_t is None else round(sc.result_t, 1), "n", len(sc.fl.x))
    if vw:
        vw.close()
        mx = Mixer(total + 2)
        sc.audio(mx, total)
        mx.save(out + ".wav", total)
        mux(out + ".video.mp4", out + ".wav", out)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], preview="--preview" in sys.argv)
