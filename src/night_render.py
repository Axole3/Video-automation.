"""Build the 10 night-series videos: pick the best voice-A take per line, sync, render.
usage: python3 night_render.py voices|render|all [id ...]"""
import glob
import json
import os
import re
import subprocess
import sys
import unicodedata
import difflib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from night_stories import STORIES  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "build", "night")
POL = ("highpass=f=80,equalizer=f=220:t=q:w=1:g=2,highshelf=f=7000:g=-3,"
       "acompressor=threshold=-22dB:ratio=2:attack=15:release=250")
WHISPER_ONLY = os.environ.get("WHISPER_ONLY", "1") == "1"   # the user wants whispers only


NUM = {"1": "uno", "2": "dos", "3": "tres", "4": "cuatro", "5": "cinco", "6": "seis", "7": "siete", "8": "ocho",
       "9": "nueve", "10": "diez", "11": "once", "12": "doce", "15": "quince", "20": "veinte", "30": "treinta", "100": "cien", "1000": "mil"}


def norm(s):
    s = "".join(ch for ch in s if ord(ch) < 0x2000)
    s = re.sub(r"\d+", lambda m: " %s " % NUM.get(m.group(), m.group()), s)   # whisper writes numbers as digits
    return " ".join(re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore")
                           .decode()).split())


def pcm(f, dt=np.float32, fmt="f32le"):
    return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", fmt, "-ac", "1", "-ar",
                                         "16000", "-"], capture_output=True).stdout, dt)


# how each feeling is spoken: Chatterbox exaggeration / cfg, then (tempo, high-shelf dB, volume dB),
# and the pause before the line. Warm memories flow; the turn is hurt; the aftermath is quiet and slow.
FEEL = dict(
    warm=dict(exa=0.35, cfg=0.50, polish=(0.99, -3.5, 0.0), gap=0.45),
    hope=dict(exa=0.40, cfg=0.45, polish=(0.97, -4.0, 0.0), gap=0.50),
    hurt=dict(exa=0.55, cfg=0.35, polish=(0.94, -5.0, -1.0), gap=0.75),
    numb=dict(exa=0.40, cfg=0.30, polish=(0.91, -6.0, -2.0), gap=0.80),
    final=dict(exa=0.50, cfg=0.30, polish=(0.88, -7.0, -2.5), gap=1.10),
)


def sel(ids):
    return [s for s in STORIES if not ids or str(s["id"]) in ids]


def voices(ids):
    import pyworld as pw
    from faster_whisper import WhisperModel
    wm = WhisperModel("small", device="cpu", compute_type="int8")

    def tr(f):
        segs, _ = wm.transcribe(pcm(f), word_timestamps=True, language="es")
        return [(x.start, x.end, x.word.strip()) for sg in segs for x in sg.words]

    for s in sel(ids):
        d = os.path.join(OUT, str(s["id"]))
        words = {}
        for i, (text, _) in enumerate(s["lines"], 1):
            nw = len(text.split())
            cands = []
            clone = sorted(glob.glob(os.path.join(d, "clone", "L%02d_*.wav" % i)))
            if WHISPER_ONLY and clone:
                # judge every one-voice take AFTER it is turned into a whisper: keep the clearest one
                import soundfile as sf
                from whisper3 import whisper, load, SR as WSR
                vj = os.path.join(d, "voice.json")
                v = json.load(open(vj)) if os.path.exists(vj) else {}
                sp = os.path.join(d, "clone", "sims.json")
                sims = json.load(open(sp)) if os.path.exists(sp) else {}
                for k, f in enumerate(clone):
                    ws = tr(f)
                    r = difflib.SequenceMatcher(None, norm(" ".join(x[2] for x in ws)), norm(text)).ratio()
                    wf = os.path.join(d, "clone", "W%02d_%d.wav" % (i, k))
                    if v.get("natural") and v.get("breath"):  # her own voice with a layer of breath: whispered in your ear
                        sim = sims.get(os.path.basename(f), 0.8)
                        if not os.path.exists(wf):
                            sf.write(wf, whisper(load(f), v["breath"]), WSR)
                        rw = difflib.SequenceMatcher(None, norm(" ".join(x[2] for x in tr(wf))), norm(text)).ratio()
                        cands.append((2 * rw + r + 1.5 * sim - (3 if sim < 0.7 else 0), wf, tr(wf), r, sim))
                        continue
                    if v.get("natural"):                       # natural soft voice: no whisper effect at all
                        sim = sims.get(os.path.basename(f), 0.8)
                        cands.append((3 * r + 1.5 * sim - (3 if sim < 0.7 else 0), f, ws, r, sim))
                        continue
                    if not os.path.exists(wf):
                        sf.write(wf, whisper(load(f), v.get("keep", 0.0)), WSR)
                        fm = v.get("formant", 1.0)               # per-voice vocal size: a different woman
                        tp = v.get("tempo", 1.0)                 # and her own pace
                        if abs(fm - 1) > 0.005 or abs(tp - 1) > 0.005:
                            tmp = wf + ".tmp.wav"
                            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wf, "-af",
                                            "asetrate=%d,aresample=%d,atempo=%.4f" % (WSR * fm, WSR, tp / fm),
                                            tmp], check=True)
                            os.replace(tmp, wf)
                    rw = difflib.SequenceMatcher(None, norm(" ".join(x[2] for x in tr(wf))), norm(text)).ratio()
                    sim = sims.get(os.path.basename(f), 0.8)       # same woman as this video's voice
                    cands.append((2 * rw + r + 1.5 * sim - (3 if sim < 0.7 else 0), wf, ws, r, sim))
            else:
                pick = os.path.join(d, "clone", "pick%02d.json" % i)
                files = [json.load(open(pick))["pick"]] if os.path.exists(pick) else \
                    sorted(glob.glob(os.path.join(d, "takes", "L%02d_*.wav" % i)))
                for f in files:
                    ws = tr(f)
                    r = difflib.SequenceMatcher(None, norm(" ".join(x[2] for x in ws)), norm(text)).ratio()
                    x = pcm(f, np.float64, "f64le").copy()
                    f0, _ = pw.dio(x, 16000)
                    v = f0[f0 > 0]
                    fm = float(np.median(v)) if len(v) else 190
                    cands.append(((r > 0.93) * 10 + r - (f0 > 0).mean() * 0.5 - abs(fm - 195) / 200, f, ws, r))
            if not cands:
                raise SystemExit("missing takes for %s line %d" % (s["id"], i))
            best = max(cands)
            _, f, ws, r = best[:4]
            vsim = best[4] if len(best) > 4 else 1.0
            dur = len(pcm(f)) / 16000
            a = max(0, ws[0][0] - 0.3) if ws else 0
            last = ws[min(nw, len(ws)) - 1] if ws else None          # cut stray sounds after the last word
            b = min(dur, last[1] + 0.6) if last else dur
            out = os.path.join(d, "L%02d.mp3" % i)
            vj = os.path.join(d, "voice.json")
            vv = json.load(open(vj)) if os.path.exists(vj) else {}
            chain = POL
            if vv.get("natural"):
                # smooth + calm, and sadder toward the end: a little slower, darker and softer each line
                pos = (i - 1) / max(1, len(s["lines"]) - 1)
                tempo, shelf, vol = 1 - 0.08 * pos, -4 - 2.5 * pos, -2.5 * pos
                if s.get("feel"):                    # the voice follows what the scene is feeling
                    tempo, shelf, vol = FEEL[s["feel"][i - 1]]["polish"]
                chain = ("atempo=%.3f,highpass=f=70,equalizer=f=250:t=q:w=1:g=1.5,highshelf=f=6000:g=%.1f,"
                         "acompressor=threshold=-24dB:ratio=1.8:attack=20:release=300,aecho=0.8:0.5:35:0.10,"
                         "volume=%.1fdB" % (tempo, shelf, vol))
                if vv.get("ear"):                    # dry and close: no room, a little proximity warmth, softer
                    chain = ("atempo=%.3f,highpass=f=60,lowshelf=f=180:g=3,equalizer=f=3000:t=q:w=1.2:g=-2.5,"
                             "highshelf=f=9000:g=%.1f,acompressor=threshold=-26dB:ratio=2:attack=15:release=250,"
                             "volume=%.1fdB" % (tempo * 0.95, shelf + 5.5, vol))
                if vv.get("pitch"):                  # a lower, heavier voice: same woman, a little deeper
                    chain = ("rubberband=pitch=%.4f:formant=preserved:pitchq=quality,"
                             % (2 ** (vv["pitch"] / 12))) + chain
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f, "-af",
                            "atrim=%.2f:%.2f,asetpts=PTS-STARTPTS,afade=t=in:d=0.06,afade=t=out:st=%.2f:d=0.3,"
                            % (a, b, max(0, b - a - 0.3)) + chain, "-b:a", "192k", out], check=True)
            w2 = tr(out)
            words["L%02d.mp3" % i] = w2[:nw] if len(w2) >= nw else w2
            rw = difflib.SequenceMatcher(None, norm(" ".join(x[2] for x in w2)), norm(text)).ratio()
            print(s["id"], i, "r=%.2f rw=%.2f sim=%.2f" % (r, rw, vsim), " ".join(x[2] for x in w2), flush=True)
        json.dump(words, open(os.path.join(d, "words.json"), "w"))


def auto_sfx(lines):
    sfx, rain = [], False
    for k, (text, sp) in enumerate(lines):
        if not sp:
            continue
        t = sp["t"]
        if t == "chat":
            sfx += [(k, 0.25, "pop", 0.10), (k, 0.9, "pop", 0.08)]
        elif t == "lock":
            sfx += [(k, 0.05 + 0.09 * j, "tick", 0.12) for j in range(6)]
        elif t == "call":
            sfx += [(k, 0.2, "ding_1", 0.10), (k, 1.4, "ding_1", 0.08)]
        elif t in ("street", "hall") and sp.get("walk"):
            sfx += [(k, 0.1 + 0.45 * j, "footstep_0%d" % (1 + j % 2), 0.16) for j in range(5)]
        elif t == "window" and sp.get("closed"):
            sfx += [(k, 0.3, "swish_3", 0.08)]
        elif t == "gift" or t == "letter":
            sfx += [(k, 0.3, "swish_2", 0.07)]
        if sp.get("rain"):
            rain = True
    return sfx, ("rain_loop" if rain else "bus_interior", 0, len(lines) - 1, 0.07 if rain else 0.035)


def render(ids):
    import shorts_batch as sb
    from night_kit import draw_spec, caption_plain
    import night_kit as nk0
    BASE = dict(man=nk0.MAN, woman=nk0.WOMAN, rival=nk0.RIVAL)
    sb.BD = OUT
    for s in sel(ids):
        specs = {k + 1: sp for k, (text, sp) in enumerate(s["lines"]) if sp}
        lines = [(text, (k + 1) if sp else None, set()) for k, (text, sp) in enumerate(s["lines"])]
        sfx, amb = auto_sfx(s["lines"])
        import night_kit as nk
        from night_kit2 import cast, make_caption
        cs = s.get("cast", {})                     # a different man / woman / rival per video
        nk.MAN, nk.WOMAN, nk.RIVAL = (cast(BASE[k], **cs.get(k, {})) for k in ("man", "woman", "rival"))
        sb.STORIES[str(s["id"])] = dict(out="%d_%s.mp4" % (s["id"], s["slug"]), lines=lines, sfx=sfx, amb=amb,
                                        gaps=[0] + [FEEL[f]["gap"] * (1.7 if s.get("slow") else 1) for f in s["feel"][1:]]
                                        if s.get("feel") else None, lufs=s.get("lufs", -21 if s.get("slow") else -14),
                                        caption_fn=make_caption(s.get("hook")) if s.get("hook") else caption_plain)

        def scene(c, n, ts, dur, specs=specs):
            draw_spec(c, specs[n], ts, ts / max(dur, 0.01))
        sb.render(str(s["id"]), scene_fn=scene)


if __name__ == "__main__":
    what, ids = sys.argv[1], sys.argv[2:]
    if what in ("voices", "all"):
        voices(ids)
    if what in ("render", "all"):
        render(ids)
