"""Assemble a narrated toy-animation story video from AI scene images + narration audio.

usage: python3 story_video.py <story_index 1-10> <out.mp4>
expects build/b6/img/S{i}-{j}.png and build/b6/voice/V{i}.mp3
"""
import json
import math
import os
import re
import subprocess
import sys

import cairo
import numpy as np

from common import (W, H, VideoWriter, Mixer, mux, text, text_width, rounded_rect, hex2rgb,
                    pluck, pad, midi, SR)
from stories import STORIES

FPS = 30
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "b6")
YELLOW = hex2rgb("#ffc93c")
TAIL = 3.2      # seconds of end card after the narration

# scene cues: (phrase that starts the scene, image number). "END" = after narration.
CUES = {
    1: [("every morning", 1), ("people thought", 2), ("one day", 3), ("he didn't say", 4),
        ("fifty years", 5), ("the next morning", 6)],
    2: [("every day", 1), ("the other kids", 2), ("so he started", 3), ("years later", 4),
        ("the same three", 5), ("his dad never", 6)],
    3: [("his dad never", 1), ("so he stopped", 2), ("on graduation", 3), ("after the show", 4),
        ("his dad had", 6), ("he just watched", 5)],
    4: [("every evening", 1), ("that's when", 2), ("then one evening", 3), ("max waited anyway", 4),
        ("today the door", 5), ("it wasn't him", 6)],
    5: [("he'd been", 1), ("she married", 2), ("he wrote", 3), ("everyone cried", 4),
        ("nobody noticed", 5), ("END", 6)],
    6: [("he found", 1), ("exactly what", 2), ("he walked", 3), ("the rich man", 4),
        ("he said thank", 5), ("his mom asked", 6)],
    7: [("he delivered", 1), ("big houses", 2), ("nobody looked", 3), ("at midnight", 4),
        ("his daughter", 5), ("he made fourteen", 6)],
    8: [("every sunday", 1), ("and every sunday", 2), ("he told her", 3), ("he always said", 4),
        ("she always said", 5), ("he forgot", 6)],
    9: [("when he was", 1), ("and she always", 2), ("her phone", 3), ("today he's", 4),
        ("she found", 5), ("he never came", 6)],
    10: [("every time", 1), ("so her mom", 2), ("she never listened", 3), ("one morning", 4),
         ("then none", 5), ("she listens", 6)],
}
# speech bubbles: image number -> text (shown while that image is on screen)
BUBBLES = {
    1: {4: "That was her seat."},
    3: {4: "Your dad never missed one."},
    6: {4: "Don't spend it all at once, kid."},
    8: {4: "You sound just like my daughter.", 5: "I get that a lot."},
    9: {2: "Ten more minutes."},
}
HIGHLIGHT = {
    1: {"seat", "rude", "fifty", "wife", "empty.", "his."},
    2: {"note", "laughed.", "hundreds", "three", "write.", "notes."},
    3: {"single", "nights.", "empty", "ten", "never", "back,"},
    4: {"six,", "eleven", "didn't", "anyway.", "wagging.", "new"},
    5: {"seventh", "best", "speech", "cried.", "groom."},
    6: {"four", "hundred", "medicine.", "one", "dollar.", "nowhere.", "wallet."},
    7: {"fourteen", "midnight,", "cupcake.", "birthday", "own."},
    8: {"wrong", "number.", "daughter,", "her.", "stranger.", "dad"},
    9: {"ten", "minutes.", "years.", "moving", "game."},
    10: {"decline.", "voice", "notes", "three", "hundred", "twelve."},
}
FINAL = {
    1: "The next morning, the seat was empty.\nSo was his.",
    2: "He learned to write...\njust for those notes.",
    3: "He never missed a single show.",
    4: "It wasn't him.",
    5: "He never once looked at the groom.",
    6: "He never told her about the wallet.",
    7: "Fourteen happy kids.\nJust not his own.",
    8: "Just to hear her dad\ntalk about her.",
    9: "Ten more minutes.",
    10: "All three hundred and twelve.",
}


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace("’", "'"))


def transcribe(mp3, cache):
    if os.path.exists(cache):
        return json.load(open(cache))
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", mp3, "-f", "f32le", "-ac", "1",
                          "-ar", "16000", "-"], capture_output=True).stdout
    segs, _ = m.transcribe(np.frombuffer(raw, np.float32), word_timestamps=True)
    words = [(float(w.start), float(w.end), w.word.strip()) for s in segs for w in s.words]
    json.dump(words, open(cache, "w"))
    return words


def align_script(script, heard):
    """Give every script word a time by aligning to whisper's words (keeps script spelling)."""
    sw = script.split()
    out = []
    hi = 0
    for k, w in enumerate(sw):
        nw = norm(w)
        best = None
        for j in range(hi, min(hi + 6, len(heard))):
            if norm(heard[j][2]) == nw or (nw and norm(heard[j][2]).startswith(nw[:4])):
                best = j
                break
        if best is not None:
            out.append((heard[best][0], heard[best][1], w))
            hi = best + 1
        else:
            prev = out[-1][1] if out else 0.0
            nxt = heard[hi][0] if hi < len(heard) else prev + 0.35
            out.append((prev, max(prev + 0.15, min(nxt, prev + 0.4)), w))
    return out


def find_cue(words, phrase, start_idx):
    ph = [norm(x) for x in phrase.split()]
    for i in range(start_idx, len(words)):
        if all(i + k < len(words) and norm(words[i + k][2]) == ph[k] for k in range(len(ph))):
            return i
    raise ValueError(f"cue not found: {phrase}")


def caption_chunks(words):
    """Split at sentence ends (and commas when the piece is long), then into balanced
    chunks of at most 6 words, so no caption mixes two sentences or leaves an orphan word."""
    pieces, cur = [], []
    for w in words:
        cur.append(w)
        end = w[2][-1] in ".?!"
        comma = w[2][-1] == "," and len(cur) >= 3
        if end or comma:
            pieces.append(cur)
            cur = []
    if cur:
        pieces.append(cur)
    chunks = []
    for p in pieces:
        n = max(1, -(-len(p) // 6))
        size = -(-len(p) // n)
        for i in range(0, len(p), size):
            chunks.append(p[i:i + size])
    return chunks


def load_img(path):
    s = cairo.ImageSurface.create_from_png(path)
    return s


def draw_scene(c, surf, t_in, dur, k, alpha=1.0):
    iw, ih = surf.get_width(), surf.get_height()
    base = max(W / iw, H / ih)
    p = min(1.0, max(0.0, t_in / max(dur, 0.1)))
    p = p * p * (3 - 2 * p) * 0.6 + p * 0.4
    zoom = base * (1.04 + 0.08 * p if k % 2 == 0 else 1.12 - 0.08 * p)
    dx = (k % 3 - 1) * 18 * (p - 0.5)
    c.save()
    c.translate(W / 2 + dx, H / 2)
    c.scale(zoom, zoom)
    c.translate(-iw / 2, -ih / 2)
    c.set_source_surface(surf, 0, 0)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint_with_alpha(alpha)
    c.restore()


def bubble(c, s, cx, cy, a):
    size = 44
    lines = []
    cur = ""
    for w in s.split():
        tr = (cur + " " + w).strip()
        if text_width(c, tr, size, "Inter") > 560 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = tr
    lines.append(cur)
    bw = max(text_width(c, ln, size, "Inter") for ln in lines) + 70
    bh = len(lines) * 58 + 44
    x, y = cx - bw / 2, cy - bh / 2
    c.push_group()
    rounded_rect(c, x, y, bw, bh, 30)
    c.set_source_rgba(1, 1, 1, 0.95)
    c.fill()
    c.move_to(cx - 18, y + bh - 2)
    c.line_to(cx - 40, y + bh + 34)
    c.line_to(cx + 14, y + bh - 2)
    c.close_path()
    c.fill()
    for i, ln in enumerate(lines):
        text(c, ln, cx, y + 22 + 29 + i * 58, size, (0.12, 0.12, 0.14), font="Inter")
    c.pop_group_to_source()
    c.paint_with_alpha(a)


def draw_caption(c, chunk, t, hl):
    size = 62
    line = " ".join(w for _, _, w in chunk)
    # wrap to <= 2 lines
    lines, cur = [], []
    for wd in chunk:
        tr = " ".join(x[2] for x in cur + [wd])
        if text_width(c, tr, size, "Inter") > 900 and cur:
            lines.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    lines.append(cur)
    y0 = 1390 - (len(lines) - 1) * 40
    for li, ln in enumerate(lines):
        full = " ".join(x[2] for x in ln)
        x = W / 2 - text_width(c, full, size, "Inter") / 2
        for (a, b, w) in ln:
            ww = text_width(c, w, size, "Inter")
            vis = min(1.0, max(0.0, (t - a + 0.08) / 0.12))
            col = YELLOW if norm(w) in {norm(h) for h in hl} else (1, 1, 1)
            if vis > 0:
                text(c, w, x + ww / 2, y0 + li * 80, size, col, font="Inter", stroke=9,
                     alpha=vis)
            x += ww + text_width(c, " ", size, "Inter")


def sad_piano(mx, total, seed=0):
    """Soft minor-key piano arpeggios with a pad, ~66 bpm."""
    progs = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    beat = 60 / 66
    t = 0.0
    bar = 0
    while t < total:
        ch = progs[(bar + seed) % 4]
        mx.add(t, pad([midi(n) for n in ch], min(beat * 4 + 0.5, total - t + 0.5), vol=0.07), 1.0)
        mx.add(t, pluck(midi(ch[0] - 12), 2.5, 0.5), 0.22)
        pattern = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24, ch[2] + 12, ch[1] + 12]
        for k, n in enumerate(pattern):
            tt = t + k * beat / 2
            if tt < total - 0.3:
                mx.add(tt, pluck(midi(n), 1.6, 0.35), 0.10 + (0.03 if k == 0 else 0))
        t += beat * 4
        bar += 1


def render(idx, out):
    st = STORIES[idx - 1]
    mp3 = os.path.join(ROOT, "voice", f"V{idx}.mp3")
    heard = transcribe(mp3, os.path.join(ROOT, "voice", f"V{idx}.words.json"))
    words = align_script(st["narration"], heard)
    narr_end = words[-1][1]
    total = narr_end + 0.6 + TAIL
    LEAD = 0.4  # narration starts slightly after frame 0
    # scene schedule
    sched = []
    wi = 0
    for phrase, img in CUES[idx]:
        if phrase == "END":
            sched.append((narr_end + LEAD + 0.15, img))
            continue
        wi = find_cue(words, phrase, wi)
        sched.append((0.0 if not sched else words[wi][0] + LEAD - 0.15, img))
    sched_end = [s[0] for s in sched[1:]] + [total]
    imgs = {img: load_img(os.path.join(ROOT, "img", f"S{idx}-{img}.png")) for _, img in sched}
    chunks = caption_chunks([(a + LEAD, b + LEAD, w) for a, b, w in words])
    hl = HIGHLIGHT.get(idx, set())
    final_t = narr_end + LEAD + 0.6

    vw = VideoWriter(out + ".video.mp4", FPS)
    n = int(total * FPS)
    XF = 0.4
    for f in range(n):
        t = f / FPS
        c = vw.ctx()
        c.set_source_rgb(0, 0, 0)
        c.paint()
        for k, ((t0, img), t1) in enumerate(zip(sched, sched_end)):
            if t0 - XF <= t < t1 + XF:
                a = 1.0
                if t < t0:
                    a = (t - (t0 - XF)) / XF
                if a > 0:
                    draw_scene(c, imgs[img], t - t0 + XF, t1 - t0 + 2 * XF, k, a)
        # vignette
        g = cairo.RadialGradient(W / 2, H / 2, 500, W / 2, H / 2, 1250)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
        c.set_source(g)
        c.paint()
        # bubble
        for (t0, img), t1 in zip(sched, sched_end):
            b = BUBBLES.get(idx, {}).get(img)
            if b and t0 + 0.3 <= t < t1 - 0.1:
                a = min(1, (t - t0 - 0.3) / 0.25, (t1 - 0.1 - t) / 0.25)
                bubble(c, b, W / 2 + 60, 470, a)
        # captions (hidden once the final card starts)
        if t < final_t:
            cur = None
            for ch in chunks:
                if ch[0][0] - 0.05 <= t:
                    cur = ch
            if cur and t < cur[-1][1] + 0.35:
                draw_caption(c, cur, t, hl)
        # final card
        if t >= final_t:
            a = min(1.0, (t - final_t) / 0.8)
            c.set_source_rgba(0, 0, 0, 0.88 * a)
            c.paint()
            lines = FINAL[idx].split("\n")
            for i, ln in enumerate(lines):
                parts = ln.split()
                size = min(70, 70 * 940 / text_width(c, ln, 70, "Inter"))
                x = W / 2 - text_width(c, ln, size, "Inter") / 2
                for p in parts:
                    ww = text_width(c, p, size, "Inter")
                    col = YELLOW if norm(p) in {norm(h) for h in hl} else (1, 1, 1)
                    text(c, p, x + ww / 2, 900 + (i - (len(lines) - 1) / 2) * 92, size, col,
                         font="Inter", alpha=a)
                    x += ww + text_width(c, " ", size, "Inter")
            if t > final_t + 1.0:
                b = min(1.0, (t - final_t - 1.0) / 0.6)
                text(c, "Follow for more stories", W / 2, 1180, 40, (1, 1, 1), font="Inter",
                     alpha=0.7 * b)
        vw.write()
    vw.close()

    # audio: narration + quiet sad piano, ducked under the voice
    mx = Mixer(total + 2)
    sad_piano(mx, total, seed=idx)
    music = mx.buf.copy()
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", mp3, "-f", "f32le", "-ac", "1",
                          "-ar", str(SR), "-"], capture_output=True).stdout
    voice = np.frombuffer(raw, np.float32).astype(np.float64)
    voice = voice / (np.abs(voice).max() + 1e-9)
    env = np.zeros_like(music)
    i0 = int(LEAD * SR)
    v = np.zeros_like(music)
    v[i0:i0 + len(voice)] = voice[:len(v) - i0]
    # duck music while speaking (smoothed envelope)
    k = int(0.25 * SR)
    cs = np.concatenate([[0.0], np.cumsum(np.abs(v))])
    lo = np.clip(np.arange(len(v)) - k // 2, 0, len(v))
    hi_ = np.clip(np.arange(len(v)) + k // 2, 0, len(v))
    pw = (cs[hi_] - cs[lo]) / k
    duck = 1 - 0.55 * np.clip(pw / 0.05, 0, 1)
    mixbuf = music * duck * 0.9 + v * 0.9
    mx.buf = mixbuf
    mx.save(out + ".wav", total)
    mux(out + ".video.mp4", out + ".wav", out)
    print(out, "duration", round(total, 2), "scenes", [(round(a, 1), b) for a, b in sched])


if __name__ == "__main__":
    render(int(sys.argv[1]), sys.argv[2])
