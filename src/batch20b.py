"""Batch 9 (72-91): SDXL-Lightning scenes (cleaner anatomy) + Chatterbox voices (soft, slow, sad;
male or female narrators). usage: python3 batch20b.py jobs|voices|render [id ...]"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batch20  # noqa: E402
from batch20b_stories import STORIES  # noqa: E402

ROOT = batch20.ROOT
OUT = os.path.join(ROOT, "build", "batch20b")
SCR = os.environ.get("SCRATCH", "/tmp")
REFS = {("en", "f"): "ref_f.wav", ("en", "m"): "ref_m.wav", ("es", "f"): "ref_fes.wav", ("es", "m"): "ref_mes.wav"}


def lang(s):
    return "es" if s["id"] >= 82 else "en"


def sel(ids):
    return [s for s in STORIES if not ids or str(s["id"]) in ids]


def jobs(ids):
    out = []
    for s in sel(ids):
        d = os.path.join(OUT, str(s["id"]))
        os.makedirs(d, exist_ok=True)
        man = "an ugly homely man, " + ", ".join(s["man"].split(", ")[:3])
        woman = ", ".join(s["woman"].split(", ")[:2])
        for k, (text, scene, who) in enumerate(s["lines"]):
            if scene is None:
                continue
            who_txt = {"man": "one man alone, " + man, "woman": "one woman, " + woman,
                       "both": man + ", and " + woman}.get(who, "")
            out.append(dict(prompt="single 3D clay animation film frame, medium shot, " + scene + (", " + who_txt if who_txt else ""),
                            out=os.path.join(d, "%d.png" % (k + 1)), seed=s["id"] * 100 + k))
    json.dump(out, open(os.path.join(OUT, "jobs.json"), "w"), indent=1)
    print(len(out), "jobs")


def voices(ids):
    import numpy as np
    import torchaudio as ta
    from chatterbox.tts import ChatterboxTTS
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    en = es = None
    for s in sel(ids):
        d = os.path.join(OUT, str(s["id"]))
        os.makedirs(d, exist_ok=True)
        L = lang(s)
        ref = os.path.join(SCR, REFS[(L, s["narrator"])])
        for i, (text, _, _) in enumerate(s["lines"], 1):
            mp3 = os.path.join(d, "L%02d.mp3" % i)
            if os.path.exists(mp3):
                continue
            if L == "en":
                en = en or ChatterboxTTS.from_pretrained(device="cpu")
                w, sr = en.generate(text, audio_prompt_path=ref, exaggeration=0.3, cfg_weight=0.3), en.sr
            else:
                es = es or ChatterboxMultilingualTTS.from_pretrained(device="cpu")
                w, sr = es.generate(text, language_id="es", audio_prompt_path=ref, exaggeration=0.3,
                                    cfg_weight=0.3), es.sr
            wav = mp3[:-4] + ".wav"
            ta.save(wav, w, sr)
            # gentle polish: trim rumble/hiss, a touch of room so it sounds smooth and close
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-af",
                            "highpass=f=70,lowpass=f=9500,aecho=0.8:0.55:40:0.08", "-b:a", "192k", mp3], check=True)
            os.remove(wav)
            print(s["id"], i, flush=True)
    from faster_whisper import WhisperModel
    wm = WhisperModel("small", device="cpu", compute_type="int8")
    for s in sel(ids):
        d = os.path.join(OUT, str(s["id"]))
        words = {}
        for i in range(1, len(s["lines"]) + 1):
            mp3 = os.path.join(d, "L%02d.mp3" % i)
            raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", mp3, "-f", "f32le", "-ac", "1", "-ar",
                                  "16000", "-"], capture_output=True).stdout
            segs, _ = wm.transcribe(np.frombuffer(raw, np.float32), word_timestamps=True, language=lang(s))
            words["L%02d.mp3" % i] = [(w.start, w.end, w.word.strip()) for sg in segs for w in sg.words]
            print(s["id"], i, " ".join(w[2] for w in words["L%02d.mp3" % i]), flush=True)
        json.dump(words, open(os.path.join(d, "words.json"), "w"))


def render(ids):
    batch20.OUT = OUT
    batch20.STORIES = STORIES
    batch20.render(ids)


if __name__ == "__main__":
    {"jobs": jobs, "voices": voices, "render": render}[sys.argv[1]](sys.argv[2:])
