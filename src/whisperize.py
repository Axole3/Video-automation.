"""Turn normal speech into a soft, breathy whisper (free, local).

WORLD vocoder: analyse pitch / spectral envelope / aperiodicity, then resynthesise with the voicing
replaced by breath noise. A small amount of the original voiced signal is blended back in (`breath`)
so words stay clear, like a real close-mic whisper rather than a robotic one.

usage: python3 whisperize.py in.(wav|mp3) out.wav [voiced_mix=0.18]
"""
import subprocess
import sys

import numpy as np
import pyworld as pw
import soundfile as sf

SR = 24000


def load(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f64le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float64).copy()


def whisper(x, voiced_mix=0.18):
    f0, t = pw.harvest(x, SR, frame_period=5.0)
    sp = pw.cheaptrick(x, f0, t, SR)
    ap = pw.d4c(x, f0, t, SR)
    # whisper: no pitch, fully aperiodic excitation; tilt the envelope a little brighter (breath)
    freqs = np.linspace(0, SR / 2, sp.shape[1])
    tilt = (1 + 0.6 * np.clip(freqs / 4000, 0, 1)) ** 2
    w = pw.synthesize(np.zeros_like(f0), sp * tilt, np.ones_like(ap), SR, 5.0)[:len(x)]
    w = np.pad(w, (0, max(0, len(x) - len(w))))
    # keep a hint of the soft voice underneath so it stays intelligible and human
    v = pw.synthesize(f0, sp, ap, SR, 5.0)[:len(x)]
    v = np.pad(v, (0, max(0, len(x) - len(v))))
    rms = lambda a: np.sqrt(np.mean(a ** 2) + 1e-12)
    w *= rms(x) / rms(w)
    v *= rms(x) / rms(v)
    out = (1 - voiced_mix) * w + voiced_mix * v
    return out / (np.abs(out).max() + 1e-9) * 0.8


if __name__ == "__main__":
    mix = float(sys.argv[3]) if len(sys.argv) > 3 else 0.18
    y = whisper(load(sys.argv[1]), mix)
    sf.write(sys.argv[2], y, SR)
