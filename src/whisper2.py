"""Natural-sounding whisper conversion (STFT based, free/local).

Keeps each frame's smoothed spectral envelope (cepstral liftering removes the pitch harmonics) and
drives it with noise instead of vocal-fold buzz - the way a real whisper sounds - then blends a
little of the soft original back in for warmth. Smoother than vocoder resynthesis (no buzzy/robotic
artefacts).  usage: python3 whisper2.py in out.wav [voice_mix=0.2]
"""
import subprocess
import sys

import numpy as np
import soundfile as sf

SR = 24000
N, HOP = 1024, 256


def load(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def stft(x):
    win = np.hanning(N)
    x = np.pad(x, (N, N))
    frames = np.lib.stride_tricks.sliding_window_view(x, N)[::HOP] * win
    return np.fft.rfft(frames, axis=1)


def istft(S, length):
    win = np.hanning(N)
    frames = np.fft.irfft(S, n=N, axis=1) * win
    out = np.zeros(HOP * (len(frames) - 1) + N)
    norm = np.zeros_like(out)
    for i, f in enumerate(frames):
        out[i * HOP:i * HOP + N] += f
        norm[i * HOP:i * HOP + N] += win ** 2
    out /= np.maximum(norm, 1e-6)
    return out[N:N + length]


def envelope(mag, lifter=40):
    """Cepstral smoothing: keep the vocal-tract shape, drop the harmonic comb (pitch)."""
    logm = np.log(mag + 1e-7)
    cep = np.fft.irfft(logm, axis=1)
    cep[:, lifter:-lifter] = 0
    return np.exp(np.fft.rfft(cep, axis=1).real[:, :mag.shape[1]])


def whisper(x, voice_mix=0.2, seed=3):
    S = stft(x)
    mag = np.abs(S)
    env = envelope(mag)
    rng = np.random.default_rng(seed)
    phase = np.exp(1j * rng.uniform(0, 2 * np.pi, S.shape))
    f = np.linspace(0, SR / 2, S.shape[1])
    breath = (0.55 + 0.45 * np.clip(f / 3500, 0, 1.4))          # whispers are breathier / brighter
    w = istft(env * breath * phase, len(x))
    rms = lambda a: np.sqrt(np.mean(a ** 2) + 1e-12)
    w *= rms(x) / rms(w)
    y = (1 - voice_mix) * w + voice_mix * x
    return y / (np.abs(y).max() + 1e-9) * 0.8


if __name__ == "__main__":
    mix = float(sys.argv[3]) if len(sys.argv) > 3 else 0.2
    sf.write(sys.argv[2], whisper(load(sys.argv[1]), mix), SR)
