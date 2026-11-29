"""Video 3: 'Pause at exactly 10.00' challenge with a one-frame easter egg at 10.00."""
import math
import random
import sys

import cairo

from common import (W, H, VideoWriter, Mixer, mux, text, rounded_rect, hex2rgb,
                    ease_out_back, ease_out, pluck, bell, kick, tick, whoosh, pad, midi,
                    FONT_BLACK)
from cta import pop, cta_pill, end_actions

FPS = 60
HOOK = 1.5            # seconds of hook before the clock starts
RUN = 12.5            # how long the clock runs
OUTRO = 3.0
CX, CY = 540, 980
TARGET = 10.0

# ---- per-video config (defaults = the original video)
SPEED = 1.0          # clock seconds per real second
BLIND_AFTER = None   # clock seconds after which digits fade to near-invisible
TITLE = None         # (line1, line2); default built from TARGET
SUBTITLE = "Pause or screenshot. One try."
CTAS = []            # (clock seconds, kind, label)
END_ITEMS = []


def apply_config(cfg):
    globals().update(cfg)


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def clock_color(v):
    green, yellow, red = hex2rgb("#2ee86e"), hex2rgb("#ffd23b"), hex2rgb("#ff3b5c")
    if v < 6:
        return green
    if v < 9:
        return lerp(green, yellow, (v - 6) / 3)
    if v < 10:
        return lerp(yellow, red, v - 9)
    return red


def draw_digits(c, s, cx, cy, size, rgb):
    """Fixed-width digits so the clock never jitters."""
    cw = size * 0.66
    dot_w = size * 0.3
    total = sum(dot_w if ch == "." else cw for ch in s)
    x = cx - total / 2
    for ch in s:
        w = dot_w if ch == "." else cw
        text(c, ch, x + w / 2, cy, size, rgb, vref="0", stroke=0)
        x += w


def render(out_video, out_audio, out_final):
    total_frames = int((HOOK + RUN + OUTRO) * FPS)
    start_f = int(HOOK * FPS)
    run_f = int(RUN * FPS)
    vw = VideoWriter(out_video, FPS)
    rnd = random.Random(3)
    stars = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(1, 3), rnd.uniform(0, 6))
             for _ in range(90)]
    for f in range(total_frames):
        t = f / FPS
        c = vw.ctx()
        rel_f = min(max(0, f - start_f), run_f)
        # centiseconds from integer frame count (exact: frame 600 -> 10.00)
        cs = int(round(rel_f * 100 * SPEED)) // FPS
        if rel_f == round(TARGET * FPS / SPEED):
            cs = int(round(TARGET * 100))   # guarantee the exact target frame exists
        v = cs / 100
        vn = v * 10 / TARGET           # normalised to a 10-second scale
        col = clock_color(vn)
        tension = max(0.0, min(1.0, (vn - 6) / 4)) if f >= start_f else 0
        hidden = BLIND_AFTER is not None and v >= BLIND_AFTER and f < start_f + run_f

        # background
        g = cairo.RadialGradient(CX, CY, 50, CX, CY, 1300)
        g.add_color_stop_rgb(0, *[0.05 + 0.25 * tension * x for x in col])
        g.add_color_stop_rgb(1, 0.02, 0.02, 0.04)
        c.set_source(g)
        c.paint()
        for (sx, sy, sr, ph) in stars:
            c.set_source_rgba(1, 1, 1, 0.15 + 0.15 * math.sin(t * 2 + ph))
            c.arc(sx, sy, sr, 0, 2 * math.pi)
            c.fill()

        # header
        hs = pop(t)
        l1, l2 = TITLE or ("STOP IT AT", f"EXACTLY {TARGET:.2f}")
        text(c, l1, W / 2, 260, 96 * hs, stroke=12)
        text(c, l2, W / 2, 375, 110 * hs, hex2rgb("#ffd23b"), stroke=14)
        if t > 0.2:
            b = ease_out_back((t - 0.2) / 0.35)
            rounded_rect(c, W / 2 - 400, 455, 800, 90, 45)
            c.set_source_rgba(1, 1, 1, 0.12 * b)
            c.fill()
            text(c, SUBTITLE, W / 2, 500, 42 * b, font="Inter")

        # ring progress (one full lap per second, plus outer 10s track)
        ring_r = 330
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(1, 1, 1, 0.08)
        c.set_line_width(26)
        c.arc(CX, CY, ring_r, 0, 2 * math.pi)
        c.stroke()
        prog = min(v / TARGET, 1.0)
        if prog > 0 and not hidden:
            c.set_source_rgb(*col)
            c.arc(CX, CY, ring_r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * prog)
            c.stroke()
        # sub-second sweeping dot
        frac = v % 1
        a = -math.pi / 2 + 2 * math.pi * frac
        c.set_source_rgba(1, 1, 1, 0.0 if hidden else (0.9 if f >= start_f else 0.3))
        c.arc(CX + (ring_r - 60) * math.cos(a), CY + (ring_r - 60) * math.sin(a), 14, 0, 2 * math.pi)
        c.fill()
        # tick marks
        for k in range(10):
            aa = -math.pi / 2 + 2 * math.pi * k / 10
            c.set_source_rgba(1, 1, 1, 0.35)
            c.set_line_width(5)
            c.move_to(CX + (ring_r + 30) * math.cos(aa), CY + (ring_r + 30) * math.sin(aa))
            c.line_to(CX + (ring_r + 50) * math.cos(aa), CY + (ring_r + 50) * math.sin(aa))
            c.stroke()

        # digits with heartbeat pulse near the target
        pulse = 1.0
        if f >= start_f and v < TARGET + 0.5:
            bpm = 70 + 90 * tension
            ph = (t * bpm / 60) % 1
            pulse = 1 + 0.05 * tension * math.exp(-ph * 8)
        s = f"{v:05.2f}"
        if hidden:
            # faint digits: invisible while playing, readable on a paused screenshot
            c.push_group()
            draw_digits(c, s, CX, CY, 190, (1, 1, 1))
            c.pop_group_to_source()
            c.paint_with_alpha(0.06)
            text(c, "HIDDEN", CX, CY - 175, 44, hex2rgb("#ff3b5c"), font="Inter")
        else:
            draw_digits(c, s, CX, CY, 190 * pulse, col)
        text(c, "seconds", CX, CY + 140, 40, (1, 1, 1), font="Inter", alpha=0.6)

        # one-frame easter egg exactly at 10.00
        if cs == int(round(TARGET * 100)) and f >= start_f:
            c.set_source_rgba(*hex2rgb("#ffd23b"), 0.25)
            c.paint()
            text(c, "YOU'RE A LEGEND", W / 2, 1450, 82, hex2rgb("#ffd23b"), stroke=12)
            text(c, "screenshot this & comment it", W / 2, 1540, 44, font="Inter", stroke=8)

        if f < start_f:
            remain = (start_f - f) / FPS
            n = math.ceil(remain / 0.5)
            if t > 0.6:
                text(c, "READY?" if n > 1 else "GO", W / 2, 1450, 90, stroke=12)
        for (cv, kind, label) in CTAS:
            t0 = HOOK + cv / SPEED
            if f < start_f + run_f:
                cta_pill(c, t - t0, kind, label, 1450, dur=2.6)

        # outro
        if f >= start_f + run_f:
            a = (f - start_f - run_f) / FPS
            c.set_source_rgba(0, 0, 0, min(0.7, a * 2))
            c.paint()
            s1 = ease_out_back(a / 0.4)
            text(c, "WHAT DID", W / 2, 820, 120 * s1, stroke=14)
            text(c, "YOU GET?", W / 2, 960, 120 * s1, hex2rgb("#ffd23b"), stroke=14)
            if a > 0.5 and END_ITEMS:
                end_actions(c, a - 0.5, 1130, END_ITEMS)
            elif a > 0.5:
                b = ease_out_back((a - 0.5) / 0.4)
                text(c, "Comment your time", W / 2, 1110, 62 * b, font="Inter", stroke=8)
                text(c, f"Something happens at {TARGET:.2f} exactly...", W / 2, 1200, 42 * b,
                     (1, 1, 1), font="Inter", stroke=8, alpha=0.85)
        vw.write()
    vw.close()

    # ---------------------------------------------------------- audio
    total = total_frames / FPS
    mx = Mixer(total + 1)
    st = HOOK
    mx.add(0.0, whoosh(0.7, True), 0.4)
    mx.add(0.6, pluck(midi(67), 0.4), 0.4)
    mx.add(st - 0.75, tick(), 0.6)
    mx.add(st - 0.25, tick(), 0.6)
    mx.add(st, bell(midi(79), 1.0), 0.45)
    mx.add(st, kick(), 0.6)
    # ticking every second for the whole run
    k = 1
    while k / SPEED < RUN:
        if BLIND_AFTER is None or k < BLIND_AFTER:
            mx.add(st + k / SPEED, tick(), 0.45)
        k += 1
    # heartbeat: speeds up toward 10s
    tt = st + 0.3
    while tt < st + RUN:
        v = (tt - st) * SPEED * 10 / TARGET
        tension = max(0.0, min(1.0, (v - 3) / 7))
        bpm = 70 + 90 * tension
        vol = 0.35 + 0.5 * tension
        mx.add(tt, kick(0.25), vol)
        mx.add(tt + 0.16, kick(0.2), vol * 0.6)
        tt += 60 / bpm
    # tension drone
    mx.add(st, pad([midi(45), midi(52), midi(57)], RUN, vol=0.10), 1.0)
    mx.add(st + RUN / 2, pad([midi(46), midi(53), midi(58)], RUN / 2, vol=0.12), 1.0)
    # outro sting
    ot = st + RUN
    mx.add(ot - 0.2, pad([midi(60), midi(64), midi(67), midi(72)], OUTRO + 0.2, vol=0.14), 1)
    mx.add(ot - 0.1, whoosh(0.4, False), 0.4)
    for j, n in enumerate([72, 76, 79]):
        mx.add(ot + j * 0.09, pluck(midi(n), 1.0), 0.55)
    mx.save(out_audio, total)
    mux(out_video, out_audio, out_final)
    print("duration", total)


if __name__ == "__main__":
    out = sys.argv[1]
    render(out + ".video.mp4", out + ".wav", out)
