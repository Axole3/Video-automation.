"""One voice for a whole video: clone the voice-A anchor with Chatterbox multilingual for every line.
Writes build/night/<id>/clone/L##_k.wav takes and pick##.json (best take by accuracy + similarity).
Default voice is young "A": a younger, sadder whispering anchor, exaggeration 0.6, cfg 0.35. Takes that
are more whispered (less voiced) win, so no line comes out talking loud.
usage: python3 clone_lines.py <id> [takes=4] [anchor] [exaggeration=0.6] [cfg=0.35]"""
import difflib
import json
import os
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from night_stories import STORIES  # noqa: E402
from night_render import OUT, ROOT, norm, pcm  # noqa: E402

S = "/tmp/claude-0/-home-user-Video-automation-/7d8942a4-75d0-534f-a6fb-f929c84d473f/scratchpad"


def main():
    sid = int(sys.argv[1])
    takes = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    anchor = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, "voice_samples", "young", "anchor_A.wav")
    exa = float(sys.argv[4]) if len(sys.argv) > 4 else 0.6
    cfg = float(sys.argv[5]) if len(sys.argv) > 5 else 0.35
    vj = os.path.join(OUT, str(sid), "voice.json")              # this video's own voice
    if len(sys.argv) <= 3 and os.path.exists(vj):
        v = json.load(open(vj))
        anchor, exa, cfg = v["anchor"], v.get("exa", exa), v.get("cfg", cfg)
        exa_add, cfg_max = v.get("exa_add", 0.0), v.get("cfg_max", 1.0)   # more feeling, slower
        ramp = v.get("ramp")          # sadness that builds: [exa_first, exa_last, cfg_first, cfg_last]
    else:
        ramp = None
        exa_add, cfg_max = 0.0, 1.0
    print("voice", anchor, exa, cfg, flush=True)
    import torch
    import librosa
    import pyworld as pw
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel
    torch.manual_seed(int.from_bytes(os.urandom(4), "little") if os.environ.get("LINES") else 0)
    tts = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    wm = WhisperModel("small", device="cpu", compute_type="int8")
    ref = anchor                                             # every line is judged against the same anchor

    def emb(path):
        w, _ = librosa.load(path, sr=16000)
        e = tts.ve.embeds_from_wavs([w], sample_rate=16000)[0]
        return e / np.linalg.norm(e)
    e_ref = emb(ref)
    st = [s for s in STORIES if s["id"] == sid][0]
    d = os.path.join(OUT, str(sid), "clone")
    os.makedirs(d, exist_ok=True)
    only = [int(x) for x in os.environ.get("LINES", "").split(",") if x]   # LINES=2,8 adds extra takes
    for i, (text, _) in enumerate(st["lines"], 1):
        if only and i not in only:
            continue
        best = None
        k0 = len([1 for x in os.listdir(d) if x.startswith("L%02d_" % i)]) if only else 0
        for k in range(k0, k0 + takes):
            f = os.path.join(d, "L%02d_%d.wav" % (i, k))
            pos = (i - 1) / max(1, len(st["lines"]) - 1)
            e_i, c_i = (ramp[0] + (ramp[1] - ramp[0]) * pos, ramp[2] + (ramp[3] - ramp[2]) * pos) if ramp else (exa, cfg)
            if st.get("feel"):                               # spoken the way the scene feels
                from night_render import FEEL
                e_i, c_i = FEEL[st["feel"][i - 1]]["exa"], FEEL[st["feel"][i - 1]]["cfg"]
            e_i, c_i = e_i + exa_add, min(c_i, cfg_max)
            w = tts.generate(text, language_id="es", audio_prompt_path=anchor, exaggeration=e_i, cfg_weight=c_i)
            sf.write(f, w.squeeze(0).numpy(), tts.sr)
            segs, _ = wm.transcribe(pcm(f), language="es")
            said = " ".join(sg.text for sg in segs)
            r = difflib.SequenceMatcher(None, norm(said), norm(text)).ratio()
            sim = float(np.dot(emb(f), e_ref))
            x, _ = librosa.load(f, sr=16000)
            f0, _ = pw.dio(x.astype(np.float64), 16000)
            vo = float((f0 > 0).mean())                      # voiced share: lower = more whispered
            score = (r > 0.97) * 10 + (r > 0.93) * 10 + r + sim - 2 * vo   # right words first
            print(sid, i, k, "r=%.2f sim=%.2f voiced=%.2f" % (r, sim, vo), said.strip(), flush=True)
            sp = os.path.join(d, "sims.json")
            sims = json.load(open(sp)) if os.path.exists(sp) else {}
            sims[os.path.basename(f)] = sim
            json.dump(sims, open(sp, "w"))
            if best is None or score > best[0]:
                best = (score, f, r, sim)
            if r > 0.97 and sim > 0.8 and vo < 0.45 and not only:
                break
        json.dump(dict(pick=best[1], r=best[2], sim=best[3]), open(os.path.join(d, "pick%02d.json" % i), "w"))


if __name__ == "__main__":
    main()
