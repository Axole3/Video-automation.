"""'Pro' version of a story video: dramatic pauses, per-scene camera moves and colour grades,
film grain / dust / rain / flashback flicker, a real-sounding piano score that follows the story,
real ambience + SFX, and loudness normalisation.

usage: python3 story_pro.py <story_index> <out.mp4>
"""
import math
import os
import random
import subprocess
import sys

import cairo
import numpy as np

from common import W, H, VideoWriter, text, text_width, hex2rgb, midi, SR
from story_video import (transcribe, align_script, find_cue, caption_chunks, bubble, norm,
                         load_img, ROOT, HIGHLIGHT, FINAL)
from stories import STORIES
import piano
import realsfx

FPS = 30
YELLOW = hex2rgb("#ffc93c")

PRO = {
    1: dict(
        hook="WAIT FOR THE LAST LINE",
        pauses=[("fifty years", 0.45), ("since she passed", 0.35), ("the next morning", 0.5),
                ("so was his", 1.0)],
        scenes=[
            dict(cue="every morning", img=1, z=(1.00, 1.10), f=(0.62, 0.62), grade="warm", fx=["dust"]),
            dict(cue="people thought", img=2, z=(1.08, 1.00), f=(0.7, 0.75), grade="warm"),
            dict(cue="one day", img=3, z=(1.00, 1.08), f=(0.45, 0.45), grade="warm", sfx=("air_hiss_1", 0.45)),
            dict(cue="he didn't say", img=4, z=(1.02, 1.14), f=(0.6, 0.38), grade="cool", fx=["rain"],
                 bubble="That was her seat."),
            dict(cue="fifty years", img=5, z=(1.10, 1.00), f=(0.5, 0.45), grade="sepia",
                 fx=["dust", "flicker"], label="50 years earlier"),
            dict(cue="since she passed", img=1, z=(1.25, 1.45), f=(0.62, 0.72), grade="cool"),
            dict(cue="the next morning", img=6, z=(1.00, 1.10), f=(0.4, 0.62), grade="cold_fade", fx=["dust"]),
            dict(cue="so was his", img=6, z=(1.10, 1.18), f=(0.4, 0.62), grade="cold"),
        ],
        # music sections: (start cue, mode)
        music=[("every morning", "minor"), ("fifty years", "warm"), ("since she passed", "sparse"),
               ("the next morning", "still"), ("so was his", "hit")],
        ambience=[("bus_interior", "every morning", "fifty years", 0.20),
                  ("rain_loop_2", "he didn't say", "fifty years", 0.22),
                  ("bus_interior", "since she passed", "so was his", 0.14)],
        crackle=("fifty years", "since she passed"),
        final=FINAL[1],
    ),
}


# ---------------------------------------------------------------- helpers
def insert_pauses(words, voice, pauses):
    """Insert silence before given phrases. Returns new (words, voice)."""
    cuts = []
    for phrase, secs in pauses:
        i = find_cue(words, phrase, 0)
        prev_end = words[i - 1][1] if i else 0.0
        t = (prev_end + words[i][0]) / 2
        cuts.append((t, secs))
    cuts.sort()
    out_words = []
    for a, b, w in words:
        shift = sum(s for t, s in cuts if t <= a)
        out_words.append((a + shift, b + shift, w))
    pieces, last = [], 0
    for t, secs in cuts:
        k = int(t * SR)
        pieces += [voice[last:k], np.zeros(int(secs * SR))]
        last = k
    pieces.append(voice[last:])
    return out_words, np.concatenate(pieces)


def scene_draw(c, surf, p, z, f):
    iw, ih = surf.get_width(), surf.get_height()
    base = max(W / iw, H / ih)
    e = p * p * (3 - 2 * p)
    zoom = z[0] + (z[1] - z[0]) * e
    s = base * zoom
    k = min(1.0, max(0.0, (zoom - 1.0) / 0.35))
    cx = iw / 2 + (f[0] * iw - iw / 2) * (0.4 + 0.6 * k)
    cy = ih / 2 + (f[1] * ih - ih / 2) * (0.4 + 0.6 * k)
    hw, hh = W / 2 / s, H / 2 / s
    cx = min(max(cx, hw), iw - hw)
    cy = min(max(cy, hh), ih - hh)
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(s, s)
    c.translate(-cx, -cy)
    c.set_source_surface(surf, 0, 0)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint()
    c.restore()


def grade(c, kind, p, t):
    def op(o, rgba):
        c.save()
        c.set_operator(o)
        c.set_source_rgba(*rgba)
        c.paint()
        c.restore()
    if kind == "warm":
        op(cairo.OPERATOR_SOFT_LIGHT, (1.0, 0.65, 0.3, 0.18))
    elif kind == "cool":
        op(cairo.OPERATOR_HSL_SATURATION, (0.5, 0.5, 0.5, 0.25))
        op(cairo.OPERATOR_SOFT_LIGHT, (0.3, 0.5, 1.0, 0.18))
    elif kind == "sepia":
        op(cairo.OPERATOR_HSL_SATURATION, (0.5, 0.5, 0.5, 0.75))
        op(cairo.OPERATOR_HSL_COLOR, (0.78, 0.58, 0.36, 0.55))
        op(cairo.OPERATOR_SOFT_LIGHT, (1.0, 0.8, 0.5, 0.25))
    elif kind in ("cold", "cold_fade"):
        amt = 0.35 + (0.45 * p if kind == "cold_fade" else 0.45)
        op(cairo.OPERATOR_HSL_SATURATION, (0.5, 0.5, 0.5, amt))
        op(cairo.OPERATOR_SOFT_LIGHT, (0.25, 0.4, 0.9, 0.22))
        c.set_source_rgba(0, 0.02, 0.06, 0.12 + (0.12 * p if kind == "cold_fade" else 0.12))
        c.paint()


class Overlays:
    def __init__(self, seed=1):
        r = random.Random(seed)
        self.dust = [(r.uniform(0, W), r.uniform(0, H), r.uniform(1.5, 5), r.uniform(4, 18),
                      r.uniform(0, 6.28), r.uniform(0.08, 0.3)) for _ in range(55)]
        self.rain = [(r.uniform(-200, W + 200), r.uniform(0, H), r.uniform(900, 1500),
                      r.uniform(40, 110), r.uniform(0.08, 0.22)) for _ in range(140)]
        self.grain = []
        rng = np.random.default_rng(seed)
        for _ in range(8):
            gw, gh = 360, 640
            n = (rng.normal(0.5, 0.18, (gh, gw)).clip(0, 1) * 255).astype(np.uint8)
            arr = np.zeros((gh, gw, 4), np.uint8)
            arr[..., 0] = arr[..., 1] = arr[..., 2] = n
            arr[..., 3] = 255
            surf = cairo.ImageSurface.create_for_data(memoryview(arr).cast("B"),
                                                      cairo.FORMAT_ARGB32, gw, gh)
            self.grain.append((surf, arr))

    def draw_dust(self, c, t):
        for x, y, rad, sp, ph, a in self.dust:
            xx = (x + math.sin(t * 0.4 + ph) * 30) % W
            yy = (y - t * sp) % H
            g = cairo.RadialGradient(xx, yy, 0, xx, yy, rad * 2.5)
            al = a * (0.6 + 0.4 * math.sin(t * 1.3 + ph))
            g.add_color_stop_rgba(0, 1, 0.95, 0.85, al)
            g.add_color_stop_rgba(1, 1, 0.95, 0.85, 0)
            c.set_source(g)
            c.arc(xx, yy, rad * 2.5, 0, 2 * math.pi)
            c.fill()

    def draw_rain(self, c, t):
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for x, y, sp, ln, a in self.rain:
            yy = (y + t * sp) % (H + 200) - 100
            xx = x + (yy * 0.12)
            c.set_source_rgba(0.85, 0.9, 1.0, a)
            c.set_line_width(2)
            c.move_to(xx, yy)
            c.line_to(xx + ln * 0.12, yy + ln)
            c.stroke()

    def draw_flicker(self, c, t, f):
        r = random.Random(f)
        c.set_source_rgba(0, 0, 0, r.uniform(0.0, 0.08))
        c.paint()
        if r.random() < 0.35:
            x = r.uniform(80, W - 80)
            c.set_source_rgba(1, 0.95, 0.85, 0.18)
            c.set_line_width(r.uniform(1, 2.5))
            c.move_to(x, 0)
            c.line_to(x + r.uniform(-20, 20), H)
            c.stroke()

    def draw_grain(self, c, f, alpha=0.07):
        surf, _ = self.grain[f % len(self.grain)]
        c.save()
        c.scale(W / 360, H / 640)
        c.set_operator(cairo.OPERATOR_OVERLAY)
        c.set_source_surface(surf, 0, 0)
        c.paint_with_alpha(alpha)
        c.restore()


def draw_caption(c, chunk, t, hl):
    size = 66
    lines, cur = [], []
    for wd in chunk:
        tr = " ".join(x[2] for x in cur + [wd])
        if text_width(c, tr, size, "Inter") > 920 and cur:
            lines.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    lines.append(cur)
    hls = {norm(h) for h in hl}
    y0 = 1380 - (len(lines) - 1) * 42
    sp = text_width(c, " ", size, "Inter")
    for li, ln in enumerate(lines):
        full = " ".join(x[2] for x in ln)
        x = W / 2 - text_width(c, full, size, "Inter") / 2
        for (a, b, w) in ln:
            ww = text_width(c, w, size, "Inter")
            vis = min(1.0, max(0.0, (t - a + 0.06) / 0.14))
            if vis > 0:
                pop = 1 + 0.18 * (1 - vis) ** 2
                yy = y0 + li * 84 + 10 * (1 - vis)
                col = YELLOW if norm(w) in hls else (1, 1, 1)
                text(c, w, x + ww / 2 + 3, yy + 4, size * pop, (0, 0, 0), font="Inter",
                     alpha=0.45 * vis)
                text(c, w, x + ww / 2, yy, size * pop, col, font="Inter", stroke=8,
                     stroke_rgb=(0.05, 0.04, 0.03), alpha=vis)
            x += ww + sp


# ---------------------------------------------------------------- music
CHORDS = {
    "minor": [[57, 64, 69, 72], [53, 60, 65, 69], [48, 55, 60, 64], [55, 62, 67, 71]],  # Am F C G
    "warm": [[48, 55, 64, 67], [55, 62, 67, 71], [57, 64, 69, 72], [53, 60, 65, 69]],   # C G Am F
}
MELODY = {
    "minor": [76, None, 74, 72, None, 71, 72, None],
    "warm": [79, 81, 79, 76, None, 74, 76, None],
}


def score(sections, total):
    """sections: [(t0, t1, mode)] -> mono array."""
    out = np.zeros(int((total + 4) * SR))

    def put(t, x, v):
        i = int(t * SR)
        n = min(len(x), len(out) - i)
        if n > 0:
            out[i:i + n] += x[:n] * v
    beat = 60 / 64
    for t0, t1, mode in sections:
        if mode in ("minor", "warm"):
            t, bar = t0, 0
            while t < t1 - 0.2:
                ch = CHORDS[mode][bar % 4]
                put(t, piano.note(midi(ch[0] - 12), 4.0, 0.5), 0.30)
                arp = ch[1:] + [ch[2] + 12, ch[1] + 12, ch[3]]
                for k, n in enumerate(arp):
                    tt = t + k * beat * 0.66
                    if tt < t1 - 0.1:
                        put(tt, piano.note(midi(n), 2.6, 0.35), 0.13)
                mel = MELODY[mode][(bar * 2) % 8: (bar * 2) % 8 + 2]
                for k, n in enumerate(mel):
                    tt = t + k * beat * 2
                    if n and tt < t1 - 0.3:
                        put(tt, piano.note(midi(n), 3.0, 0.55), 0.20)
                t += beat * 4
                bar += 1
        elif mode == "sparse":
            t, bar = t0, 0
            while t < t1 - 0.3:
                ch = CHORDS["minor"][bar % 4]
                put(t, piano.note(midi(ch[0] - 12), 4.5, 0.45), 0.26)
                put(t + beat, piano.note(midi(ch[2]), 3.5, 0.3), 0.12)
                put(t + beat * 2.5, piano.note(midi(ch[3]), 3.0, 0.3), 0.10)
                t += beat * 4
                bar += 1
        elif mode == "still":
            put(t0, piano.note(midi(45), 6.0, 0.4), 0.22)
            put(t0 + 1.5, piano.note(midi(76), 3.0, 0.3), 0.10)
        elif mode == "hit":
            put(t0, piano.note(midi(33), 7.0, 0.9), 0.55)
            put(t0, piano.note(midi(45), 7.0, 0.7), 0.35)
            put(t0 + 2.2, piano.note(midi(69), 5.0, 0.35), 0.10)
            put(t0 + 2.2, piano.note(midi(72), 5.0, 0.3), 0.08)
            put(t0 + 2.2, piano.note(midi(76), 5.0, 0.3), 0.08)
    return piano.reverb(out, wet=0.38)


def crackle(dur, seed=2):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    hiss = rng.normal(0, 0.02, n)
    clicks = np.zeros(n)
    idx = rng.integers(0, n, int(dur * 25))
    clicks[idx] = rng.uniform(-1, 1, len(idx)) * rng.uniform(0.2, 1.0, len(idx))
    return hiss + clicks * 0.5


def fade_env(n, fin=0.6, fout=0.8):
    t = np.arange(n) / SR
    d = n / SR
    return np.clip(t / fin, 0, 1) * np.clip((d - t) / fout, 0, 1)


# ---------------------------------------------------------------- render
def render(idx, out):
    cfg = PRO[idx]
    st = STORIES[idx - 1]
    mp3 = os.path.join(ROOT, "voice", f"V{idx}.mp3")
    heard = transcribe(mp3, os.path.join(ROOT, "voice", f"V{idx}.words.json"))
    words = align_script(st["narration"], heard)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", mp3, "-f", "f32le", "-ac", "1",
                          "-ar", str(SR), "-"], capture_output=True).stdout
    voice = np.frombuffer(raw, np.float32).astype(np.float64)
    voice /= np.abs(voice).max() + 1e-9
    words, voice = insert_pauses(words, voice, cfg["pauses"])
    LEAD = 0.5
    words = [(a + LEAD, b + LEAD, w) for a, b, w in words]
    narr_end = words[-1][1]
    final_t = narr_end + 1.6
    total = final_t + 3.4

    def cue_t(phrase):
        return words[find_cue(words, phrase, 0)][0]

    scenes = []
    for k, sc in enumerate(cfg["scenes"]):
        t0 = 0.0 if k == 0 else cue_t(sc["cue"]) - 0.12
        scenes.append(dict(sc, t0=t0))
    for k, sc in enumerate(scenes):
        sc["t1"] = scenes[k + 1]["t0"] if k + 1 < len(scenes) else total
    imgs = {sc["img"]: load_img(os.path.join(ROOT, "img", f"S{idx}-{sc['img']}.png")) for sc in scenes}
    chunks = caption_chunks(words)
    hl = HIGHLIGHT.get(idx, set())
    ov = Overlays(idx)

    vw = VideoWriter(out + ".video.mp4", FPS)
    n = int(total * FPS)
    XF = 0.45
    for f in range(n):
        t = f / FPS
        c = vw.ctx()
        c.set_source_rgb(0, 0, 0)
        c.paint()
        for sc in scenes:
            t0, t1 = sc["t0"], sc["t1"]
            if not (t0 - XF <= t < t1 + XF):
                continue
            a = 1.0 if t >= t0 or t0 == 0 else (t - (t0 - XF)) / XF
            if a <= 0:
                continue
            p = min(1, max(0, (t - t0 + XF) / (t1 - t0 + 2 * XF)))
            c.push_group()
            scene_draw(c, imgs[sc["img"]], p, sc["z"], sc["f"])
            grade(c, sc.get("grade"), p, t)
            fx = sc.get("fx", [])
            if "rain" in fx:
                ov.draw_rain(c, t)
            if "dust" in fx:
                ov.draw_dust(c, t)
            if "flicker" in fx:
                ov.draw_flicker(c, t, f)
            c.pop_group_to_source()
            c.paint_with_alpha(a)
        # vignette + grain on everything
        g = cairo.RadialGradient(W / 2, H * 0.48, 420, W / 2, H / 2, 1250)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.62)
        c.set_source(g)
        c.paint()
        ov.draw_grain(c, f)
        # labels / bubbles
        for sc in scenes:
            if sc.get("label") and sc["t0"] + 0.2 <= t < sc["t0"] + 2.6:
                a = min(1, (t - sc["t0"] - 0.2) / 0.4, (sc["t0"] + 2.6 - t) / 0.4)
                text(c, sc["label"], W / 2, 330, 46, (1, 0.93, 0.8), font="Inter", alpha=0.9 * a,
                     stroke=6, stroke_rgb=(0.15, 0.1, 0.05))
            if sc.get("bubble") and sc["t0"] + 0.5 <= t < sc["t1"] - 0.1:
                a = min(1, (t - sc["t0"] - 0.5) / 0.3, (sc["t1"] - 0.1 - t) / 0.3)
                bubble(c, sc["bubble"], W / 2 + 70, 470, a)
        # hook
        if cfg.get("hook") and t < 3.0:
            a = min(1, 0.6 + t / 0.5, (3.0 - t) / 0.4)
            words_h = cfg["hook"].split()
            size = min(62, 62 * 900 / text_width(c, cfg["hook"], 62))
            x = W / 2 - text_width(c, cfg["hook"], size) / 2
            for i, wd in enumerate(words_h):
                ww = text_width(c, wd, size)
                col = YELLOW if i >= len(words_h) - 2 else (1, 1, 1)
                text(c, wd, x + ww / 2, 300, size, col, alpha=a, stroke=9, stroke_rgb=(0, 0, 0))
                x += ww + text_width(c, " ", size)
        # captions
        if t < final_t:
            cur = None
            for ch in chunks:
                if ch[0][0] - 0.05 <= t:
                    cur = ch
            if cur and t < cur[-1][1] + 0.35:
                draw_caption(c, cur, t, hl)
        # final card
        if t >= final_t:
            a = min(1.0, (t - final_t) / 0.9)
            c.set_source_rgba(0, 0, 0, 0.9 * a)
            c.paint()
            lines = cfg["final"].split("\n")
            hls = {norm(h) for h in hl}
            for i, ln in enumerate(lines):
                size = min(72, 72 * 940 / text_width(c, ln, 72, "Inter"))
                la = min(1.0, max(0.0, (t - final_t - i * 0.7) / 0.6))
                x = W / 2 - text_width(c, ln, size, "Inter") / 2
                for p_ in ln.split():
                    ww = text_width(c, p_, size, "Inter")
                    col = YELLOW if norm(p_) in hls else (1, 1, 1)
                    text(c, p_, x + ww / 2, 900 + (i - (len(lines) - 1) / 2) * 96, size, col,
                         font="Inter", alpha=la)
                    x += ww + text_width(c, " ", size, "Inter")
            if t > final_t + 1.6:
                b = min(1.0, (t - final_t - 1.6) / 0.6)
                text(c, "Follow for more stories", W / 2, 1190, 40, (1, 1, 1), font="Inter",
                     alpha=0.65 * b)
            ov.draw_grain(c, f, 0.05)
        vw.write()
    vw.close()

    # ---------------- audio
    N = int((total + 1) * SR)
    v = np.zeros(N)
    i0 = int(LEAD * SR)
    v[i0:i0 + len(voice)] = voice[:N - i0]
    # music sections
    mts = [(cue_t(ph) - (0.15 if k else LEAD), mode) for k, (ph, mode) in enumerate(cfg["music"])]
    secs = [(a, (mts[k + 1][0] if k + 1 < len(mts) else total), m) for k, (a, m) in enumerate(mts)]
    secs[-1] = (secs[-1][0], total, secs[-1][2])
    music = score(secs, total)[:N]
    music = np.pad(music, (0, N - len(music)))
    # duck under voice
    k = int(0.3 * SR)
    cs = np.concatenate([[0.0], np.cumsum(np.abs(v))])
    ar = np.arange(N)
    pw = (cs[np.clip(ar + k // 2, 0, N)] - cs[np.clip(ar - k // 2, 0, N)]) / k
    duck = 1 - 0.5 * np.clip(pw / 0.05, 0, 1)
    fx = np.zeros(N)
    for name, a_ph, b_ph, vol in cfg["ambience"]:
        a, b = cue_t(a_ph) - (0.2 if a_ph != cfg["scenes"][0]["cue"] else LEAD), cue_t(b_ph) - 0.1
        seg = realsfx.loop_to(realsfx.load(name), b - a, xfade=0.4)
        seg = seg * fade_env(len(seg), 0.8, 0.9)
        i = int(a * SR)
        fx[i:i + len(seg)] += seg[:N - i] * vol
    for sc in scenes:
        if sc.get("sfx"):
            name, vol = sc["sfx"]
            s = realsfx.load(name)
            i = int((sc["t0"] + 0.1) * SR)
            fx[i:i + len(s)] += s[:N - i] * vol
    if cfg.get("crackle"):
        a, b = cue_t(cfg["crackle"][0]) - 0.2, cue_t(cfg["crackle"][1]) - 0.1
        cr = crackle(b - a) * fade_env(int((b - a) * SR), 0.3, 0.4)
        i = int(a * SR)
        fx[i:i + len(cr)] += cr[:N - i] * 0.35
    mix = v * 0.95 + music * duck * 0.55 + fx * duck
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    import wave
    wav = out + ".wav"
    pcm = (np.clip(mix[:int(total * SR)], -1, 1) * 32767).astype(np.int16)
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    import json as _json
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = _json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    ln = ("loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:"
          "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:"
          "linear=true,aresample=44100").format(**m)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out + ".video.mp4", "-i", wav,
                    "-c:v", "copy", "-af", ln,
                    "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out], check=True)
    print(out, "duration", round(total, 2),
          "scenes", [(round(s["t0"], 1), s["img"]) for s in scenes])


if __name__ == "__main__":
    render(int(sys.argv[1]), sys.argv[2])
