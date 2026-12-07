"""Batch 7 - four short clay-style story videos (2 English, 2 Spanish) in the same format as
'Looks': one voiced line per scene, hard cuts, word-by-word Poppins captions with yellow
keywords, black end card, real SFX, no music.

usage: python3 shorts_batch.py <A|B|C|D|all>
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

from common import W, H, VideoWriter, SR
from story_video import load_img
from story_ref import ensure_fonts, load_audio
from ring_ref import draw_scene, draw_caption
import realsfx

FPS = 30
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BD = os.path.join(ROOT, "build", "batch7")

# (spoken text as displayed, image number or None for the black end card, highlighted words)
STORIES = {
    "A": dict(out="46_sunday_table.mp4", lines=[
        ("Every Sunday, she set the table for four.", 1, {"four."}),
        ("She called her son.", 2, {"son."}),
        ("Voicemail.", 2, {"Voicemail."}),
        ("Her daughter texted back: busy, Mom.", 3, {"busy,", "Mom."}),
        ("On her birthday, she baked a cake anyway.", 4, {"birthday,"}),
        ("Nobody came.", 5, {"Nobody"}),
        ("Then... a knock at the door.", 6, {"knock"}),
        ("The little boy next door asked: can I have a slice?", 6, {"slice?"}),
        ("They ate the whole cake together.", 7, {"together."}),
        ("Now every Sunday... the table is full.", None, {"full."}),
    ], sfx=[(0, 0.6, "tick", 0.10), (0, 1.3, "tick", 0.08), (1, 0.1, "ding_1", 0.05),
            (2, 0.0, "tick", 0.06), (3, 0.2, "ding_2", 0.06), (6, 0.45, "hit_03", 0.30),
            (6, 0.75, "hit_03", 0.28), (7, 0.1, "air_hiss_2", 0.06), (8, 0.3, "pop", 0.06)],
        amb=("bus_interior", 0, 9, 0.05)),
    "B": dict(out="47_half_a_sandwich.mp4", lines=[
        ("Every day after school, Sam gave half his sandwich to a stray dog.", 1, {"half", "dog."}),
        ("The other kids laughed at him.", 2, {"laughed"}),
        ("His mom said: we can't keep a dog.", 3, {"can't"}),
        ("So the dog slept outside. Under his window. Every night.", 4, {"outside.", "night."}),
        ("Then one night... smoke.", 5, {"smoke."}),
        ("The dog barked. And barked. Until everyone woke up.", 6, {"barked.", "woke"}),
        ("They all made it out.", 7, {"out."}),
        ("Now the dog has a name. And a bed. Inside.", None, {"name.", "Inside."}),
    ], sfx=[(0, 0.4, "swish_2", 0.08), (1, 0.2, "swish_3", 0.08), (1, 0.6, "swish_4", 0.07),
            (2, 0.3, "tick", 0.08), (4, 0.0, "air_hiss_1", 0.12), (5, 0.1, "hit_03", 0.18),
            (5, 0.9, "hit_03", 0.16), (6, 0.2, "air_hiss_2", 0.06)],
        amb=("rain_loop", 3, 5, 0.10)),
    "C": dict(out="48_la_cartera.mp4", lines=[
        ("Tomás llevaba tres años viviendo en la calle.", 1, {"calle."}),
        ("Una mañana, encontró una cartera llena de dinero.", 2, {"cartera", "dinero."}),
        ("Tenía hambre. Tenía frío.", 3, {"hambre.", "frío."}),
        ("Pero buscó la dirección... y caminó dos horas.", 4, {"dos", "horas."}),
        ("El dueño abrió la puerta, sorprendido.", 5, {"sorprendido."}),
        ("Contó el dinero. No faltaba ni un peso.", 6, {"ni", "peso."}),
        ("Al día siguiente... Tomás tenía trabajo.", 7, {"trabajo."}),
        ("La honestidad no tiene precio.", None, {"honestidad"}),
    ], sfx=[(1, 0.5, "tick", 0.08), (3, 0.0, "footstep_01", 0.25), (3, 0.5, "footstep_02", 0.22),
            (3, 1.0, "footstep_01", 0.2), (3, 1.5, "footstep_02", 0.18), (4, 0.05, "hit_03", 0.18),
            (5, 0.3, "tick", 0.07), (5, 0.6, "tick", 0.07), (5, 0.9, "tick", 0.07),
            (6, 0.2, "pour_a", 0.06)],
        amb=("bus_interior", 0, 4, 0.08)),
    "D": dict(out="49_el_socio.mp4", lines=[
        ("Mateo le prestó todos sus ahorros a su mejor amigo.", 1, {"ahorros", "amigo."}),
        ("Diego prometió: seremos socios. Mitad y mitad.", 2, {"socios.", "Mitad"}),
        ("Mateo cocinó cada noche. Sin sueldo.", 3, {"sueldo."}),
        ("Inventó el plato que hizo famoso al restaurante.", 4, {"famoso"}),
        ("Un año después, llegó la gran inauguración.", 5, {"inauguración."}),
        ("Mateo buscó su nombre en la puerta.", 6, {"nombre"}),
        ("No estaba. Ni en el menú. Ni en el contrato.", 7, {"No", "contrato."}),
        ("Algunos amigos solo te quieren... mientras les sirves.", None, {"sirves."}),
    ], sfx=[(0, 0.5, "tick", 0.08), (1, 0.3, "hit_01", 0.08), (3, 0.2, "ding_3", 0.05),
            (4, 0.1, "pop", 0.12), (4, 0.35, "pop", 0.10), (4, 0.6, "pop", 0.10),
            (5, 0.2, "footstep_01", 0.2)],
        amb=("bubbles_loop", 2, 3, 0.05), amb2=("rain_loop", 6, 7, 0.10)),
    "E": dict(out="51_the_blind_date.mp4", lines=[
        ("For six months, they talked every night.", 1, {"six", "months,"}),
        ("She laughed at all his jokes.", 2, {"laughed"}),
        ("She said: I don't care what you look like.", 3, {"don't", "care"}),
        ("So he finally asked to meet. He ironed his best shirt.", 4, {"meet.", "best"}),
        ("He combed his hair. Ten times.", 5, {"Ten", "times."}),
        ("He got to the café early. With her favorite flowers.", 6, {"early.", "flowers."}),
        ("She walked in. She looked right at him...", 7, {"right", "him..."}),
        ("and kept walking.", 6, {"walking."}),
        ("He sat there until closing.", 8, {"closing."}),
        ("Looks don't matter... until they see you.", None, {"see", "you."}),
    ], sfx=[(1, 0.4, "tick", 0.06), (3, 0.3, "air_hiss_1", 0.05), (5, 0.2, "pop", 0.06),
            (6, 0.0, "ding_2", 0.06), (6, 0.5, "footstep_01", 0.22), (7, 0.0, "footstep_02", 0.22),
            (7, 0.4, "footstep_01", 0.2), (7, 0.8, "footstep_02", 0.16), (7, 1.3, "ding_2", 0.05)],
        amb=("bus_interior", 5, 8, 0.06)),
}


def plan(key):
    st = STORIES[key]
    d = os.path.join(BD, key)
    heard = json.load(open(os.path.join(d, "words.json")))
    clips = []
    for k, (text, img, hl) in enumerate(st["lines"]):
        name = "L%02d.mp3" % (k + 1)
        a = load_audio(os.path.join(d, name))
        hw = heard[name]
        env = np.sqrt(np.convolve(a * a, np.ones(441) / 441, "same"))
        thr = max(env.max() * 0.04, 1e-4)
        voiced = np.nonzero(env > thr)[0]
        s0 = max(0.0, min(hw[0][0], voiced[0] / SR) - 0.04)
        s1 = min(len(a) / SR, max(hw[-1][1], voiced[-1] / SR) + 0.12)
        seg = a[int(s0 * SR):int(s1 * SR)].copy()
        f, g = int(0.015 * SR), int(0.06 * SR)
        seg[:f] *= np.linspace(0, 1, f)
        seg[-g:] *= np.linspace(1, 0, g)
        rms = np.sqrt(np.mean(seg[np.abs(seg) > thr] ** 2) + 1e-12)
        sw = text.split()
        if len(hw) == len(sw):
            tim = [(x - s0, y - s0) for x, y, _ in hw]
        else:   # spread the displayed words over the spoken span
            t0, t1 = hw[0][0] - s0, hw[-1][1] - s0
            n = len(sw)
            tim = [(t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n) for i in range(n)]
        clips.append((seg, rms, [(x, y, w) for (x, y), w in zip(tim, sw)], img, hl))
    ref = np.median([c[1] for c in clips])
    segs, t = [], 0.25
    total = sum(len(c[0]) for c in clips) / SR + max(0.55 * len(clips), sum(st.get("gaps") or [])) + 3
    voice = np.zeros(int(total * SR))
    prev_img = clips[0][3]
    gl = st.get("gaps")                       # optional pause before each line (sad stories breathe more)
    for k, (seg, rms, words, img, hl) in enumerate(clips):
        gap = 0.0 if not segs else (gl[k] if gl else (0.55 if img != prev_img else 0.3))
        start = t + gap
        seg = seg * (ref / rms) ** 0.8
        i = int(start * SR)
        voice[i:i + len(seg)] += seg
        segs.append(dict(img=img, hl=hl, start=start,
                         placed=[(x + start, y + start, w) for x, y, w in words]))
        t = start + len(seg) / SR
        prev_img = img
    end = t + 1.6
    return segs, voice[:int(end * SR)], end


def render(key, scene_fn=None):
    """scene_fn(c, scene_no, t_in_shot, shot_len) draws a code-animated scene instead of a picture."""
    ensure_fonts()
    st = STORIES[key]
    segs, voice, TOTAL = plan(key)
    black_at = next(s["start"] for s in segs if s["img"] is None) - 0.35
    imgs = {}
    for s in segs:
        if s["img"] and s["img"] not in imgs and scene_fn is None:
            png = os.path.join(BD, key, "%d.png" % s["img"])
            if not os.path.exists(png):
                subprocess.run(["python3", "-c", "from PIL import Image;Image.open('%s').convert('RGB').save('%s')"
                                % (png[:-4] + ".webp", png)], check=True)
            imgs[s["img"]] = load_img(png)
    shots = []
    for k, s in enumerate(segs):
        if s["img"] and (not shots or shots[-1]["img"] != s["img"]):
            shots.append(dict(t0=0.0 if not shots else s["start"] - 0.05, img=s["img"]))
    for k, s in enumerate(shots):
        s["t1"] = shots[k + 1]["t0"] if k + 1 < len(shots) else black_at
    out = os.path.join(BD, st["out"])
    vw = VideoWriter(out + ".video.mp4", FPS)
    for fr in range(int(TOTAL * FPS)):
        t = fr / FPS
        c = vw.ctx()
        c.set_source_rgb(0, 0, 0)
        c.paint()
        if t < black_at:
            for s in shots:
                if s["t0"] <= t < s["t1"]:
                    if scene_fn:
                        scene_fn(c, s["img"], t - s["t0"], s["t1"] - s["t0"])
                    else:
                        draw_scene(c, imgs[s["img"]], (t - s["t0"]) / (s["t1"] - s["t0"]))
        cur = None
        for k, s in enumerate(segs):
            nxt = segs[k + 1]["start"] if k + 1 < len(segs) else TOTAL + 1
            if s["start"] - 0.05 <= t < min(nxt, s["placed"][-1][1] + 1.2):
                cur = s
        if cur:
            if st.get("caption_fn"):
                st["caption_fn"](c, cur["placed"], t, cur["img"] is None)
            else:
                y = H / 2 if cur["img"] is None else 1330
                draw_caption(c, cur["placed"], t, cur["hl"], y)
        vw.write()
    vw.close()

    # ---- sound effects bed (no music)
    N = len(voice)
    fx = np.zeros(N)

    def put(t, a, v):
        i = int(t * SR)
        if 0 <= i < N:
            fx[i:i + len(a)] += a[:N - i] * v

    for li, off, name, vol in st["sfx"]:
        put(segs[li]["start"] + off, realsfx.load(name), vol)
    for amb_key in ("amb", "amb2"):
        if amb_key in st:
            name, a, b, vol = st[amb_key]
            t0 = segs[a]["start"] - 0.2
            t1 = segs[b]["start"] if b < len(segs) else TOTAL
            bed = realsfx.loop_to(realsfx.load(name), max(0.5, t1 - t0))
            tl = np.arange(len(bed)) / SR
            bed = bed * np.clip(tl / 0.5, 0, 1) * np.clip((len(bed) / SR - tl) / 0.4, 0, 1)
            put(t0, bed, vol)
    v = voice / (np.abs(voice).max() + 1e-9)
    mix = np.tanh((v * 0.9 + fx) * 1.05) / np.tanh(1.05)
    wav = out + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af",
                        "loudnorm=I=%d:TP=-1.5:LRA=11:print_format=json" % st.get("lufs", -14), "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    ln = ("loudnorm=I=%d:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:"
          "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:"
          "linear=true,aresample=44100").format(**m) % st.get("lufs", -14)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out + ".video.mp4", "-i", wav,
                    "-c:v", "copy", "-af", ln, "-ac", "2", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(out + ".video.mp4")
    os.remove(wav)
    print(out, round(TOTAL, 1), "s")


if __name__ == "__main__":
    for k in (STORIES if sys.argv[1] == "all" else [sys.argv[1]]):
        render(k)
