"""Video 2: 'Find the odd one out' - 5 levels, each harder and faster."""
import math
import random
import sys

import cairo

from common import (W, H, VideoWriter, Mixer, mux, text, rounded_rect, hex2rgb,
                    ease_out_back, ease_out, pluck, bell, kick, hat, snare, tick,
                    whoosh, bass, pad, midi)
from cta import pop, cta_pill, end_actions, icon_heart

FPS = 30
# (normal, odd, cols, rows, seconds, label, accent, font)
LEVELS = [
    ("O", "Q", 7, 10, 4.0, "EASY", "#2ee86e", "Inter Display Black"),
    ("9", "6", 7, 10, 5.0, "MEDIUM", "#3bc8ff", "Inter Display Black"),
    ("8", "B", 8, 11, 5.0, "HARD", "#ffd23b", "Inter Display Black"),
    ("m", "rn", 7, 12, 6.0, "EXPERT", "#ff8a3b", "Inter"),
    ("i", "ı", 9, 13, 6.0, "IMPOSSIBLE", "#ff3b5c", "Inter"),
]
INTRO = 2.0
BANNER = 0.9
REVEAL = 1.6
OUTRO = 3.8
CARD = (60, 540, 960, 960)  # x, y, w, h

# ---- per-video config (defaults = the original video)
PART = None          # e.g. "PART 2"
SALT = 0             # changes where the odd one hides
REVEAL_CTA = False   # "double-tap if you found it" heart on reveals
END_ITEMS = []       # [(kind, label)] for the outro
MID_CTA = None       # (level index, kind, label) shown during a level's banner+play


def apply_config(cfg):
    globals().update(cfg)


def build_timeline():
    tl = []
    t = INTRO
    for i, lv in enumerate(LEVELS):
        tl.append(dict(i=i, start=t, play=t + BANNER, reveal=t + BANNER + lv[4],
                       end=t + BANNER + lv[4] + REVEAL))
        t = tl[-1]["end"]
    return tl, t + OUTRO


def odd_pos(i, cols, rows):
    rnd = random.Random(1000 + i * 17 + SALT * 7919)
    while True:
        cx, cy = rnd.randrange(cols - 1), rnd.randrange(1, rows - 1)
        if cx >= 1 or i == 0:
            return cx, cy


def draw_grid(c, lv_i, t_local, reveal_a, appear_a):
    normal, odd, cols, rows, secs, label, accent, font = LEVELS[lv_i]
    x, y, w, h = CARD
    pad_ = 30
    cw = (w - 2 * pad_) / cols
    ch = (h - 2 * pad_) / rows
    size = min(cw, ch) * (0.78 if len(normal) == 1 else 0.62)
    ox, oy = odd_pos(lv_i, cols, rows)
    for r in range(rows):
        for col in range(cols):
            s = odd if (col, r) == (ox, oy) else normal
            cx = x + pad_ + cw * (col + 0.5)
            cy = y + pad_ + ch * (r + 0.5)
            # staggered pop-in
            d = (col + r) * 0.012
            a = ease_out_back((appear_a - d) / 0.25)
            if a <= 0:
                continue
            is_odd = (col, r) == (ox, oy)
            alpha = 1.0
            if reveal_a > 0 and not is_odd:
                alpha = 1 - 0.8 * min(1, reveal_a * 3)
            text(c, s, cx, cy, size * a, (0.08, 0.08, 0.12), font=font, alpha=alpha, vref=normal)
    if reveal_a > 0:
        cx = x + pad_ + cw * (ox + 0.5)
        cy = y + pad_ + ch * (oy + 0.5)
        rad = max(cw, ch) * 0.62
        sweep = ease_out(reveal_a * 2.5)
        c.set_source_rgb(*hex2rgb("#ff2d55"))
        c.set_line_width(10)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.arc(cx, cy, rad * (1 + 0.15 * math.sin(min(1, reveal_a * 2.5) * math.pi)),
              -math.pi / 2, -math.pi / 2 + 2 * math.pi * sweep)
        c.stroke()
        return cx, cy, rad
    return None


def draw_bg(c, accent):
    g = cairo.LinearGradient(0, 0, 0, H)
    r, gg, b = accent
    g.add_color_stop_rgb(0, r * 0.35, gg * 0.35, b * 0.35)
    g.add_color_stop_rgb(1, 0.03, 0.03, 0.06)
    c.set_source(g)
    c.paint()


def render(out_video, out_audio, out_final):
    tl, total = build_timeline()
    vw = VideoWriter(out_video, FPS)
    nframes = int(total * FPS)
    for f in range(nframes):
        t = f / FPS
        c = vw.ctx()
        cur = None
        for seg in tl:
            if seg["start"] <= t < seg["end"]:
                cur = seg
        if t < INTRO:
            draw_bg(c, hex2rgb("#7b3bff"))
            s = pop(t)
            if PART:
                rounded_rect(c, W / 2 - 130, 470, 260, 80, 40)
                c.set_source_rgb(1, 1, 1)
                c.fill()
                text(c, PART, W / 2, 510, 46, (0.1, 0.05, 0.2))
            text(c, "FIND THE", W / 2, 640, 110 * s, stroke=14)
            text(c, "ODD ONE OUT", W / 2, 770, 110 * s, (1, 0.85, 0.2), stroke=14)
            if t > 0.5:
                b = ease_out_back((t - 0.5) / 0.4)
                rounded_rect(c, W / 2 - 330, 900, 660, 110, 55)
                c.set_source_rgb(*hex2rgb("#ff2d55"))
                c.fill()
                text(c, "5 LEVELS. NO PAUSING.", W / 2, 955, 50 * b)
            if t > 0.9:
                b = ease_out_back((t - 0.9) / 0.4)
                text(c, "Most people fail level 5", W / 2, 1100, 54 * b, font="Inter",
                     stroke=8)
        elif cur is not None:
            i = cur["i"]
            normal, odd, cols, rows, secs, label, accent_hex, font = LEVELS[i]
            accent = hex2rgb(accent_hex)
            draw_bg(c, accent)
            # header
            text(c, f"LEVEL {i + 1}/5", W / 2, 230, 92, stroke=12)
            pill_w = 60 + len(label) * 34
            rounded_rect(c, W / 2 - pill_w / 2, 300, pill_w, 80, 40)
            c.set_source_rgb(*accent)
            c.fill()
            text(c, label, W / 2, 340, 48, (0.05, 0.05, 0.08))
            # progress dots
            for k in range(5):
                c.set_source_rgba(1, 1, 1, 1 if k <= i else 0.25)
                c.arc(W / 2 - 100 + k * 50, 430, 12, 0, 2 * math.pi)
                c.fill()
            # card
            x, y, w, h = CARD
            app = (t - cur["start"]) / 0.6
            sc = ease_out_back(app)
            c.save()
            c.translate(x + w / 2, y + h / 2)
            c.scale(sc, sc)
            c.translate(-(x + w / 2), -(y + h / 2))
            rounded_rect(c, x, y, w, h, 36)
            c.set_source_rgb(0.98, 0.96, 0.9)
            c.fill()
            reveal_a = max(0, (t - cur["reveal"]) / REVEAL) if t >= cur["reveal"] else 0
            draw_grid(c, i, t - cur["start"], reveal_a, (t - cur["start"]) / 0.7)
            c.restore()
            # timer bar
            if t < cur["reveal"]:
                frac = 1 - max(0, (t - cur["play"]) / secs)
                remaining = math.ceil(min(secs, cur["reveal"] - t))
                bx, by, bw, bh = 120, 1560, 840, 34
                rounded_rect(c, bx, by, bw, bh, 17)
                c.set_source_rgba(1, 1, 1, 0.18)
                c.fill()
                hot = frac < 0.35
                col = hex2rgb("#ff2d55") if hot else accent
                if frac > 0.01:
                    rounded_rect(c, bx, by, max(bh, bw * frac), bh, 17)
                    c.set_source_rgb(*col)
                    c.fill()
                pulse = 1 + (0.12 * math.sin((t % 1) * math.pi) if hot else 0)
                text(c, str(remaining), W / 2, 1660, 80 * pulse, col, stroke=10)
            else:
                ra = (t - cur["reveal"])
                s = ease_out_back(ra / 0.3)
                if REVEAL_CTA:
                    text(c, "FOUND IT?", W / 2 + 50, 1600, 84 * s, (1, 1, 1), stroke=12)
                    hb = 1 + 0.25 * max(0, math.sin(ra * 2 * math.pi * 1.8))
                    tw = 84 * 0.0 + 230
                    icon_heart(c, W / 2 - tw - 20, 1600, 95 * s * hb)
                    text(c, "double-tap if you got it", W / 2, 1690, 40 * s, font="Inter",
                         stroke=6, alpha=0.9)
                else:
                    text(c, "FOUND IT?", W / 2, 1600, 90 * s, (1, 1, 1), stroke=12)
            if MID_CTA and MID_CTA[0] == i and t < cur["reveal"]:
                cta_pill(c, t - cur["start"], MID_CTA[1], MID_CTA[2], 470, dur=cur["reveal"] - cur["start"])
        else:
            # outro
            a = t - tl[-1]["end"]
            draw_bg(c, hex2rgb("#7b3bff"))
            s = ease_out_back(a / 0.4)
            text(c, "HOW MANY", W / 2, 650, 120 * s, stroke=14)
            text(c, "DID YOU GET?", W / 2, 790, 120 * s, (1, 0.85, 0.2), stroke=14)
            if a > 0.5:
                b = ease_out_back((a - 0.5) / 0.4)
                for k in range(6):
                    xx = W / 2 - 375 + k * 150
                    rounded_rect(c, xx - 60, 920, 120, 120, 28)
                    c.set_source_rgb(*hex2rgb(["#ff3b5c", "#ff6a3b", "#ff8a3b", "#ffd23b",
                                                "#9be83b", "#2ee86e"][k]))
                    c.fill()
                    text(c, str(k), xx, 980, 70 * b, (0.05, 0.05, 0.08))
            if a > 1.0 and END_ITEMS:
                end_actions(c, a - 1.0, 1160, END_ITEMS)
            elif a > 1.0:
                b = ease_out_back((a - 1.0) / 0.4)
                text(c, "Comment your score", W / 2, 1150, 62 * b, font="Inter", stroke=8)
                text(c, "& tag someone who'd fail", W / 2, 1240, 52 * b, (1, 0.85, 0.2),
                     font="Inter", stroke=8)
        vw.write()
    vw.close()

    # ------------------------------------------------ audio
    mx = Mixer(total + 1)
    bpm = 104
    beat = 60 / bpm
    prog = [57, 53, 48, 55]  # A F C G (bass midi)
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    nb = int(total / beat)
    for b in range(nb):
        tb = b * beat
        bar = (b // 4) % 4
        intro_mute = tb < INTRO - 0.1
        if not intro_mute:
            if b % 2 == 0:
                mx.add(tb, kick(), 0.55)
            else:
                mx.add(tb, snare(), 0.22)
            mx.add(tb + beat / 2, hat(), 0.5)
            mx.add(tb, hat(), 0.35)
            mx.add(tb, bass(midi(prog[bar] - 12), beat * 0.95), 0.55)
        if b % 4 == 0:
            mx.add(tb, pad([midi(n) for n in chords[bar]], beat * 4), 0.6)
    # intro sting
    mx.add(0.0, whoosh(0.6, True), 0.4)
    for j, n in enumerate([69, 72, 76]):
        mx.add(0.35 + j * 0.08, pluck(midi(n), 0.8), 0.5)
    for seg in tl:
        mx.add(seg["start"] - 0.15, whoosh(0.45, True, seed=seg["i"]), 0.35)
        secs = LEVELS[seg["i"]][4]
        # ticks: every second, every half second in last 2s
        tt = seg["play"]
        while tt < seg["reveal"] - 0.01:
            left = seg["reveal"] - tt
            mx.add(tt, tick(), 0.55 if left > 2 else 0.75)
            tt += 1.0 if left > 2 else 0.5
        mx.add(seg["reveal"], bell(midi(84), 1.4), 0.55)
        mx.add(seg["reveal"], pluck(midi(72), 0.8), 0.4)
    ot = tl[-1]["end"]
    for j, n in enumerate([72, 76, 79, 84]):
        mx.add(ot + j * 0.1, pluck(midi(n), 1.2), 0.55)
    mx.save(out_audio, nframes / FPS)
    mux(out_video, out_audio, out_final)
    print("duration", nframes / FPS)


if __name__ == "__main__":
    out = sys.argv[1]
    render(out + ".video.mp4", out + ".wav", out)
