"""True whisper (no voiced speech at all), built to sound natural rather than robotic.

Vocal-fold buzz is what makes speech sound like talking. Here every voiced stretch is replaced by
breath noise shaped by that moment's vocal tract (LPC filter, time-domain overlap-add, so no phasey
STFT smearing), while consonants and breaths that were already unvoiced are kept untouched.
usage: python3 whisper3.py in out.wav [keep=0.0]   (keep = share of original voice left in, 0 = pure whisper)
"""
import subprocess
import sys

import numpy as np
import pyworld as pw
import soundfile as sf
from scipy.signal import lfilter
from scipy.linalg import solve_toeplitz

SR = 24000
WIN, HOP, ORDER = 720, 240, 28            # 30 ms frames, 10 ms hop


def load(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def lpc(frame, order=ORDER):
    r = np.correlate(frame, frame, "full")[len(frame) - 1:len(frame) + order]
    if r[0] <= 1e-10:
        return np.r_[1.0, np.zeros(order)], 0.0
    r[0] *= 1.0001
    a = solve_toeplitz(r[:-1], -r[1:])
    err = max(r[0] + np.dot(a, r[1:]), 1e-12)
    return np.r_[1.0, a], err


def whisper(x, keep=0.0, seed=7):
    pre = lfilter([1, -0.92], [1], x)                       # pre-emphasis so LPC sees the upper formants
    rng = np.random.default_rng(seed)
    win = np.hanning(WIN)
    out = np.zeros(len(x) + WIN)
    nrm = np.zeros(len(x) + WIN)
    for s in range(0, len(x) - WIN, HOP):
        fr = pre[s:s + WIN] * win
        a, err = lpc(fr)
        noise = rng.standard_normal(WIN)
        y = lfilter([1], a, noise) * np.sqrt(err / WIN)
        y *= win
        out[s:s + WIN] += y * win
        nrm[s:s + WIN] += win ** 2
    wh = lfilter([1], [1, -0.92], out[:len(x)] / np.maximum(nrm[:len(x)], 1e-6))
    # voiced mask (5 ms), smoothed, so only buzzing parts are swapped for breath
    f0, t = pw.harvest(x, SR, frame_period=5.0)
    m = np.interp(np.arange(len(x)) / SR, t, (f0 > 0).astype(float))
    k = int(0.02 * SR)
    m = np.convolve(m, np.ones(k) / k, "same")
    # match loudness of the original in each short stretch
    def env(a):
        return np.sqrt(np.convolve(a * a, np.ones(k) / k, "same") + 1e-10)
    wh *= env(x) / env(wh) * 0.85
    y = m * ((1 - keep) * wh + keep * x) + (1 - m) * x
    return y / (np.abs(y).max() + 1e-9) * 0.8


if __name__ == "__main__":
    keep = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    sf.write(sys.argv[2], whisper(load(sys.argv[1]), keep), SR)
