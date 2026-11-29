"""Reusable audio beds and textures for batch 3."""
import numpy as np
from scipy.signal import lfilter

from common import SR, kick, hat, snare, bass, pad, midi, pluck
import realsfx

REAL = realsfx.available()


def music_bed(mx, start, end, bpm=100, prog=(57, 53, 48, 55), minor=True, vol=1.0,
              drums=True, chords_on=True):
    beat = 60 / bpm
    third = 3 if minor else 4
    n = int((end - start) / beat)
    for b in range(n):
        tb = start + b * beat
        bar = (b // 4) % len(prog)
        root = prog[bar]
        if drums:
            if b % 2 == 0:
                mx.add(tb, kick(), 0.45 * vol)
            else:
                mx.add(tb, snare(), 0.16 * vol)
            mx.add(tb + beat / 2, hat(), 0.35 * vol)
        mx.add(tb, bass(midi(root - 12), beat * 0.95), 0.45 * vol)
        if chords_on and b % 4 == 0:
            ch = [root, root + third, root + 7]
            mx.add(tb, pad([midi(x) for x in ch], min(beat * 4, end - tb)), 0.5 * vol)
        if b % 2 == 1:
            arp = [root + 12, root + 12 + third, root + 19, root + 24][(b // 2) % 4]
            mx.add(tb, pluck(midi(arp), 0.35, 0.5), 0.12 * vol)


def filtered_noise(dur, coef=0.08, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.uniform(-1, 1, int(dur * SR))
    return lfilter([coef], [1, coef - 1], n)


def pour_sound(dur, seed=0):
    """Continuous liquid pour: band-limited noise with bubbly amplitude wobble."""
    if REAL:
        return realsfx.pour(dur, seed)
    t = np.arange(int(dur * SR)) / SR
    lo = filtered_noise(dur, 0.06, seed)
    hi = filtered_noise(dur, 0.35, seed + 1) - filtered_noise(dur, 0.08, seed + 2)
    wob = 0.7 + 0.3 * np.sin(2 * np.pi * 7.3 * t) * np.sin(2 * np.pi * 1.7 * t)
    env = np.minimum(1, t / 0.15) * np.minimum(1, (dur - t) / 0.25)
    return (lo * 3 + hi * 1.2) * wob * env * 0.6


def bloop(freq=500, dur=0.12):
    if REAL:
        k = int(freq) % 5
        return realsfx.bubble(k) if k < 3 else realsfx.plop(k)
    t = np.arange(int(dur * SR)) / SR
    f = freq * (1 + 1.5 * t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30) * 0.5


def splash(dur=0.9, seed=5):
    if REAL:
        return realsfx.splash(dur, seed)
    t = np.arange(int(dur * SR)) / SR
    n = filtered_noise(dur, 0.25, seed)
    return n * np.exp(-t * 5) * 2.2


def riser(dur=1.5):
    t = np.arange(int(dur * SR)) / SR
    f = 200 * (4 ** (t / dur))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 + filtered_noise(dur, 0.3) * 0.6
    return s * (t / dur) ** 2


def boom(dur=1.2):
    t = np.arange(int(dur * SR)) / SR
    f = 30 + 80 * np.exp(-t * 8)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3) * 1.0
