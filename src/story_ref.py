"""Reference-style story video: narrator + voiced character dialogue in speech bubbles,
Poppins captions, simple slow camera, black final card. NO music (added manually later).
Real sound effects underneath.

usage: python3 story_ref.py <story_key> <out.mp4>
"""
import os
import shutil
import subprocess
import sys
import wave

import cairo
import numpy as np

from common import W, H, VideoWriter, hex2rgb, rounded_rect, SR
from story_video import transcribe, align_script, find_cue, caption_chunks, norm, load_img
from stories import STORIES
import realsfx

FPS = 30
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
YELLOW = hex2rgb("#f7b733")
FONT = "Poppins"


def ensure_fonts():
    dst = os.path.expanduser("~/.fonts")
    src = os.path.join(ROOT, "assets", "fonts")
    if not os.path.exists(os.path.join(dst, "Poppins-SemiBold.ttf")):
        os.makedirs(dst, exist_ok=True)
        for f in os.listdir(src):
            if f.endswith(".ttf"):
                shutil.copy(os.path.join(src, f), dst)
        subprocess.run(["fc-cache", "-f"], check=False)


STORY = {
    "the_seat": dict(
        idx=1,
        voice_mp3="build/b6/voice/V1.mp3",
        img_dir="build/b8/img",
        # dialogue inserted AFTER the sentence ending with `after` (or BEFORE `before`)
        dialogue=[
            dict(after="sat down anyway.", clip="build/b8/voice/girl.mp3", text="Hope you don't mind!",
                 at=(300, 560), tail=(250, 690), pre=0.35, post=0.35,
                 sfx=[("air_hiss_1", -1.2, 0.35), ("footstep_01", -0.9, 0.5), ("footstep_02", -0.6, 0.5),
                      ("footstep_01", -0.3, 0.45)]),
            dict(after="on this bus.", clip="build/b8/voice/wife.mp3", text="Excuse me... is this seat taken?",
                 at=(720, 540), tail=(790, 690), pre=0.45, post=0.25,
                 sfx=[("footstep_02", -0.8, 0.4), ("footstep_01", -0.5, 0.4)]),
            dict(after="taken?", clip="build/b8/voice/young_man.mp3", text="Um... it is now.",
                 at=(330, 720), tail=(330, 840), pre=0.15, post=0.6, chain=True),
        ],
        pauses=[("so was his", 1.0)],
        scenes=[
            dict(cue="every morning", img="R1", z=(1.0, 1.06), f=(0.5, 0.55)),
            dict(cue="people thought", img="R2", z=(1.0, 1.05), f=(0.5, 0.5)),
            dict(cue="one day", img="R3", z=(1.0, 1.04), f=(0.5, 0.5)),
            dict(cue="he didn't say", img="R4", z=(1.06, 1.12), f=(0.5, 0.45)),
            dict(cue="fifty years", img="R5", z=(1.0, 1.04), f=(0.5, 0.5)),
            dict(cue="since she passed", img="R1", z=(1.18, 1.30), f=(0.5, 0.62)),
            dict(cue="the next morning", img="R6", z=(1.0, 1.06), f=(0.5, 0.6)),
            dict(cue="so was his", img=None),  # black final card
        ],
        ambience=[("bus_interior", 0.0, "so was his", 0.22),
                  ("rain_loop_2", "he didn't say", "fifty years", 0.16)],
        highlight={"seat", "rude.", "anyway.", "fifty", "wife", "empty.", "his."},
    ),
}


# ---------------------------------------------------------------- audio helpers
def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "1",
                          "-ar", str(SR), "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).astype(np.float64)
    return a


def rms(a):
    a = a[np.abs(a) > 0.02 * np.abs(a).max()]
    return np.sqrt((a ** 2).mean()) if len(a) else 1.0


def build_timeline(cfg, words, voice):
    """Insert dialogue clips + pauses into the narration. Returns words, voice, dialogue events."""
    inserts = []   # (time_in_original, gap_seconds, payload)
    nar_rms = rms(voice)
    for d in cfg["dialogue"]:
        if d.get("chain"):
            continue
        tail = d["after"].split()
        # locate end of the sentence
        idx = None
        for i in range(len(words)):
            seg = [norm(w[2]) for w in words[i:i + len(tail)]]
            if seg == [norm(x) for x in tail]:
                idx = i + len(tail) - 1
                break
        if idx is None:
            raise ValueError(d["after"])
        t_end = words[idx][1]
        t_next = words[idx + 1][0] if idx + 1 < len(words) else t_end + 0.3
        # chained follow-up lines
        group = [d]
        k = cfg["dialogue"].index(d) + 1
        while k < len(cfg["dialogue"]) and cfg["dialogue"][k].get("chain"):
            group.append(cfg["dialogue"][k])
            k += 1
        clips = []
        gap = 0.0
        for g in group:
            a = load_audio(os.path.join(ROOT, g["clip"]))
            a = a / (rms(a) + 1e-9) * nar_rms
            gap += g["pre"]
            clips.append((gap, a, g))
            gap += len(a) / SR + g["post"]
        inserts.append(((t_end + t_next) / 2, gap, clips))
    for phrase, secs in cfg["pauses"]:
        i = find_cue(words, phrase, 0)
        prev_end = words[i - 1][1] if i else 0
        inserts.append(((prev_end + words[i][0]) / 2, secs, []))
    inserts.sort(key=lambda x: x[0])
    # shift words
    new_words = []
    for a, b, w in words:
        sh = sum(g for t, g, _ in inserts if t <= a)
        new_words.append((a + sh, b + sh, w))
    # build voice + dialogue track
    pieces, last = [], 0
    events = []
    shift = 0.0
    for t, gap, clips in inserts:
        k = int(t * SR)
        pieces.append(voice[last:k])
        start = t + shift
        seg = np.zeros(int(gap * SR) + 1)
        for off, a, g in clips:
            i = int(off * SR)
            n = min(len(a), len(seg) - i)
            seg[i:i + n] += a[:n]
            events.append(dict(g, t0=start + off, t1=start + off + len(a) / SR))
        pieces.append(seg)
        last = k
        shift += gap
    pieces.append(voice[last:])
    return new_words, np.concatenate(pieces), events


# ---------------------------------------------------------------- drawing
def tw(c, s, size, weight=cairo.FONT_WEIGHT_BOLD):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight)
    c.set_font_size(size)
    return c.text_extents(s).x_advance


def draw_word(c, s, x, y, size, rgb, alpha, weight=cairo.FONT_WEIGHT_BOLD):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight)
    c.set_font_size(size)
    # soft shadow
    c.move_to(x + 2, y + 3)
    c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.55 * alpha)
    c.set_line_width(7)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.stroke_preserve()
    c.fill()
    c.move_to(x, y)
    c.text_path(s)
    c.set_source_rgba(*rgb, alpha)
    c.fill()


def draw_caption(c, chunk, t, hl, y=1350, size=58):
    lines, cur = [], []
    for wd in chunk:
        tr = " ".join(x[2] for x in cur + [wd])
        if tw(c, tr, size) > 860 and cur:
            lines.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    lines.append(cur)
    sp = tw(c, " ", size)
    y0 = y - (len(lines) - 1) * 38
    for li, ln in enumerate(lines):
        full = " ".join(x[2] for x in ln)
        x = W / 2 - tw(c, full, size) / 2
        for a, b, w in ln:
            vis = min(1.0, max(0.0, (t - a + 0.05) / 0.12))
            col = YELLOW if norm(w) in hl else (1, 1, 1)
            if vis > 0:
                draw_word(c, w, x, y0 + li * 76, size, col, vis)
            x += tw(c, w, size) + sp


def draw_bubble(c, s, at, tail, a, size=48):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        tr = (cur + " " + w).strip()
        if tw(c, tr, size, cairo.FONT_WEIGHT_NORMAL) > 520 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = tr
    lines.append(cur)
    bw = max(tw(c, ln, size, cairo.FONT_WEIGHT_NORMAL) for ln in lines) + 64
    bh = len(lines) * 64 + 44
    cx, cy = at
    x, y = cx - bw / 2, cy - bh / 2
    x = min(max(x, 30), W - 30 - bw)
    c.push_group()
    # shadow
    rounded_rect(c, x + 3, y + 5, bw, bh, 28)
    c.set_source_rgba(0, 0, 0, 0.18)
    c.fill()
    rounded_rect(c, x, y, bw, bh, 28)
    c.set_source_rgba(0.93, 0.92, 0.89, 0.97)
    c.fill()
    # tail toward speaker
    tx = min(max(tail[0], x + 40), x + bw - 40)
    c.move_to(tx - 16, y + bh - 2)
    c.line_to(tail[0], tail[1] - 30 if tail[1] - 30 > y + bh + 10 else y + bh + 30)
    c.line_to(tx + 16, y + bh - 2)
    c.close_path()
    c.fill()
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    for i, ln in enumerate(lines):
        ext = c.text_extents(ln)
        c.move_to(x + bw / 2 - ext.x_advance / 2, y + 22 + 48 + i * 64)
        c.set_source_rgb(0.2, 0.2, 0.22)
        c.show_text(ln)
    c.pop_group_to_source()
    c.paint_with_alpha(a)


def scene_draw(c, surf, p, z, f):
    iw, ih = surf.get_width(), surf.get_height()
    base = max(W / iw, H / ih)
    zoom = z[0] + (z[1] - z[0]) * p
    s = base * zoom
    cx = iw / 2 + (f[0] - 0.5) * iw * (zoom - 1) * 2
    cy = ih / 2 + (f[1] - 0.5) * ih * (zoom - 1) * 2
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


# ---------------------------------------------------------------- render
def render(key, out):
    ensure_fonts()
    cfg = STORY[key]
    st = STORIES[cfg["idx"] - 1]
    mp3 = os.path.join(ROOT, cfg["voice_mp3"])
    heard = transcribe(mp3, mp3.replace(".mp3", ".words.json"))
    words = align_script(st["narration"], heard)
    voice = load_audio(mp3)
    words, voice, events = build_timeline(cfg, words, voice)
    LEAD = 0.35
    words = [(a + LEAD, b + LEAD, w) for a, b, w in words]
    for e in events:
        e["t0"] += LEAD
        e["t1"] += LEAD
    total = words[-1][1] + 2.2
    hl = {norm(h) for h in cfg["highlight"]}

    def cue_t(ph):
        return words[find_cue(words, ph, 0)][0]

    scenes = []
    for k, sc in enumerate(cfg["scenes"]):
        t0 = 0.0 if k == 0 else cue_t(sc["cue"]) - 0.1
        scenes.append(dict(sc, t0=t0))
    for k, sc in enumerate(scenes):
        sc["t1"] = scenes[k + 1]["t0"] if k + 1 < len(scenes) else total
    imgs = {sc["img"]: load_img(os.path.join(ROOT, cfg["img_dir"], sc["img"] + ".png"))
            for sc in scenes if sc["img"]}
    chunks = caption_chunks(words)
    final_t = scenes[-1]["t0"] if scenes[-1]["img"] is None else None

    vw = VideoWriter(out + ".video.mp4", FPS)
    XF = 0.25
    for f in range(int(total * FPS)):
        t = f / FPS
        c = vw.ctx()
        c.set_source_rgb(0, 0, 0)
        c.paint()
        for sc in scenes:
            if sc["img"] is None or not (sc["t0"] - XF <= t < sc["t1"] + XF):
                continue
            a = 1.0 if t >= sc["t0"] or sc["t0"] == 0 else (t - sc["t0"] + XF) / XF
            p = min(1, max(0, (t - sc["t0"]) / max(0.1, sc["t1"] - sc["t0"])))
            c.push_group()
            scene_draw(c, imgs[sc["img"]], p, sc["z"], sc["f"])
            c.pop_group_to_source()
            if final_t is not None and t > final_t - XF and sc["t1"] >= final_t:
                a *= max(0.0, 1 - (t - (final_t - XF)) / (2 * XF))
            c.paint_with_alpha(max(0.0, min(1.0, a)))
        for e in events:
            if e["t0"] - 0.15 <= t < e["t1"] + 0.5:
                a = min(1.0, (t - e["t0"] + 0.15) / 0.15, (e["t1"] + 0.5 - t) / 0.2)
                draw_bubble(c, e["text"], e["at"], e["tail"], max(0.0, a))
        cur = None
        for ch in chunks:
            if ch[0][0] - 0.05 <= t:
                cur = ch
        if cur and t < cur[-1][1] + (2.5 if final_t and cur[0][0] >= final_t - 0.2 else 0.35):
            on_black = final_t is not None and t >= final_t
            draw_caption(c, cur, t, hl, y=(H / 2 if on_black else 1350), size=(64 if on_black else 58))
        vw.write()
    vw.close()

    # ---------------- audio: narration + dialogue + SFX (no music)
    N = int((total + 1) * SR)
    v = np.zeros(N)
    i0 = int(LEAD * SR)
    v[i0:i0 + len(voice)] = voice[:N - i0]
    v /= np.abs(v).max() + 1e-9
    fx = np.zeros(N)

    def tt(x):
        return x if isinstance(x, (int, float)) else cue_t(x) - 0.1

    for name, a_, b_, vol in cfg["ambience"]:
        a, b = tt(a_), tt(b_)
        seg = realsfx.loop_to(realsfx.load(name), b - a + 0.3, xfade=0.4)
        n = len(seg)
        tline = np.arange(n) / SR
        seg *= np.clip(tline / 0.5, 0, 1) * np.clip((n / SR - tline) / 0.35, 0, 1)
        i = int(a * SR)
        fx[i:i + n] += seg[:N - i] * vol
    for e in events:
        for name, off, vol in e.get("sfx", []):
            s = realsfx.load(name)
            i = int((e["t0"] + off) * SR)
            if i >= 0:
                fx[i:i + len(s)] += s[:N - i] * vol
    mix = v * 0.9 + fx * 0.9
    mix = np.tanh(mix * 1.05) / np.tanh(1.05)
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
                    "-c:v", "copy", "-af", ln, "-ac", "2", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, "duration", round(total, 2), "scenes", [(round(s["t0"], 1), s["img"]) for s in scenes],
          "dialogue", [(round(e["t0"], 1), e["text"]) for e in events])


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])
