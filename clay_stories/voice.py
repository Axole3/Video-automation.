"""Narration: one take per line (Kokoro, open weights) + word timings (Whisper).
usage: voice.py <story> <kokoro.onnx> <voices.bin>"""
import hashlib, json, pickle, re, sys, pathlib
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from kokoro_onnx import Kokoro
from faster_whisper import WhisperModel

here = pathlib.Path(__file__).parent
name, model, voices = sys.argv[1:4]
story = json.load(open(here / "stories.json"))[name]
out = here / "build" / name
out.mkdir(parents=True, exist_ok=True)
SR, LEAD = 24000, 0.12
takes = here / "build" / "takes"   # each take is kept, so changing a pause does not re-record anything
takes.mkdir(exist_ok=True)
_m = {}
def record(say):
    f = takes / (hashlib.md5(f"{say}|{story['voice']}|{story['speed']}".encode()).hexdigest() + ".pkl")
    if f.exists(): return pickle.load(open(f, "rb"))
    if not _m: _m.update(tts=Kokoro(model, voices), asr=WhisperModel("small.en", compute_type="int8", cpu_threads=2))
    a, sr = _m["tts"].create(say, voice=story["voice"], speed=story["speed"], lang="en-us")
    a = a.astype(np.float32); loud = np.where(np.abs(a) > 0.012)[0]
    a = a[max(0, loud[0] - 600): loud[-1] + 2400]
    a[-1200:] *= np.linspace(1, 0, 1200)
    a *= 0.09 / np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2))
    segs, _ = _m["asr"].transcribe(resample_poly(a, 2, 3).astype(np.float32), word_timestamps=True, language="en")
    r = a, [(w.word, w.start) for s in segs for w in s.words]
    pickle.dump(r, open(f, "wb")); return r
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower())

t, track, lines = LEAD, [np.zeros(int(LEAD * SR), np.float32)], []
for i, l in enumerate(story["lines"]):
    say = l.get("say", l["t"].replace("*", ""))
    a, heard = record(say)
    shown, dur = l["t"].split(), len(a) / SR
    # Whisper words can split differently from the caption, so map by character position.
    chars = np.cumsum([0] + [len(norm(w)) + 1 for w in say.split()]) / sum(len(norm(w)) + 1 for w in say.split())
    hx = [0.0]; ht = [0.0]; total = sum(len(norm(w)) + 1 for w, _ in heard) or 1; c = 0
    for w, at in heard:
        hx.append(c / total + 1e-4); ht.append(at); c += len(norm(w)) + 1
    hx.append(1); ht.append(dur)
    cx = np.cumsum([0] + [len(norm(w)) + 1 for w in shown]) / sum(len(norm(w)) + 1 for w in shown)
    if len(shown) == len(say.split()): cx = chars
    starts = np.maximum.accumulate(np.interp(cx[:-1], hx, ht))
    text = "".join(w for w, _ in heard).strip()
    lines.append(dict(text=l["t"], start=round(t, 3), end=round(t + dur, 3),
                      words=[[w, round(float(t + s), 3)] for w, s in zip(shown, starts)], heard=text))
    flag = "" if norm(text) == norm(say) else "   <-- said: " + say
    print(f"{t:6.2f} {text}{flag}", flush=True)
    track += [a, np.zeros(int(l["gap"] * SR), np.float32)]
    t += dur + int(l["gap"] * SR) / SR
sf.write(out / "voice.wav", np.concatenate(track), SR)
json.dump(dict(total=round(t, 3), lines=lines), open(out / "timing.json", "w"), indent=1)
print("total", round(t, 2))
