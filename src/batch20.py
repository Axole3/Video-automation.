"""Make the 20 looks-themed videos with free local tools only.

Pictures: SDXL-Turbo + IP-Adapter, conditioned on the reference-style clay images (so the
texture matches 'The Ring'/'Looks'), new faces per story; each story's scenes are conditioned on
that story's own character portraits so the characters stay consistent.
Voices: Kokoro (open source) female narrators, English and Spanish.

usage: python3 batch20.py images|voices|render [id ...]
"""
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "build", "batch20")
SCR = os.environ.get("SCRATCH", "/tmp")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch20_stories import STORIES  # noqa: E402

STYLE = ("3D clay character animation still, smooth matte plasticine texture, soft warm cinematic lighting, "
         "shallow depth of field, cozy animated short film, big round pink nose, ")
NEG = "text, letters, watermark, logo, realistic photo, deformed hands"
REF_MAN = os.path.join(ROOT, "build", "ugly", "img", "S1.png")
REF_WOMAN = os.path.join(ROOT, "build", "ring", "img", "S9.png")
REF_SET = os.path.join(ROOT, "build", "ring", "img", "S8.png")
REF_STYLE = os.path.join(ROOT, "build", "ugly", "img", "S6.png")


def sel(ids):
    return [s for s in STORIES if not ids or str(s["id"]) in ids]


def images(ids):
    import torch
    from diffusers import AutoPipelineForText2Image
    from PIL import Image
    torch.set_num_threads(os.cpu_count())
    p = AutoPipelineForText2Image.from_pretrained("stabilityai/sdxl-turbo", torch_dtype=torch.bfloat16,
                                                  variant="fp16")
    p.load_ip_adapter("h94/IP-Adapter", subfolder="sdxl_models", weight_name="ip-adapter_sdxl.bin",
                      torch_dtype=torch.bfloat16)

    style = {"up": {"block_0": [0.0, 1.0, 0.0]}}      # InstantStyle: copy texture/look only
    p.set_ip_adapter_scale(style)
    ref = Image.open(REF_STYLE).convert("RGB")

    def short(desc, n):
        return ", ".join(desc.split(", ")[:n])

    for s in sel(ids):
        d = os.path.join(OUT, str(s["id"]))
        os.makedirs(d, exist_ok=True)
        print(s["id"], s["slug"], flush=True)
        man = "an ugly homely man, " + short(s["man"], 3)
        woman = short(s["woman"], 2)
        for k, (text, scene, who) in enumerate(s["lines"]):
            path = os.path.join(d, "%d.png" % (k + 1))
            if scene is None or os.path.exists(path):
                continue
            who_txt = {"man": man, "woman": woman, "both": man + ", and " + woman}.get(who, "")
            g = torch.Generator().manual_seed(s["id"] * 100 + k)
            im = p(prompt="3D clay animation still, " + scene + (", " + who_txt if who_txt else ""),
                   negative_prompt=NEG, ip_adapter_image=ref, num_inference_steps=4, guidance_scale=0.0,
                   width=576, height=1024, generator=g).images[0]
            im.save(path)
            print("  ", k + 1, flush=True)


def voices(ids):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    kd = os.path.join(SCR, "kok")
    k = Kokoro(os.path.join(kd, "model.onnx"), os.path.join(kd, "voices.bin"))
    from faster_whisper import WhisperModel
    wm = WhisperModel("small", device="cpu", compute_type="int8")
    for s in sel(ids):
        d = os.path.join(OUT, str(s["id"]))
        os.makedirs(d, exist_ok=True)
        es = s["voice"].startswith("e")
        words = {}
        for i, (text, _, _) in enumerate(s["lines"], 1):
            mp3 = os.path.join(d, "L%02d.mp3" % i)
            if not os.path.exists(mp3):
                a, sr = k.create(text.replace("¿", "").replace("¡", ""), voice=s["voice"],
                                 speed=0.85 if es else 0.82, lang="es" if es else "en-us")
                sf.write(mp3[:-4] + ".wav", a, sr)
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mp3[:-4] + ".wav", "-b:a", "192k", mp3],
                               check=True)
                os.remove(mp3[:-4] + ".wav")
            raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", mp3, "-f", "f32le", "-ac", "1", "-ar",
                                  "16000", "-"], capture_output=True).stdout
            segs, _ = wm.transcribe(np.frombuffer(raw, np.float32), word_timestamps=True,
                                    language="es" if es else "en")
            ws = [(w.start, w.end, w.word.strip()) for sg in segs for w in sg.words]
            words["L%02d.mp3" % i] = ws
            print(s["id"], i, " ".join(w[2] for w in ws), flush=True)
        json.dump(words, open(os.path.join(d, "words.json"), "w"))


def render(ids):
    import shorts_batch as sb
    sb.BD = OUT
    for s in sel(ids):
        lines = []
        img_no = {}
        for k, (text, scene, who) in enumerate(s["lines"]):
            wl = text.split()
            hl = {wl[-1], max(wl, key=lambda w: len(w.strip(".,!?¿¡\"")))}
            lines.append((text, (k + 1) if scene else None, hl))
        n = len(lines)
        sb.STORIES[str(s["id"])] = dict(
            out="%d_%s.mp4" % (s["id"], s["slug"]), lines=lines,
            sfx=[(n - 4, 0.2, "footstep_01", 0.2), (n - 4, 0.6, "footstep_02", 0.18),
                 (n - 3, 0.1, "air_hiss_2", 0.05)],
            amb=("bus_interior", 0, n - 1, 0.05))
        sb.render(str(s["id"]))


if __name__ == "__main__":
    {"images": images, "voices": voices, "render": render}[sys.argv[1]](sys.argv[2:])
