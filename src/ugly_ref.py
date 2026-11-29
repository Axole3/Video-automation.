"""'Looks' - The Ring retold: he is ugly and she picks a handsome man. Shot-for-shot remake of the reference video's structure and pacing with a new
script. Narration lines are placed at the reference's line timings; hard cuts; Poppins captions
with yellow keywords; typewriter speech bubble; black end card. No music - SFX only.

usage: python3 ring_ref.py <out.mp4>
"""
import json
import math
import os
import subprocess
import sys
import wave

import cairo
import numpy as np

from common import W, H, VideoWriter, hex2rgb, rounded_rect, SR
from story_video import transcribe, align_script, norm, load_img
from story_ref import ensure_fonts, tw, draw_word, load_audio
import realsfx

FPS = 30
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
B = os.path.join(ROOT, "build", "ugly")
YELLOW = hex2rgb("#f7b733")

NARRATION = ("He was never the handsome one. Crooked teeth. Big nose. Kids called him \"the frog.\" "
             "But she said looks didn't matter. So he saved a whole year for a ring. He booked her "
             "favorite restaurant, and hid the ring in her dessert. At eight, she arrived. She looked "
             "at his face... and stopped smiling. And she left. He stayed with the ring. Outside, a "
             "handsome man was waiting for her. Turns out... looks did matter.")

# (first words of line, target start time copied from the reference, image, caption y, highlights)
LINES = [
    ("he was never", 0.15, "S1", 1330, {"handsome"}),
    ("crooked teeth", 3.0, "S2", 1330, {"teeth.", "nose."}),
    ("kids called", 4.77, "S3", 1330, {"frog.\""}),
    ("but she said", 6.5, "S4", 1330, {"didn't", "matter."}),
    ("so he saved", 8.27, "S5", 1330, {"whole", "year"}),
    ("he booked", 9.9, "S6", 1480, {"favorite"}),
    ("and hid", 13.4, "S7", 1480, {"dessert."}),
    ("at eight", 16.3, "S8", 1480, {"eight,"}),
    ("she looked", 19.7, "S9", 1400, {"face..."}),
    ("and stopped", 21.3, "S10", 1400, {"smiling."}),
    ("and she left", 27.0, "S12", 1480, {"left."}),
    ("he stayed", 28.9, "S13", 1480, {"ring."}),
    ("outside a", 31.2, "S14", 1220, {"handsome"}),
    ("turns out", 36.6, None, H / 2, {"looks", "matter."}),
]
BUBBLE = dict(t0=23.0, t1=27.0, img="S11", text="I'm sorry... I can't do this.", at=(360, 470),
              tail=(250, 610))
BLACK_AT = 36.0
TOTAL = 40.0


def _script_lines():
    """Split NARRATION's words (punctuation kept) at each LINES starting phrase."""
    sw = NARRATION.split()
    starts, wi = [], 0
    for ph, *_ in LINES:
        p = [norm(x) for x in ph.split()]
        while [norm(w) for w in sw[wi:wi + len(p)]] != p:
            wi += 1
        starts.append(wi)
    return [sw[starts[k]:(starts[k + 1] if k + 1 < len(starts) else len(sw))]
            for k in range(len(starts))]


def plan():
    """One whispered take per line (build/ring/lines/Lxx.mp3), each placed at its reference time."""
    ld = os.path.join(B, "lines")
    heard_all = json.load(open(os.path.join(ld, "words.json")))
    script = _script_lines()
    clips = []
    for k in range(len(LINES)):
        name = "L%02d.mp3" % (k + 1)
        a = load_audio(os.path.join(ld, name))
        hw = heard_all[name]
        # trim to the spoken part with a small pad, using whisper bounds refined by energy
        env = np.sqrt(np.convolve(a * a, np.ones(441) / 441, "same"))
        thr = max(env.max() * 0.04, 1e-4)
        voiced = np.nonzero(env > thr)[0]
        s0 = max(0.0, min(hw[0][0], voiced[0] / SR) - 0.04)
        s1 = min(len(a) / SR, max(hw[-1][1], voiced[-1] / SR) + 0.12)
        seg = a[int(s0 * SR):int(s1 * SR)].copy()
        f = int(0.015 * SR)
        seg[:f] *= np.linspace(0, 1, f)
        g = int(0.06 * SR)
        seg[-g:] *= np.linspace(1, 0, g)
        rms = np.sqrt(np.mean(seg[np.abs(seg) > thr] ** 2) + 1e-12)
        # map script words (with punctuation) onto whisper timings by index
        sw = script[k]
        if len(hw) == len(sw):
            tim = [(x - s0, y - s0) for x, y, _ in hw]
        else:
            dur = hw[-1][1] - hw[0][0]
            tim = [(hw[0][0] - s0 + dur * i / len(sw), hw[0][0] - s0 + dur * (i + 1) / len(sw))
                   for i in range(len(sw))]
        clips.append((seg, rms, list(zip([t[0] for t in tim], [t[1] for t in tim], sw))))
    ref = np.median([c[1] for c in clips])
    segs, t = [], 0.0
    out_voice = np.zeros(int((TOTAL + 1) * SR))
    for k, (ph, target, img, cy, hl) in enumerate(LINES):
        seg, rms, words = clips[k]
        seg = seg * (ref / rms) ** 0.8            # even out loudness between takes
        start = max(target, t + 0.15)
        i = int(start * SR)
        out_voice[i:i + len(seg)] += seg[:len(out_voice) - i]
        segs.append(dict(img=img, cy=cy, hl=hl, start=start,
                         placed=[(x + start, y + start, w) for x, y, w in words]))
        t = start + len(seg) / SR
    return segs, out_voice


def draw_scene(c, surf, p, z0=1.0, z1=1.035):
    iw, ih = surf.get_width(), surf.get_height()
    s = max(W / iw, H / ih) * (z0 + (z1 - z0) * p)
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(s, s)
    c.translate(-iw / 2, -ih / 2)
    c.set_source_surface(surf, 0, 0)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint()
    c.restore()


def draw_caption(c, words, t, hl, y, size=78):
    lines, cur = [], []
    for wd in words:
        tr = " ".join(x[2] for x in cur + [wd])
        if tw(c, tr, size) > 900 and cur:
            lines.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    lines.append(cur)
    hls = {norm(h) for h in hl}
    sp = tw(c, " ", size)
    y0 = y - (len(lines) - 1) * 48
    for li, ln in enumerate(lines):
        full = " ".join(x[2] for x in ln)
        x = W / 2 - tw(c, full, size) / 2
        for a, b, w in ln:
            vis = min(1.0, max(0.0, (t - a + 0.04) / 0.14))
            if vis > 0:
                draw_word(c, w, x, y0 + li * 96, size, YELLOW if norm(w) in hls else (1, 1, 1), vis)
            x += tw(c, w, size) + sp


def draw_bubble_typed(c, s, n_chars, at, tail, size=56):
    full_lines, cur = [], ""
    for w in s.split():
        tr = (cur + " " + w).strip()
        if tw(c, tr, size, cairo.FONT_WEIGHT_NORMAL) > 600 and cur:
            full_lines.append(cur)
            cur = w
        else:
            cur = tr
    full_lines.append(cur)
    bw = max(tw(c, ln, size, cairo.FONT_WEIGHT_NORMAL) for ln in full_lines) + 70
    bh = len(full_lines) * 74 + 50
    x = min(max(at[0] - bw / 2, 30), W - 30 - bw)
    y = at[1] - bh / 2
    rounded_rect(c, x + 3, y + 5, bw, bh, 26)
    c.set_source_rgba(0, 0, 0, 0.15)
    c.fill()
    rounded_rect(c, x, y, bw, bh, 26)
    c.set_source_rgba(0.94, 0.93, 0.9, 0.96)
    c.fill()
    tx = min(max(tail[0], x + 40), x + bw - 40)
    c.move_to(tx - 15, y + bh - 2)
    c.line_to(tail[0] - 6, tail[1])
    c.line_to(tx + 15, y + bh - 2)
    c.close_path()
    c.fill()
    c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    left = n_chars
    for i, ln in enumerate(full_lines):
        part = ln[:max(0, left)]
        left -= len(ln) + 1
        c.move_to(x + 35, y + 25 + 56 + i * 74)
        c.set_source_rgb(0.22, 0.22, 0.24)
        c.show_text(part)


def karplus(freq, dur, seed=0):
    rng = np.random.default_rng(seed)
    n = int(SR / freq)
    buf = rng.uniform(-1, 1, n)
    out = np.zeros(int(dur * SR))
    for i in range(len(out)):
        out[i] = buf[i % n]
        buf[i % n] = 0.498 * (buf[i % n] + buf[(i + 1) % n])
    return out


def strum(chord=(40, 45, 50, 55, 59, 64), dur=2.5):
    out = np.zeros(int((dur + 0.2) * SR))
    for k, m in enumerate(chord):
        f = 440 * 2 ** ((m - 69) / 12)
        s = karplus(f, dur, seed=k)
        i = int(k * 0.025 * SR)
        out[i:i + len(s)] += s
    return out / (np.abs(out).max() + 1e-9) * 0.7


def render(out):
    ensure_fonts()
    segs, voice = plan()
    # the whispered takes run longer than the reference: start the bubble after "stopped smiling"
    pre = next(sg for sg in segs if sg["img"] == "S10")
    BUBBLE["t0"] = max(BUBBLE["t0"], pre["placed"][-1][1] + 0.45)
    imgs = {sg["img"]: load_img(os.path.join(B, "img", sg["img"] + ".png")) for sg in segs if sg["img"]}
    imgs[BUBBLE["img"]] = load_img(os.path.join(B, "img", BUBBLE["img"] + ".png"))
    # scene timeline (hard cuts like the reference)
    shots = []
    for k, sg in enumerate(segs):
        if sg["img"] is None:
            continue
        shots.append(dict(t0=0.0 if k == 0 else sg["start"] - 0.05, img=sg["img"]))
    shots.append(dict(t0=BUBBLE["t0"], img=BUBBLE["img"]))
    shots.sort(key=lambda s: s["t0"])
    for k, s in enumerate(shots):
        s["t1"] = shots[k + 1]["t0"] if k + 1 < len(shots) else BLACK_AT

    vw = VideoWriter(out + ".video.mp4", FPS)
    for f in range(int(TOTAL * FPS)):
        t = f / FPS
        c = vw.ctx()
        c.set_source_rgb(0, 0, 0)
        c.paint()
        if t < BLACK_AT:
            for s in shots:
                if s["t0"] <= t < s["t1"]:
                    draw_scene(c, imgs[s["img"]], (t - s["t0"]) / (s["t1"] - s["t0"]))
        # captions: current line until the next line starts (or briefly after it ends)
        cur = None
        for k, sg in enumerate(segs):
            nxt = segs[k + 1]["start"] if k + 1 < len(segs) else TOTAL + 1
            end = min(nxt, sg["placed"][-1][1] + 1.2)
            if sg["start"] - 0.05 <= t < end and not (BUBBLE["t0"] <= t < BUBBLE["t1"]):
                cur = sg
        if cur:
            if cur["img"] is None and t < BLACK_AT:
                pass
            else:
                draw_caption(c, cur["placed"], t, cur["hl"], cur["cy"])
        if BUBBLE["t0"] + 0.35 <= t < BUBBLE["t1"]:
            n = int((t - BUBBLE["t0"] - 0.35) / 0.045)
            draw_bubble_typed(c, BUBBLE["text"], n, BUBBLE["at"], BUBBLE["tail"])
        vw.write()
    vw.close()

    # ---------------- SFX bed (no music)
    N = int((TOTAL + 1) * SR)
    fx = np.zeros(N)

    def put(t, a, v):
        i = int(t * SR)
        if 0 <= i < N:
            fx[i:i + len(a)] += a[:N - i] * v

    def L(name):
        return realsfx.load(name)

    st = {sg["img"]: sg["start"] for sg in segs if sg["img"]}
    put(st["S2"] + 0.3, L("plop_01"), 0.10)                   # bathroom tap drip
    put(st["S2"] + 1.4, L("plop_02"), 0.08)
    for k in range(3):                                        # playground pointing/taunts
        put(st["S3"] + 0.2 + 0.35 * k, L("swish_%d" % (k + 2)), 0.10)
    put(st["S4"] + 0.4, L("tick"), 0.10)                      # photo frame tap
    for k, tt in enumerate((0.1, 0.25, 0.45)):                # coins in the jar
        put(st["S5"] + tt, L("ding_%d" % (k + 1)), 0.05)
    put(st["S5"] + 1.0, L("hit_01"), 0.12)                    # ring box snaps open
    # restaurant: soft room tone + occasional dish clinks
    room = realsfx.loop_to(L("bus_interior"), BLACK_AT - st["S6"] + 0.5) * 0.35
    tl = np.arange(len(room)) / SR
    room *= np.clip(tl / 0.6, 0, 1) * np.clip((len(room) / SR - tl) / 0.4, 0, 1)
    put(st["S6"], room, 0.12)
    for k, tt in enumerate([st["S6"] + 1.2, st["S6"] + 2.8, st["S7"] + 0.6, st["S8"] + 2.2]):
        put(tt, L("pop"), 0.08)
    put(st["S8"] - 0.1, L("air_hiss_2"), 0.10)                # door opens (draught)
    put(st["S8"] + 0.1, L("footstep_01"), 0.35)
    put(st["S8"] + 0.45, L("footstep_02"), 0.35)
    put(st["S8"] + 0.8, L("footstep_01"), 0.3)
    put(BUBBLE["t0"] + 0.3, L("pop"), 0.25)                   # bubble appears
    put(st["S12"] + 0.0, L("footstep_02"), 0.35)              # she walks away
    put(st["S12"] + 0.4, L("footstep_01"), 0.32)
    put(st["S12"] + 0.8, L("footstep_02"), 0.28)
    put(st["S12"] + 1.2, L("footstep_01"), 0.22)
    put(st["S12"] + 1.7, L("hit_03"), 0.12)                   # door closes
    street = realsfx.loop_to(L("bus_interior"), BLACK_AT - st["S14"]) * 0.6
    tl = np.arange(len(street)) / SR
    street *= np.clip(tl / 0.5, 0, 1) * np.clip((len(street) / SR - tl) / 0.3, 0, 1)
    put(st["S14"], street, 0.10)

    v = voice[:N] / (np.abs(voice).max() + 1e-9)
    mix = v * 0.9 + fx
    mix = np.tanh(mix * 1.05) / np.tanh(1.05)
    wav = out + ".wav"
    pcm = (np.clip(mix[:int(TOTAL * SR)], -1, 1) * 32767).astype(np.int16)
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    ln = ("loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:"
          "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:"
          "linear=true,aresample=44100").format(**m)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out + ".video.mp4", "-i", wav,
                    "-c:v", "copy", "-af", ln, "-ac", "2", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, "lines", [(round(sg["start"], 1), sg["img"]) for sg in segs])


if __name__ == "__main__":
    render(sys.argv[1])
