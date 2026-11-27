"""Batch 3 liquid videos: Will it overflow? / Liquid Plinko / Which cup fills first?

usage: python3 liquid_videos.py <overflow|plinko|cups> <out.mp4> [--preview]
"""
import math
import sys

import cairo
import numpy as np

from common import (W, H, VideoWriter, Mixer, mux, text, rounded_rect, hex2rgb,
                    ease_out_back, ease_out, pluck, bell, kick, tick, whoosh, midi)
from cta import pop, cta_pill, end_actions
from fluid import Fluid, draw_liquid, draw_walls
from bed import music_bed, pour_sound, splash, riser, boom, bloop

FPS = 30
SUB = 5
DT = 1 / (FPS * SUB)
YELLOW = hex2rgb("#ffd23b")


def hsv(h, s, v):
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    return [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]


def bg(c, top=(0.10, 0.08, 0.20), bottom=(0.02, 0.02, 0.05)):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bottom)
    c.set_source(g)
    c.paint()


def draw_tap(c, x, y, on):
    rounded_rect(c, x - 150, y - 70, 190, 46, 14)
    c.set_source_rgb(0.75, 0.78, 0.85)
    c.fill()
    rounded_rect(c, x - 26, y - 70, 52, 70, 10)
    c.set_source_rgb(0.85, 0.88, 0.95)
    c.fill()
    c.set_source_rgb(0.3, 0.9, 0.5) if on else c.set_source_rgb(0.9, 0.3, 0.3)
    c.arc(x - 110, y - 47, 9, 0, 2 * math.pi)
    c.fill()


def glass_fill(c, pts, alpha=0.07):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    c.set_source_rgba(0.8, 0.9, 1.0, alpha)
    c.fill()


# ======================================================================
class Overflow:
    """Pour until almost full, then drop a ball in. Does it overflow?"""
    name = "overflow"
    N = 2380
    RATE = 12
    HOOK = 1.2

    def __init__(self):
        fl = Fluid()
        self.glass = [(360, 1000), (372, 1480), (708, 1480), (720, 1000)]
        fl.add_poly(self.glass, r=10)
        self.fl = fl
        self.rng = np.random.default_rng(0)
        self.emitted = 0
        self.pour_end = None
        self.ball_r = 112
        self.ball_y = None
        self.ball_vy = 0
        self.drop_t = None
        self.splash_t = None
        self.end_t = None
        self.events = []

    def update(self, t):
        fl = self.fl
        if t >= self.HOOK and self.emitted < self.N:
            fl.emit(540, 640, 0, 500, self.RATE, spread=20, rng=self.rng,
                    color=(0.25, 0.62, 1.0))
            self.emitted += self.RATE
            if self.emitted >= self.N:
                self.pour_end = t
                self.drop_t = t + 4.2
        if self.drop_t is not None and t >= self.drop_t - 1.6 and self.ball_y is None:
            self.ball_y = 760.0
        if self.drop_t is not None and t >= self.drop_t:
            for _ in range(SUB):
                in_water = self.ball_y + self.ball_r > 1050
                g = 2600 if not in_water else 900
                self.ball_vy += g * DT
                if in_water:
                    self.ball_vy = min(self.ball_vy, 480)
                    if self.splash_t is None:
                        self.splash_t = t
                self.ball_y = min(self.ball_y + self.ball_vy * DT, 1480 - 10 - self.ball_r - 5)
                fl.circles = [(540, self.ball_y, self.ball_r)]
                fl.step(DT)
            if self.end_t is None and self.splash_t and t > self.splash_t + 3.0:
                self.end_t = t
            return
        for _ in range(SUB):
            fl.step(DT)

    def spilled(self):
        x = self.fl.x
        return int(((x[:, 0] < 350) | (x[:, 0] > 730)).sum())

    def level(self):
        x = self.fl.x
        m = (x[:, 0] > 380) & (x[:, 0] < 700) & (x[:, 1] > 900)
        if m.sum() < 30:
            return 1480
        return float(np.percentile(x[m, 1], 1.5))

    def draw(self, c, t):
        bg(c)
        glass_fill(c, self.glass)
        # rim marker
        c.set_source_rgba(1, 1, 1, 0.35)
        c.set_dash([14, 10])
        c.set_line_width(3)
        c.move_to(300, 1000)
        c.line_to(780, 1000)
        c.stroke()
        c.set_dash([])
        text(c, "RIM", 255, 1000, 32, (1, 1, 1), font="Inter", alpha=0.6)
        draw_liquid(c, self.fl)
        draw_walls(c, self.fl, alpha=0.95)
        if self.ball_y is not None:
            by = self.ball_y
            if self.drop_t and t < self.drop_t:
                by = 760 + 8 * math.sin(t * 6)
            g = cairo.RadialGradient(510, by - 35, 10, 540, by, self.ball_r)
            g.add_color_stop_rgb(0, 1, 0.6, 0.65)
            g.add_color_stop_rgb(1, 0.85, 0.1, 0.25)
            c.set_source(g)
            c.arc(540, by, self.ball_r, 0, 2 * math.pi)
            c.fill()
        pouring = self.HOOK <= t and self.pour_end is None
        draw_tap(c, 540, 620, pouring)
        # header
        s = pop(t)
        text(c, "WILL IT", W / 2, 230, 110 * s, stroke=14)
        text(c, "OVERFLOW?", W / 2, 350, 120 * s, YELLOW, stroke=14)
        # captions by phase
        if self.pour_end is None and t > self.HOOK:
            cta_pill(c, t - self.HOOK - 0.8, "comment", "Comment YES or NO now", 470, dur=4.0)
        if self.pour_end is not None and self.drop_t and t < self.drop_t:
            a = t - self.pour_end
            if a < 2.2:
                text(c, "Phew... almost full", W / 2, 500, 60 * ease_out_back(a / 0.3),
                     font="Inter", stroke=8)
            else:
                b = ease_out_back((a - 2.2) / 0.3)
                text(c, "Now drop the ball in...", W / 2, 500, 60 * b, font="Inter", stroke=8)
                n = math.ceil(self.drop_t - t)
                if n <= 3:
                    text(c, str(n), 880, 760, 130, YELLOW, stroke=14)
        if self.splash_t is not None:
            a = t - self.splash_t
            sp = self.spilled()
            if sp > 20:
                text(c, f"SPILLED: {sp} drops", W / 2, 1560, 54, (1, 0.4, 0.45), font="Inter",
                     stroke=8)
        if self.end_t is not None:
            a = t - self.end_t
            c.set_source_rgba(0, 0, 0, min(0.6, a * 1.5))
            c.paint()
            s = ease_out_back(a / 0.4)
            text(c, "IT OVERFLOWED!", W / 2, 700, 100 * s, (1, 0.35, 0.4), stroke=14)
            text(c, "Did you guess right?", W / 2, 830, 62 * s, font="Inter", stroke=8)
            if a > 0.6:
                end_actions(c, a - 0.6, 1000, [("comment", "Comment YES or NO"),
                                               ("share", "Send to someone who'd guess wrong"),
                                               ("follow", "Follow for more")])

    def done(self, t):
        return self.end_t is not None and t > self.end_t + 3.8

    def audio(self, mx, total):
        music_bed(mx, 0.0, total, bpm=92, vol=0.5, drums=False)
        mx.add(0, whoosh(0.7), 0.4)
        pe = self.pour_end
        mx.add(self.HOOK, pour_sound(pe - self.HOOK + 0.8), 0.55)
        mx.add(self.drop_t - 1.6, riser(1.6), 0.5)
        for k in range(3):
            mx.add(self.drop_t - 3 + k, tick(), 0.6)
        mx.add(self.splash_t, splash(1.4), 0.9)
        mx.add(self.splash_t, boom(), 0.6)
        mx.add(self.end_t, bell(midi(84), 1.2), 0.5)
        for j, n in enumerate([72, 76, 79]):
            mx.add(self.end_t + 0.1 + j * 0.1, pluck(midi(n), 1.0), 0.5)


# ======================================================================
class Plinko:
    """Rainbow liquid through a peg board into 5 bins: which bin gets the most?"""
    name = "plinko"
    N = 2300
    RATE = 13
    HOOK = 1.3
    BINS = [120, 288, 456, 624, 792, 960]
    FLOOR = 1400
    DIV_TOP = 1170
    LABELS = ["A", "B", "C", "D", "E"]
    POUR_X = 505

    def __init__(self):
        fl = Fluid()
        x0, x1 = self.BINS[0], self.BINS[-1]
        fl.add_wall(x0, 520, x0, self.FLOOR, 10)
        fl.add_wall(x1, 520, x1, self.FLOOR, 10)
        fl.add_wall(x0, self.FLOOR, x1, self.FLOOR, 10)
        for bx in self.BINS[1:-1]:
            fl.add_wall(bx, self.DIV_TOP, bx, self.FLOOR, 7)
        self.pegs = []
        for row in range(7):
            y = 600 + row * 76
            off = 0 if row % 2 == 0 else 48
            for k in range(10):
                x = 168 + off + k * 96
                if x < x0 + 25 or x > x1 - 25:
                    continue
                self.pegs.append((x, y))
                fl.add_wall(x, y, x, y, 12)
        self.fl = fl
        self.rng = np.random.default_rng(3)
        self.emitted = 0
        self.pour_end = None
        self.end_t = None
        self.peg_hits = []

    def update(self, t):
        if t >= self.HOOK and self.emitted < self.N:
            hue = ((t - self.HOOK) * 0.09) % 1
            self.fl.emit(self.POUR_X, 540, 0, 350, self.RATE, spread=18, rng=self.rng,
                         color=hsv(hue, 0.75, 1.0))
            self.emitted += self.RATE
            if self.emitted >= self.N:
                self.pour_end = t
        for _ in range(SUB):
            self.fl.step(DT)
        if self.pour_end and self.end_t is None and t > self.pour_end + 3.5:
            self.end_t = t

    def counts(self):
        x = self.fl.x
        res = []
        for a, b in zip(self.BINS, self.BINS[1:]):
            res.append(int(((x[:, 0] > a) & (x[:, 0] < b) & (x[:, 1] > self.DIV_TOP - 40)).sum()))
        return res

    def draw(self, c, t):
        bg(c, (0.06, 0.10, 0.18))
        for i, (a, b) in enumerate(zip(self.BINS, self.BINS[1:])):
            c.rectangle(a, self.DIV_TOP, b - a, self.FLOOR - self.DIV_TOP)
            c.set_source_rgba(1, 1, 1, 0.04 if i % 2 else 0.07)
            c.fill()
        draw_liquid(c, self.fl)
        for (x, y) in self.pegs:
            g = cairo.RadialGradient(x - 4, y - 4, 1, x, y, 13)
            g.add_color_stop_rgb(0, 1, 1, 1)
            g.add_color_stop_rgb(1, 0.6, 0.65, 0.8)
            c.set_source(g)
            c.arc(x, y, 12, 0, 2 * math.pi)
            c.fill()
        c.set_source_rgba(0.85, 0.88, 1, 0.95)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for x1, y1, x2, y2, r in self.fl.segs:
            if x1 == x2 and y1 == y2:
                continue
            c.set_line_width(2 * r)
            c.move_to(x1, y1)
            c.line_to(x2, y2)
            c.stroke()
        draw_tap(c, self.POUR_X, 520, self.HOOK <= t and self.pour_end is None)
        # counts + labels
        cnt = self.counts()
        tot = max(1, sum(cnt))
        lead = int(np.argmax(cnt)) if sum(cnt) > 50 else -1
        for i, (a, b) in enumerate(zip(self.BINS, self.BINS[1:])):
            cx = (a + b) / 2
            col = YELLOW if i == lead else (1, 1, 1)
            text(c, self.LABELS[i], cx, self.FLOOR + 55, 56, col, stroke=8)
            if sum(cnt) > 50:
                text(c, f"{round(100 * cnt[i] / tot)}%", cx, self.DIV_TOP - 30, 38, col,
                     font="Inter", stroke=7)
        s = pop(t)
        text(c, "WHICH BIN GETS", W / 2, 200, 90 * s, stroke=12)
        text(c, "THE MOST?", W / 2, 310, 110 * s, YELLOW, stroke=14)
        if self.pour_end is None:
            cta_pill(c, t - 2.0, "comment", "Comment A, B, C, D or E", 1545, dur=4.0)
            cta_pill(c, t - 9.5, "like", "Double-tap if you're winning", 1545, dur=3.5)
        if self.end_t is not None:
            a = t - self.end_t
            win = int(np.argmax(cnt))
            c.set_source_rgba(0, 0, 0, min(0.6, a * 1.5))
            c.paint()
            s = ease_out_back(a / 0.4)
            text(c, f"BIN {self.LABELS[win]}", W / 2, 700, 150 * s, YELLOW, stroke=16)
            text(c, "WINS!", W / 2, 840, 110 * s, stroke=14)
            text(c, f"{round(100 * cnt[win] / tot)}% of the liquid", W / 2, 950, 54 * s,
                 font="Inter", stroke=8)
            if a > 0.6:
                end_actions(c, a - 0.6, 1100, [("comment", "Did you call it?"),
                                               ("save", "Save & rewatch"),
                                               ("follow", "Follow for Part 2")])

    def done(self, t):
        return self.end_t is not None and t > self.end_t + 3.8

    def audio(self, mx, total):
        music_bed(mx, self.HOOK, total, bpm=104, vol=0.6)
        mx.add(0, whoosh(0.7), 0.4)
        mx.add(self.HOOK, pour_sound(self.pour_end - self.HOOK + 0.8, seed=3), 0.4)
        rng = np.random.default_rng(1)
        tt = self.HOOK + 0.6
        notes = [72, 74, 76, 79, 81, 84]
        while tt < self.pour_end + 1.5:
            mx.add(tt, bloop(midi(notes[rng.integers(len(notes))]) / 2, 0.1), 0.25)
            tt += rng.uniform(0.09, 0.22)
        for j, n in enumerate([72, 76, 79, 84]):
            mx.add(self.end_t + j * 0.1, pluck(midi(n), 1.2), 0.55)


# ======================================================================
class Cups:
    """Liquid splits over a wedge into two tanks with drains and an overflow lip.
    Which of the three cups fills first?"""
    name = "cups"
    N = 3400
    RATE = 9
    HOOK = 1.5
    CUPS = [(110, 330), (430, 650), (750, 970)]
    CUP_TOP, CUP_BOT = 1150, 1420
    FILL = 0.90

    def __init__(self):
        fl = Fluid()
        # splitter wedge (also the two ramps)
        fl.add_wall(540, 600, 280, 720, 9)
        fl.add_wall(540, 600, 800, 720, 9)
        # left tank: drain hole in the floor
        fl.add_wall(150, 780, 150, 980, 9)
        fl.add_wall(150, 980, 200, 980, 9)
        fl.add_wall(232, 980, 410, 980, 9)
        fl.add_wall(410, 980, 410, 800, 9)
        # right tank: low left lip (overflow), drain in floor to the right
        fl.add_wall(690, 880, 690, 980, 9)
        fl.add_wall(690, 980, 842, 980, 9)
        fl.add_wall(870, 980, 940, 980, 9)
        fl.add_wall(940, 980, 940, 780, 9)
        # overflow ramp from right tank lip down-left into the middle cup
        fl.add_wall(680, 900, 560, 1060, 9)
        # cups
        for a, b in self.CUPS:
            fl.add_wall(a, self.CUP_TOP, a + 8, self.CUP_BOT, 9)
            fl.add_wall(a + 8, self.CUP_BOT, b - 8, self.CUP_BOT, 9)
            fl.add_wall(b - 8, self.CUP_BOT, b, self.CUP_TOP, 9)
        self.fl = fl
        self.rng = np.random.default_rng(7)
        self.emitted = 0
        self.winner = None
        self.win_t = None
        self.end_t = None
        self.pour_end = None
        cup_area = (self.CUP_BOT - self.CUP_TOP) * (self.CUPS[0][1] - self.CUPS[0][0] - 20)
        self.cap = cup_area / 63.0

    def counts(self):
        x = self.fl.x
        return [int(((x[:, 0] > a) & (x[:, 0] < b) & (x[:, 1] > self.CUP_TOP - 10) &
                     (x[:, 1] < self.CUP_BOT)).sum()) for a, b in self.CUPS]

    def update(self, t):
        if t >= self.HOOK and self.emitted < self.N and self.winner is None:
            self.fl.emit(560, 520, 0, 300, self.RATE, spread=18, rng=self.rng,
                         color=(0.2, 0.85, 0.75))
            self.emitted += self.RATE
        for _ in range(SUB):
            self.fl.step(DT)
        cnt = self.counts()
        if self.winner is None:
            for i, n in enumerate(cnt):
                if n >= self.cap * self.FILL:
                    self.winner = i
                    self.win_t = t
                    self.pour_end = t
        elif self.end_t is None and t > self.win_t + 1.2:
            self.end_t = t

    def draw(self, c, t):
        bg(c, (0.05, 0.12, 0.14))
        for pts in ([(150, 780), (150, 980), (410, 980), (410, 800)],
                    [(690, 880), (690, 980), (940, 980), (940, 780)]):
            glass_fill(c, pts, 0.06)
        cnt = self.counts()
        for i, (a, b) in enumerate(self.CUPS):
            glass_fill(c, [(a, self.CUP_TOP), (a + 8, self.CUP_BOT), (b - 8, self.CUP_BOT),
                           (b, self.CUP_TOP)], 0.08)
            # fill line
            fy = self.CUP_BOT - (self.CUP_BOT - self.CUP_TOP) * self.FILL
            c.set_source_rgba(1, 0.85, 0.2, 0.6)
            c.set_dash([10, 8])
            c.set_line_width(3)
            c.move_to(a + 10, fy)
            c.line_to(b - 10, fy)
            c.stroke()
            c.set_dash([])
        draw_liquid(c, self.fl)
        draw_walls(c, self.fl, alpha=0.95)
        draw_tap(c, 560, 500, self.HOOK <= t and self.pour_end is None)
        for i, (a, b) in enumerate(self.CUPS):
            cx = (a + b) / 2
            pct = min(100, round(100 * cnt[i] / (self.cap * self.FILL)))
            win = self.winner == i
            col = YELLOW if win else (1, 1, 1)
            text(c, "ABC"[i], cx, self.CUP_BOT + 60, 64, col, stroke=8)
            text(c, f"{pct}%", cx, self.CUP_TOP - 40, 40, col, font="Inter", stroke=7)
        s = pop(t)
        text(c, "WHICH CUP", W / 2, 200, 100 * s, stroke=12)
        text(c, "FILLS FIRST?", W / 2, 315, 110 * s, YELLOW, stroke=14)
        if self.winner is None:
            if t < 3.5:
                text(c, "A, B or C?", W / 2, 1570, 60 * ease_out_back((t - 0.4) / 0.4),
                     font="Inter", stroke=8)
            cta_pill(c, t - 3.5, "comment", "Lock in your answer below", 1570, dur=4.0)
            cta_pill(c, t - 11.0, "like", "Double-tap if you're right", 1570, dur=3.5)
        if self.end_t is not None:
            a = t - self.end_t
            c.set_source_rgba(0, 0, 0, min(0.6, a * 1.5))
            c.paint()
            s = ease_out_back(a / 0.4)
            text(c, f"CUP {'ABC'[self.winner]}", W / 2, 700, 150 * s, YELLOW, stroke=16)
            text(c, "FILLS FIRST!", W / 2, 840, 100 * s, stroke=14)
            if a > 0.6:
                end_actions(c, a - 0.6, 1000, [("comment", "Did you get it right?"),
                                               ("share", "Test a friend with this"),
                                               ("follow", "Follow for Part 2")])

    def done(self, t):
        return self.end_t is not None and t > self.end_t + 3.8

    def audio(self, mx, total):
        music_bed(mx, self.HOOK, total, bpm=96, prog=(50, 46, 53, 48), vol=0.55)
        mx.add(0, whoosh(0.7), 0.4)
        mx.add(self.HOOK, pour_sound(self.win_t - self.HOOK + 0.6, seed=9), 0.45)
        mx.add(self.win_t, bell(midi(84), 1.4), 0.6)
        for j, n in enumerate([72, 76, 79, 84]):
            mx.add(self.end_t + j * 0.1, pluck(midi(n), 1.2), 0.55)


SCENES = {"overflow": Overflow, "plinko": Plinko, "cups": Cups}


def run(name, out, preview=False, max_t=80):
    sc = SCENES[name]()
    vw = None if preview else VideoWriter(out + ".video.mp4", FPS)
    f = 0
    snaps = []
    while True:
        t = f / FPS
        sc.update(t)
        if vw:
            c = vw.ctx()
            sc.draw(c, t)
            vw.write()
        elif f % (FPS * 3) == 0 or sc.done(t):
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            sc.draw(cairo.Context(surf), t)
            p = f"{out}_{f:04d}.png"
            surf.write_to_png(p)
            snaps.append(p)
        f += 1
        if sc.done(t) or t > max_t:
            break
    total = f / FPS
    print(name, "duration", round(total, 2), "particles", len(sc.fl.x),
          "extra", getattr(sc, "winner", None), sc.counts() if hasattr(sc, "counts") else "")
    if vw:
        vw.close()
        mx = Mixer(total + 2)
        sc.audio(mx, total)
        mx.save(out + ".wav", total)
        mux(out + ".video.mp4", out + ".wav", out)
    return snaps


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], preview="--preview" in sys.argv)
