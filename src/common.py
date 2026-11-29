"""Shared helpers: cairo frame writer -> ffmpeg, procedural audio synth, text drawing."""
import math
import subprocess
import wave

import cairo
import numpy as np

W, H = 1080, 1920
SR = 44100
FONT_BLACK = "Inter Display Black"
FONT_BOLD = "Inter"


# ---------------------------------------------------------------- video
class VideoWriter:
    def __init__(self, path, fps=60):
        self.path = path
        self.fps = fps
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
             "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
             "-c:v", "libx264", "-preset", "medium", "-crf", "19",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", path],
            stdin=subprocess.PIPE)

    def ctx(self):
        return cairo.Context(self.surface)

    def write(self):
        self.surface.flush()
        self.proc.stdin.write(bytes(self.surface.get_data()))

    def close(self):
        self.proc.stdin.close()
        self.proc.wait()


def mux(video, audio, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", audio,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out], check=True)


# ---------------------------------------------------------------- text
def text(c, s, x, y, size, rgb=(1, 1, 1), font=FONT_BLACK, align="center",
         stroke=0, stroke_rgb=(0, 0, 0), alpha=1.0, vref=None):
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    ext = c.text_extents(s)
    if align == "center":
        x0 = x - (ext.width / 2 + ext.x_bearing)
    elif align == "right":
        x0 = x - ext.x_advance
    else:
        x0 = x
    vext = c.text_extents(vref) if vref else ext
    y0 = y - (vext.height / 2 + vext.y_bearing)  # y is vertical centre
    c.move_to(x0, y0)
    c.text_path(s)
    if stroke:
        c.set_source_rgba(*stroke_rgb, alpha)
        c.set_line_width(stroke)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke_preserve()
    c.set_source_rgba(*rgb, alpha)
    c.fill()
    return ext


def text_width(c, s, size, font=FONT_BLACK):
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    return c.text_extents(s).x_advance


def rounded_rect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def ease_out_back(t):
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


# ---------------------------------------------------------------- audio
class Mixer:
    def __init__(self, seconds):
        self.buf = np.zeros(int(seconds * SR) + SR, dtype=np.float64)

    def add(self, t, samples, vol=1.0):
        i = int(t * SR)
        if i < 0 or i >= len(self.buf):
            return
        n = min(len(samples), len(self.buf) - i)
        self.buf[i:i + n] += samples[:n] * vol

    def save(self, path, seconds=None):
        b = self.buf if seconds is None else self.buf[:int(seconds * SR)]
        peak = np.max(np.abs(b)) or 1
        b = np.tanh(b / peak * 1.4) / np.tanh(1.4) * 0.89  # soft limiter
        # fade out last 30ms to avoid click
        f = int(0.03 * SR)
        b[-f:] *= np.linspace(1, 0, f)
        pcm = (b * 32767).astype(np.int16)
        stereo = np.repeat(pcm[:, None], 2, axis=1)
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(stereo.tobytes())


def _t(dur):
    return np.arange(int(dur * SR)) / SR


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def pluck(freq, dur=0.6, bright=1.0):
    """Piano / marimba-ish tone."""
    t = _t(dur)
    s = np.zeros_like(t)
    for k, a in enumerate([1, 0.55 * bright, 0.3 * bright, 0.16 * bright, 0.08 * bright], 1):
        s += a * np.sin(2 * np.pi * freq * k * t) * np.exp(-t * (3.5 + 2.2 * k))
    att = np.minimum(1, t / 0.004)
    return s * att * 0.5


def bell(freq, dur=1.6):
    t = _t(dur)
    s = np.zeros_like(t)
    for ratio, a, d in [(1, 1, 2.2), (2.0, 0.5, 3), (2.76, 0.45, 4), (5.4, 0.25, 6), (8.93, 0.12, 9)]:
        s += a * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t * d)
    return s * np.minimum(1, t / 0.002) * 0.35


def noise_burst(dur=0.25, decay=18, lp=0.0, seed=0):
    rng = np.random.default_rng(seed)
    t = _t(dur)
    n = rng.uniform(-1, 1, len(t))
    if lp > 0:  # one-pole low-pass
        out = np.empty_like(n)
        acc = 0.0
        for i, v in enumerate(n):
            acc += lp * (v - acc)
            out[i] = acc
        n = out
    return n * np.exp(-t * decay)


def kick(dur=0.35):
    t = _t(dur)
    f = 45 + 110 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 9) * 0.9


def hat(dur=0.06, seed=1):
    rng = np.random.default_rng(seed)
    t = _t(dur)
    n = rng.uniform(-1, 1, len(t))
    n = np.diff(n, prepend=0)  # crude high-pass
    return n * np.exp(-t * 70) * 0.25


def snare(dur=0.22, seed=2):
    t = _t(dur)
    return noise_burst(dur, 16, seed=seed) * 0.5 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25) * 0.4


def tick(seed=3):
    import realsfx
    if realsfx.available():
        return realsfx.tick(seed)
    t = _t(0.05)
    return (np.sin(2 * np.pi * 2200 * t) * 0.6 + hat(0.05, seed) * 2) * np.exp(-t * 90)


def whoosh(dur=0.5, rising=True, seed=4):
    import realsfx
    if realsfx.available():
        return realsfx.whoosh(dur, rising, seed)
    rng = np.random.default_rng(seed)
    t = _t(dur)
    n = rng.uniform(-1, 1, len(t))
    # sweep low-pass coefficient
    coef = np.linspace(0.02, 0.5, len(t)) if rising else np.linspace(0.5, 0.02, len(t))
    out = np.empty_like(n)
    acc = 0.0
    for i in range(len(n)):
        acc += coef[i] * (n[i] - acc)
        out[i] = acc
    env = np.sin(np.pi * t / dur) ** 2
    return out * env * 0.8


def pad(freqs, dur, vol=0.12):
    """Soft detuned saw-ish pad chord."""
    t = _t(dur)
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.4, 0.4):
            ff = f + det
            for k in range(1, 6):
                s += np.sin(2 * np.pi * ff * k * t) / k
    env = np.minimum(1, t / 0.4) * np.minimum(1, (dur - t) / 0.4)
    return s * env * vol / len(freqs)


def bass(freq, dur):
    t = _t(dur)
    s = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    return s * np.minimum(1, t / 0.01) * np.exp(-t * 3) * 0.5
