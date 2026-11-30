"""Free local scene generator: SDXL-Lightning (4-step, full SDXL resolution, fewer anatomy errors than
SDXL-Turbo at tall sizes) + IP-Adapter style-only conditioning on a reference clay image.
usage: python lightning_gen.py jobs.json   (list of {prompt, out, seed})"""
import gc
import json
import os
import sys
import time

import torch
from diffusers import StableDiffusionXLPipeline, EulerDiscreteScheduler
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from PIL import Image

NEG = None
torch.set_num_threads(os.cpu_count())


def load(ref_path):
    p = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0",
                                                  torch_dtype=torch.bfloat16, variant="fp16")
    sd = load_file(hf_hub_download("ByteDance/SDXL-Lightning", "sdxl_lightning_4step_unet.safetensors"))
    p.unet.load_state_dict(sd)
    del sd
    gc.collect()
    p.scheduler = EulerDiscreteScheduler.from_config(p.scheduler.config, timestep_spacing="trailing")
    p.load_ip_adapter("h94/IP-Adapter", subfolder="sdxl_models", weight_name="ip-adapter_sdxl.bin",
                      torch_dtype=torch.bfloat16)
    p.set_ip_adapter_scale({"up": {"block_0": [0.0, 1.0, 0.0]}})
    if os.environ.get("NOIP"):
        p.set_ip_adapter_scale(0.0)          # pure prompt style (e.g. flat 2D cartoon)
    p.vae.enable_tiling()
    return p, Image.open(ref_path).convert("RGB")


if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1]))
    p, ref = load(jobs[0].get("style_ref", os.path.join(os.path.dirname(__file__), "..", "build", "ugly", "img", "S6.png")))
    for j in jobs:
        if os.path.exists(j["out"]):
            continue
        t = time.time()
        r = ref
        if "ref" in j and j.get("scale") is not None:
            r = Image.open(j["ref"]).convert("RGB")
            p.set_ip_adapter_scale(j["scale"])
        elif os.environ.get("NOIP"):
            p.set_ip_adapter_scale(0.0)
        im = p(prompt=j["prompt"], ip_adapter_image=r, num_inference_steps=4, guidance_scale=0,
               width=768, height=1344, generator=torch.Generator().manual_seed(j["seed"])).images[0]
        im.save(j["out"])
        print(os.path.basename(os.path.dirname(j["out"])), os.path.basename(j["out"]), round(time.time() - t), "s",
              flush=True)
