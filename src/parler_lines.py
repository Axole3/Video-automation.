"""Generate voice-A takes (Parler-TTS multilingual, designed sad whispering young woman) for each
story line. Run with the Parler venv. usage: parler_lines.py <stories_module> <out_dir> [takes]"""
import importlib
import os
import sys

import soundfile as sf
import torch
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

DESC = ("A young woman whispers very quietly and very slowly, sounding sad and disappointed, almost breathless. "
        "Very close-sounding, very clear audio, no background noise.")

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    stories = importlib.import_module(sys.argv[1]).STORIES
    out = sys.argv[2]
    takes = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    mid = "parler-tts/parler-tts-mini-multilingual-v1.1"
    m = ParlerTTSForConditionalGeneration.from_pretrained(mid)
    tok = AutoTokenizer.from_pretrained(mid)
    dtok = AutoTokenizer.from_pretrained(m.config.text_encoder._name_or_path)
    ids = dtok(DESC, return_tensors="pt").input_ids
    for s in stories:
        d = os.path.join(out, str(s["id"]), "takes")
        os.makedirs(d, exist_ok=True)
        for i, (text, _) in enumerate(s["lines"], 1):
            clean = "".join(ch for ch in text if ord(ch) < 0x2000)
            for seed in range(1, takes + 1):
                f = os.path.join(d, "L%02d_%d.wav" % (i, seed))
                if os.path.exists(f):
                    continue
                torch.manual_seed(seed)
                a = m.generate(input_ids=ids, prompt_input_ids=tok(clean, return_tensors="pt").input_ids)
                sf.write(f, a.cpu().numpy().squeeze(), m.config.sampling_rate)
            print(s["id"], i, flush=True)
