"""Video 1: 'Which ball breaks the most rings?' - physics ring-escape race.

Four balls bounce inside nested rotating rings. Whoever slips through a ring's gap
shatters it and scores. Every wall bounce plays the next note of
'In the Hall of the Mountain King' (Grieg, 1875 - public domain).
"""
import math
import random
import sys

import numpy as np

from common import (W, H, VideoWriter, Mixer, mux, text, text_width, rounded_rect,
                    hex2rgb, ease_out_back, ease_out, pluck, bell, noise_burst,
                    kick, whoosh, midi)
from cta import pop, cta_pill, end_actions

FPS = 60
SUB = 8
DT = 1 / (FPS * SUB)
CX, CY = 540, 985
N_RINGS = 13
R0, DR = 130, 28
BALL_R = 17
GRAV = 1500
GAP_ARC = 92
MIN_SPEED, MAX_SPEED = 760, 1500
INTRO = 1.2          # seconds before balls drop
OUTRO = 4.0

BALLS = [("RED", "#ff3b5c"), ("BLUE", "#3b8bff"), ("GREEN", "#2ee86e"), ("YELLOW", "#ffd23b")]

MELODY_A = [59, 61, 62, 64, 66, 62, 66, 65, 61, 65, 64, 60, 64,
            59, 61, 62, 64, 66, 62, 66, 71, 69, 66, 62, 66, 69]
MELODY_B = [66, 68, 70, 71, 73, 70, 73, 74, 70, 74, 73, 69, 73,
            66, 68, 70, 71, 73, 70, 73, 78, 76, 73, 70, 73, 76]
MELODY = MELODY_A + MELODY_B + [n + 12 for n in MELODY_A] + [n + 12 for n in MELODY_B]


def ring_radius(k):
    return R0 + DR * k


def hsv(h, s, v):
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    return [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]


RING_COLORS = [hsv((0.55 + k * 0.045) % 1, 0.75, 1.0) for k in range(N_RINGS)]

# ---- per-video config (defaults = the original video)
TITLE = ("WHICH BALL BREAKS", "THE MOST RINGS?")
CTAS = []          # (fraction of race, kind, label)
END_ITEMS = []     # [(kind, label)] - empty -> original outro text
RACE_DUR = None


def apply_config(cfg):
    g = globals()
    for k, v in cfg.items():
        g[k] = v
    g["RING_COLORS"] = [hsv((0.55 + k * 0.045) % 1, 0.75, 1.0) for k in range(g["N_RINGS"])]


def fit(c, s, size, maxw=980):
    w = text_width(c, s, size)
    return size if w <= maxw else size * maxw / w


class Sim:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        r = self.rng
        self.pos = np.array([[CX + r.uniform(-30, 30), CY + r.uniform(-40, 10)] for _ in BALLS])
        self.vel = np.array([[r.uniform(-500, 500), r.uniform(-300, 100)] for _ in BALLS])
        self.ring_phase = [r.uniform(0, 2 * math.pi) for _ in range(N_RINGS)]
        self.ring_speed = [(1 if k % 2 == 0 else -1) * (1.1 + 0.06 * k + r.uniform(-0.2, 0.2))
                           for k in range(N_RINGS)]
        self.ring = 0                 # innermost intact ring
        self.score = [0] * len(BALLS)
        self.t = 0.0
        self.events = []              # (t, kind, data)
        self.broken_at = [None] * N_RINGS
        self.broken_by = [None] * N_RINGS
        self.done_t = None
        self.passing = [False] * len(BALLS)

    def gap_angle(self, k, t):
        return self.ring_phase[k] + self.ring_speed[k] * t

    def step(self):
        t = self.t
        if t < INTRO:
            self.t += DT
            return
        p, v = self.pos, self.vel
        v[:, 1] += GRAV * DT
        p += v * DT
        # ball-ball
        n = len(BALLS)
        for i in range(n):
            for j in range(i + 1, n):
                d = p[j] - p[i]
                dist = math.hypot(*d)
                if 0 < dist < 2 * BALL_R:
                    nrm = d / dist
                    rel = np.dot(v[i] - v[j], nrm)
                    overlap = 2 * BALL_R - dist
                    p[i] -= nrm * overlap / 2
                    p[j] += nrm * overlap / 2
                    if rel > 0:
                        v[i] -= rel * nrm
                        v[j] += rel * nrm
        if self.ring >= N_RINGS:
            # free fall off-screen after final ring: no walls
            self.t += DT
            return
        k = self.ring
        R = ring_radius(k)
        ga = self.gap_angle(k, t)
        for i in range(n):
            d = p[i] - (CX, CY)
            dist = math.hypot(*d)
            if dist < R - BALL_R - 6:
                self.passing[i] = False
            if dist + BALL_R >= R - 4:
                ang = math.atan2(d[1], d[0])
                diff = (ang - ga + math.pi) % (2 * math.pi) - math.pi
                half = (GAP_ARC / 2) / R
                in_gap = abs(diff) < half - (BALL_R * 0.55) / R
                if in_gap:
                    self.passing[i] = True
                if self.passing[i] and dist > R + 3:
                    # escaped -> break ring
                    self.broken_at[k] = t
                    self.broken_by[k] = i
                    self.score[i] += 1
                    self.events.append((t, "break", (k, i)))
                    self.ring += 1
                    self.passing = [False] * n
                    if self.ring >= N_RINGS:
                        self.done_t = t
                    break
                if self.passing[i]:
                    continue  # slipping through the gap
                nrm = d / dist
                vn = np.dot(v[i], nrm)
                if vn > 0:
                    v[i] -= 2 * vn * nrm
                    # little tangential kick so nothing settles
                    tang = np.array([-nrm[1], nrm[0]])
                    v[i] += tang * self.rng.uniform(-90, 90)
                    sp = math.hypot(*v[i])
                    if sp < MIN_SPEED:
                        v[i] *= MIN_SPEED / sp
                    elif sp > MAX_SPEED:
                        v[i] *= MAX_SPEED / sp
                    self.events.append((t, "bounce", i))
                p[i] = (CX, CY) + nrm * (R - BALL_R - 4)
        self.t += DT

    def run_headless(self, limit=90):
        while self.t < limit and self.done_t is None:
            self.step()
        return self


def evaluate(seed):
    s = Sim(seed).run_headless()
    if s.done_t is None:
        return None
    sc = sorted(s.score, reverse=True)
    if sc[0] == sc[1]:
        return None
    # lead history: was it close near the end?
    running = [0] * len(BALLS)
    lead_changes = 0
    leader = None
    tied_late = False
    for idx, (t, kind, data) in enumerate([e for e in s.events if e[1] == "break"]):
        running[data[1]] += 1
        m = max(running)
        leaders = [i for i, x in enumerate(running) if x == m]
        if len(leaders) == 1 and leaders[0] != leader:
            if leader is not None:
                lead_changes += 1
            leader = leaders[0]
        if idx >= N_RINGS - 3 and len(leaders) > 1:
            tied_late = True
    return dict(seed=seed, dur=s.done_t, margin=sc[0] - sc[1], score=s.score,
                lead_changes=lead_changes, tied_late=tied_late)


def search(n=400):
    good = []
    for seed in range(n):
        r = evaluate(seed)
        if r and 32 < r["dur"] < 52 and r["margin"] == 1 and r["tied_late"]:
            good.append(r)
    good.sort(key=lambda r: -r["lead_changes"])
    for r in good[:10]:
        print(r)
    return good


# ---------------------------------------------------------------- render
def render(seed, out_video, out_audio, out_final):
    global RACE_DUR
    RACE_DUR = Sim(seed).run_headless().done_t
    sim = Sim(seed)
    hist = []       # per-frame snapshot
    total = None
    frame = 0
    particles = []
    rnd = random.Random(seed + 99)
    trails = [[] for _ in BALLS]
    flashes = []    # (t0, color, ring k)
    popups = []     # (t0, ball idx, x, y)
    vw = VideoWriter(out_video, FPS)
    ev_ptr = 0
    while True:
        tf = frame / FPS
        while sim.t < tf:
            sim.step()
        # consume events for visuals
        while ev_ptr < len(sim.events):
            t, kind, data = sim.events[ev_ptr]
            ev_ptr += 1
            if kind == "break":
                k, bi = data
                R = ring_radius(k)
                col = RING_COLORS[k]
                for _ in range(70):
                    a = rnd.uniform(0, 2 * math.pi)
                    sp = rnd.uniform(150, 650)
                    particles.append([CX + R * math.cos(a), CY + R * math.sin(a),
                                      math.cos(a) * sp, math.sin(a) * sp - 150,
                                      t, rnd.uniform(0.6, 1.3), col, rnd.uniform(4, 10)])
                flashes.append((t, col, k))
                popups.append((t, bi, *sim.pos[bi]))
        if sim.done_t is not None and total is None:
            total = sim.done_t + OUTRO
        for i in range(len(BALLS)):
            trails[i].append(tuple(sim.pos[i]))
            trails[i] = trails[i][-14:]

        c = vw.ctx()
        draw_frame(c, sim, tf, particles, trails, flashes, popups, total)
        vw.write()
        frame += 1
        if total is not None and tf >= total:
            break
    vw.close()

    # ---- audio
    dur = frame / FPS
    mx = Mixer(dur + 1)
    note_i = 0
    last_note = -1
    mx.add(0.0, whoosh(0.9, True), 0.35)
    from common import pad
    bm = [midi(47), midi(54), midi(59), midi(62)]
    mx.add(0.0, pad(bm, INTRO + 0.8, vol=0.16), 1.0)
    mx.add(sim.done_t + 0.2, pad(bm, dur - sim.done_t - 0.2, vol=0.18), 1.0)
    mx.add(INTRO - 0.05, kick(), 0.6)
    for t, kind, data in sim.events:
        if kind == "bounce":
            if t - last_note >= 0.085:
                f = midi(MELODY[note_i % len(MELODY)])
                mx.add(t, pluck(f, 0.5), 0.55)
                mx.add(t, pluck(f / 2, 0.4, 0.5), 0.18)
                note_i += 1
                last_note = t
        elif kind == "break":
            k, bi = data
            mx.add(t, noise_burst(0.35, 14, seed=k), 0.35)
            mx.add(t, kick(), 0.5)
            base = 72 + (k % 7)
            for j, iv in enumerate([0, 4, 7, 12]):
                mx.add(t + j * 0.045, bell(midi(base + iv), 1.0), 0.28)
    # win fanfare
    wt = sim.done_t + 0.35
    for j, n in enumerate([72, 76, 79, 84]):
        mx.add(wt + j * 0.11, pluck(midi(n), 1.2), 0.6)
        mx.add(wt + j * 0.11, bell(midi(n + 12), 1.5), 0.25)
    for n in [60, 64, 67, 72]:
        mx.add(wt + 0.5, pluck(midi(n), 2.5, 0.6), 0.35)
    mx.save(out_audio, dur)
    mux(out_video, out_audio, out_final)
    print("winner", BALLS[int(np.argmax(sim.score))][0], sim.score, "dur", round(dur, 2))


def draw_bg(c):
    import cairo
    g = cairo.RadialGradient(CX, CY, 50, CX, CY, 1300)
    g.add_color_stop_rgb(0, 0.09, 0.07, 0.16)
    g.add_color_stop_rgb(1, 0.02, 0.02, 0.04)
    c.set_source(g)
    c.paint()


def draw_frame(c, sim, t, particles, trails, flashes, popups, total):
    import cairo
    draw_bg(c)
    # ---------------- rings
    for k in range(sim.ring, N_RINGS):
        R = ring_radius(k)
        ga = sim.gap_angle(k, max(t, 0))
        half = (GAP_ARC / 2) / R
        col = RING_COLORS[k]
        active = (k == sim.ring)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        if active:
            pulse = 0.5 + 0.5 * math.sin(t * 10)
            c.set_source_rgba(*col, 0.25 + 0.1 * pulse)
            c.set_line_width(22)
            c.arc(CX, CY, R, ga + half, ga - half + 2 * math.pi)
            c.stroke()
        c.set_source_rgba(*col, 1.0 if active else 0.55)
        c.set_line_width(8 if active else 6)
        c.arc(CX, CY, R, ga + half, ga - half + 2 * math.pi)
        c.stroke()
    # ---------------- ring-break flashes
    for (t0, col, k) in flashes:
        a = t - t0
        if 0 <= a < 0.45:
            R = ring_radius(k) + a * 500
            c.set_source_rgba(*col, (1 - a / 0.45) * 0.9)
            c.set_line_width(14 * (1 - a / 0.45) + 1)
            c.arc(CX, CY, R, 0, 2 * math.pi)
            c.stroke()
    # ---------------- particles
    for p in particles:
        x, y, vx, vy, t0, life, col, sz = p
        a = t - t0
        if 0 <= a < life:
            px = x + vx * a
            py = y + vy * a + 0.5 * 900 * a * a
            c.set_source_rgba(*col, 1 - a / life)
            c.rectangle(px - sz / 2, py - sz / 2, sz, sz)
            c.fill()
    # ---------------- balls
    for i, (name, hx) in enumerate(BALLS):
        col = hex2rgb(hx)
        tr = trails[i]
        for j, (x, y) in enumerate(tr[:-1]):
            f = (j + 1) / len(tr)
            c.set_source_rgba(*col, 0.35 * f)
            c.arc(x, y, BALL_R * (0.4 + 0.6 * f), 0, 2 * math.pi)
            c.fill()
        x, y = sim.pos[i]
        g = cairo.RadialGradient(x, y, 0, x, y, BALL_R * 3)
        g.add_color_stop_rgba(0, *col, 0.55)
        g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g)
        c.arc(x, y, BALL_R * 3, 0, 2 * math.pi)
        c.fill()
        c.set_source_rgb(*col)
        c.arc(x, y, BALL_R, 0, 2 * math.pi)
        c.fill()
        c.set_source_rgba(1, 1, 1, 0.85)
        c.arc(x - 5, y - 5, 5, 0, 2 * math.pi)
        c.fill()
    # ---------------- +1 popups
    for (t0, bi, x, y) in popups:
        a = t - t0
        if 0 <= a < 0.9:
            s = ease_out_back(a / 0.3)
            text(c, "+1", x, y - 40 - a * 90, 64 * s, hex2rgb(BALLS[bi][1]),
                 stroke=10, alpha=1 - max(0, (a - 0.5) / 0.4))

    # ---------------- header
    hook_s = pop(t)
    text(c, TITLE[0], W / 2, 205, fit(c, TITLE[0], 78) * hook_s, stroke=12)
    text(c, TITLE[1], W / 2, 295, fit(c, TITLE[1], 78) * hook_s, (1, 0.85, 0.2), stroke=12)
    # scoreboard
    lead = max(sim.score)
    nb = len(BALLS)
    gap = 16
    chip_w = min(260, (940 - (nb - 1) * gap) / nb)
    x0 = W / 2 - (nb * chip_w + (nb - 1) * gap) / 2
    for i, (name, hx) in enumerate(BALLS):
        col = hex2rgb(hx)
        x = x0 + i * (chip_w + gap)
        y = 380
        leading = sim.score[i] == lead and lead > 0
        rounded_rect(c, x, y, chip_w, 100, 24)
        c.set_source_rgba(*col, 0.28 if leading else 0.14)
        c.fill_preserve()
        c.set_source_rgba(*col, 1 if leading else 0.6)
        c.set_line_width(5 if leading else 3)
        c.stroke()
        text(c, name, x + chip_w / 2, y + 30, 28 if nb <= 4 else 23, col, font="Inter")
        bump = 0
        for (t0, bi, *_r) in popups:
            if bi == i and 0 <= t - t0 < 0.25:
                bump = math.sin((t - t0) / 0.25 * math.pi) * 0.35
        text(c, str(sim.score[i]), x + chip_w / 2, y + 68, 46 * (1 + bump), stroke=0)
    left = N_RINGS - sim.ring
    showing_cta = False
    if RACE_DUR and sim.done_t is None:
        for (fr, kind, label) in CTAS:
            t0 = INTRO + fr * (RACE_DUR - INTRO)
            if t0 <= t <= t0 + 3.2:
                cta_pill(c, t - t0, kind, label, 1555, dur=3.2)
                showing_cta = True
    if sim.done_t is None and not showing_cta:
        text(c, f"RINGS LEFT: {left}", W / 2, 1540, 44, (0.85, 0.85, 0.95), font="Inter")
    # countdown before drop
    if t < INTRO:
        text(c, "PICK YOUR COLOR!", W / 2, CY, 70 * ease_out_back(t / 0.3), (1, 1, 1), stroke=12)
    elif t < INTRO + 0.5:
        a = (t - INTRO) / 0.5
        text(c, "GO!", W / 2, CY - 260, 120 * ease_out_back(a * 2), (1, 0.85, 0.2), stroke=14,
             alpha=1 - a)

    # ---------------- outro
    if sim.done_t is not None:
        a = t - sim.done_t - 0.3
        if a > 0:
            win = int(np.argmax(sim.score))
            name, hx = BALLS[win]
            col = hex2rgb(hx)
            c.set_source_rgba(0, 0, 0, min(0.65, a * 1.5))
            c.paint()
            s = ease_out_back(a / 0.45)
            text(c, f"{name}", W / 2, 860, fit(c, name, 190) * s, col, stroke=18)
            text(c, "WINS!", W / 2, 1040, 150 * s, (1, 1, 1), stroke=16)
            text(c, f"{sim.score[win]} RINGS", W / 2, 1180, 60 * s, col, font="Inter")
            if a > 1.0 and END_ITEMS:
                end_actions(c, a - 1.0, 1320, END_ITEMS)
            elif a > 1.0:
                b = ease_out_back((a - 1.0) / 0.4)
                text(c, "Did you call it?", W / 2, 1340, 64 * b, (1, 0.85, 0.2), stroke=10)
                text(c, "Drop your color below", W / 2, 1430, 46 * b, (1, 1, 1), font="Inter",
                     stroke=8)
            # confetti
            rr = random.Random(7)
            for _ in range(140):
                x = rr.uniform(0, W)
                sp = rr.uniform(300, 700)
                y = -50 + (a * sp + rr.uniform(0, 400)) % 2000
                cc = hex2rgb(BALLS[rr.randrange(len(BALLS))][1])
                c.save()
                c.translate(x + 30 * math.sin(a * 3 + x), y)
                c.rotate(a * rr.uniform(-6, 6))
                c.set_source_rgb(*cc)
                c.rectangle(-8, -4, 16, 8)
                c.fill()
                c.restore()


if __name__ == "__main__":
    if sys.argv[1] == "search":
        search(int(sys.argv[2]) if len(sys.argv) > 2 else 300)
    else:
        seed = int(sys.argv[2])
        out = sys.argv[3]
        render(seed, out + ".video.mp4", out + ".wav", out)
