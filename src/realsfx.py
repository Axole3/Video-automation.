"""Real recorded sound effects (CC0, see assets/sfx/CREDITS.md).

Every function returns a mono float64 array at common.SR, ready for Mixer.add().
"""
import functools
import os
import wave

import numpy as np

SR = 44100
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sfx")


def available():
    return os.path.isdir(DIR) and os.path.exists(os.path.join(DIR, "tick.wav"))


@functools.lru_cache(maxsize=None)
def load(name):
    with wave.open(os.path.join(DIR, name + ".wav")) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    # trim leading silence so hits land exactly on their timestamp
    nz = np.flatnonzero(np.abs(a) > 0.02 * (np.abs(a).max() + 1e-9))
    if len(nz):
        a = a[max(0, nz[0] - 40):]
    peak = np.abs(a).max() or 1.0
    return a / peak


def _pick(prefix, ids, seed):
    return load(f"{prefix}{ids[seed % len(ids)]}")


def _resample(a, rate):
    """Play back at `rate` x speed (rate < 1: slower and lower)."""
    idx = np.arange(0, len(a) - 1, rate)
    return np.interp(idx, np.arange(len(a)), a)


def _fade(a, fin=0.004, fout=0.03):
    a = a.copy()
    n1, n2 = int(fin * SR), int(fout * SR)
    if n1 and len(a) > n1:
        a[:n1] *= np.linspace(0, 1, n1)
    if n2 and len(a) > n2:
        a[-n2:] *= np.linspace(1, 0, n2)
    return a


def loop_to(a, dur, xfade=0.25):
    """Seamlessly loop a sample to `dur` seconds with crossfades."""
    n = int(dur * SR)
    if len(a) >= n:
        return a[:n].copy()
    xf = int(xfade * SR)
    out = np.zeros(n)
    pos = 0
    ramp_in = np.linspace(0, 1, xf)
    while pos < n:
        seg = a.copy()
        seg[:xf] *= ramp_in
        seg[-xf:] *= ramp_in[::-1]
        m = min(len(seg), n - pos)
        out[pos:pos + m] += seg[:m]
        pos += len(a) - xf
    return out


# ------------------------------------------------------------------ public sounds
def tick(seed=0):
    return load("tick") * 0.9


def whoosh(dur=0.5, rising=True, seed=0):
    s = _pick("swish_", list(range(1, 14)), seed)
    if dur >= 0.6:
        s = _resample(s, 0.55)       # bigger, deeper swoosh for intro/transition swells
    elif dur >= 0.4:
        s = _resample(s, 0.75)
    return _fade(s) * 0.8


def splash(dur=0.9, seed=5):
    big = ["01", "05", "07", "11", "04"]
    small = ["02", "03", "08", "12", "13"]
    s = _pick("splash_", big if dur >= 0.8 else small, seed)
    return _fade(s) * 0.9


def bubble(seed=0):
    return _pick("bubble_", ["01", "02", "03"], seed) * 0.7


def plop(seed=0):
    return _pick("plop_", ["01", "02"], seed) * 0.6


def pour(dur, seed=0):
    """Continuous pouring water: two steady stream recordings layered."""
    a = loop_to(load("pour_a"), dur + 0.3)
    b = loop_to(load("pour_b"), dur + 0.3)
    if seed % 2:
        a, b = b, a
    mix = a * 0.75 + b * 0.6
    t = np.arange(len(mix)) / SR
    env = np.minimum(1, t / 0.12) * np.clip((dur + 0.3 - t) / 0.35, 0, 1)
    return mix * env * 0.8


def ding(seed=0):
    return _pick("ding_", [1, 2, 3], seed) * 0.8


def hit(seed=0):
    return _pick("hit_", ["01", "03"], seed) * 0.7
