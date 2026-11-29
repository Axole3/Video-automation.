"""A nicer synthetic piano (inharmonic partials, hammer noise, per-partial decay) plus reverb."""
import functools

import numpy as np
from scipy.signal import fftconvolve

SR = 44100


@functools.lru_cache(maxsize=256)
def _note(freq, dur, vel):
    t = np.arange(int(dur * SR)) / SR
    B = 0.0004                       # string inharmonicity
    s = np.zeros_like(t)
    for k in range(1, 9):
        fk = freq * k * np.sqrt(1 + B * k * k)
        if fk > 16000:
            break
        amp = (1.0 / k ** 1.1) * (0.6 + 0.4 * vel)
        decay = 1.2 + 0.9 * k + freq / 600
        # two slightly detuned strings per partial -> natural beating
        s += amp * np.exp(-t * decay) * (np.sin(2 * np.pi * fk * t) +
                                         0.6 * np.sin(2 * np.pi * fk * 1.0012 * t + 0.4))
    # soft hammer thump
    rng = np.random.default_rng(int(freq))
    ham = rng.uniform(-1, 1, int(0.012 * SR)) * np.linspace(1, 0, int(0.012 * SR)) * 0.08 * vel
    s[:len(ham)] += ham
    att = np.minimum(1, t / 0.003)
    rel = np.clip((dur - t) / 0.25, 0, 1)
    out = s * att * rel
    return out / (np.abs(out).max() + 1e-9) * (0.35 + 0.65 * vel)


def note(freq, dur=2.5, vel=0.6):
    return _note(round(float(freq), 3), round(float(dur), 2), round(float(vel), 2)).copy()


@functools.lru_cache(maxsize=4)
def _ir(seconds=2.6, seed=3):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.normal(0, 1, n) * np.exp(-t * 3.2)
    # darker tail: simple one-pole low-pass
    a = 0.35
    for i in range(1, n):
        ir[i] = ir[i - 1] + a * (ir[i] - ir[i - 1])
    ir[0] = 1.0
    return ir / np.sqrt((ir ** 2).sum())


def reverb(x, wet=0.35, seconds=2.6):
    y = fftconvolve(x, _ir(seconds))[:len(x)]
    y *= np.abs(x).max() / (np.abs(y).max() + 1e-9)
    return x * (1 - wet) + y * wet
