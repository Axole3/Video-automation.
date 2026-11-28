"""Reframe 16:9 AI talking clips to 9:16 with blurred fill, hook text and word-by-word captions.

usage: python3 reframe_talking.py <in.mp4> <out.mp4> <config-key>
"""
import subprocess
import sys

import numpy as np
import cairo

from common import W, H, text, text_width, rounded_rect, hex2rgb, ease_out_back
from cta import cta_pill

YELLOW = hex2rgb("#ffd23b")
FG_TOP, FG_H = 380, 1150

CONFIGS = {
    "v1": dict(cx=0.47, hook=("HE COULD'VE CHANGED", "THE WORLD..."),
               words=[(0.0, "I"), (0.6, "COULD"), (0.7, "CHANGE"), (0.94, "SO"), (1.2, "MANY"),
                      (1.38, "PEOPLE'S"), (1.78, "LIVES"), (2.02, "WITH"), (2.26, "THIS"),
                      (2.4, "MONEY..."), (3.72, "NAHHH."), (5.22, "I'D"), (5.48, "RATHER"),
                      (5.66, "PAY"), (5.9, "CLAUDE"), (6.16, "$20"), (6.58, "A"), (6.92, "MONTH")],
               breaks=[3, 7, 10, 11, 14]),
    "v2": dict(cx=0.50, hook=("SHE COULD FEED", "A WHOLE VILLAGE..."),
               words=[(0.0, "WITH"), (0.26, "THIS"), (0.44, "MONEY,"), (0.74, "I"), (0.84, "COULD"),
                      (0.96, "LITERALLY"), (1.26, "FEED"), (1.6, "A"), (1.74, "WHOLE"),
                      (1.96, "VILLAGE..."), (3.62, "NAH."), (4.96, "$20"), (5.22, "A"),
                      (5.34, "MONTH"), (5.46, "FOR"), (5.7, "CLAUDE."), (6.68, "PRIORITIES.")],
               breaks=[3, 6, 10, 11, 14, 16]),
    "v3": dict(cx=0.42, hook=("LOTTERY WINNER", "HAS PRIORITIES"),
               words=[(0.0, "I"), (0.14, "JUST"), (0.3, "WON"), (0.56, "BIG,"), (1.2, "AND"),
                      (1.28, "I"), (1.38, "COULD"), (1.5, "CHANGE"), (1.72, "SO"), (1.92, "MANY"),
                      (2.04, "PEOPLE'S"), (2.42, "LIVES..."), (3.52, "BUT"), (3.62, "NAH,"),
                      (4.36, "I'M"), (4.62, "KEEPING"), (4.78, "MY"), (4.98, "CLAUDE"),
                      (5.18, "SUBSCRIPTION."), (6.14, "$20"), (6.38, "BUCKS"), (6.56, "A"),
                      (6.76, "MONTH.")],
               breaks=[4, 8, 12, 14, 17, 19], box=(-40, 1262, 1160, 290)),
}


def chunks(words, breaks):
    idx = [0] + breaks + [len(words)]
    return [words[a:b] for a, b in zip(idx, idx[1:]) if b > a]


def main(src, out, key):
    cfg = CONFIGS[key]
    fps = 24
    # foreground: scale to FG_H tall, crop 1080 wide around the subject
    fg_w = int(1280 * FG_H / 720) // 2 * 2
    x_off = int(min(max(cfg["cx"] * fg_w - W / 2, 0), fg_w - W))
    filt = (f"[0:v]fps={fps},split[a][b];"
            f"[a]scale=-2:{H},crop={W}:{H},boxblur=30:3,eq=brightness=-0.25[bg];"
            f"[b]scale={fg_w}:{FG_H},crop={W}:{FG_H}:{x_off}:0[fg];"
            f"[bg][fg]overlay=0:{FG_TOP},format=bgra")
    dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", src, "-filter_complex", filt,
                            "-f", "rawvideo", "-pix_fmt", "bgra", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                            "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                            "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                            "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest",
                            "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    groups = chunks(cfg["words"], cfg["breaks"])
    frame_bytes = W * H * 4
    f = 0
    while True:
        buf = dec.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        t = f / fps
        arr = np.frombuffer(buf, dtype=np.uint8).reshape(H, W, 4).copy()
        surf = cairo.ImageSurface.create_for_data(memoryview(arr).cast("B"),
                                                  cairo.FORMAT_ARGB32, W, H)
        c = cairo.Context(surf)
        # hook text (top band)
        s = ease_out_back(0.35 + 0.65 * min(1, t / 0.35))
        l1, l2 = cfg["hook"]
        if t < 4.4:
            text(c, l1, W / 2, 200, min(84, 84 * 960 / text_width(c, l1, 84)) * s, stroke=12)
            text(c, l2, W / 2, 300, min(84, 84 * 960 / text_width(c, l2, 84)) * s, YELLOW,
                 stroke=12)
        else:
            cta_pill(c, t - 4.4, "comment", "Comment \"NAH\" if you'd do the same", 250, dur=10,
                     size=42)
        # caption box (also hides the generated sign text on the cheque)
        cur = None
        for g in groups:
            if g[0][0] <= t:
                cur = g
        bx, by, bw, bh = cfg.get("box", (50, 1350, W - 100, 170))
        rounded_rect(c, bx, by, bw, bh, 36)
        c.set_source_rgba(0, 0, 0, 0.78 if "box" not in cfg else 1.0)
        c.fill()
        if cur:
            line = " ".join(w for _, w in cur)
            size = min(78, 78 * 900 / max(1, text_width(c, line, 78)))
            x = W / 2 - text_width(c, line, size) / 2
            for (wt, w) in cur:
                ww = text_width(c, w + " ", size)
                active = wt <= t
                col = YELLOW if w in ("NAHHH.", "NAH.", "NAH,", "CLAUDE", "CLAUDE.", "$20") else (1, 1, 1)
                text(c, w, x + text_width(c, w, size) / 2, by + bh / 2, size, col, stroke=8,
                     alpha=1.0 if active else 0.35)
                x += ww
        surf.flush()
        enc.stdin.write(arr.tobytes())
        f += 1
    enc.stdin.close()
    enc.wait()
    dec.wait()
    print(out, "frames", f)


if __name__ == "__main__":
    main(*sys.argv[1:4])
