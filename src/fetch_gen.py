"""Download ElevenLabs generations from saved run-status JSON files, matched to scenes by prompt."""
import json, os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stories import STORIES, STYLE, NO_TEXT

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "b6")

def key(s):
    s = s.replace(STYLE, "").replace(NO_TEXT, "").replace(" Plain surfaces, no text, no letters, no signs with writing anywhere.", "")
    return "".join(ch for ch in s.lower() if ch.isalnum())[:60]

lookup = {}
for i, st in enumerate(STORIES):
    for j, (p, _) in enumerate(st["scenes"]):
        lookup[key(p)] = f"S{i+1}-{j+1}"
    lookup["narr:" + key(st["narration"])] = f"V{i+1}"

def main(files):
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    got, pending = [], 0
    for fn in files:
        d = json.load(open(fn))
        if isinstance(d, list):  # some tool results wrap content
            d = json.loads(d[0]["text"])
        for m in d.get("media", []):
            url = m.get("master_url") or m.get("url")
            p = m.get("prompt", "")
            k = key(p)
            lab = lookup.get(k)
            if lab is None:
                # fuzzy: find scene prompt contained
                for kk, ll in lookup.items():
                    if kk.startswith("narr:"):
                        continue
                    if kk[:40] in "".join(ch for ch in p.lower() if ch.isalnum()):
                        lab = ll
                        break
            if lab is None:
                lab = lookup.get("narr:" + k)
            if lab is None:
                print("UNMATCHED", p[:120]); continue
            sub = "voice" if lab.startswith("V") else "img"
            ext = ".mp3" if sub == "voice" else ".png"
            dst = os.path.join(OUT, sub, lab + ext)
            if not os.path.exists(dst):
                subprocess.run(["curl", "-sSL", "-o", dst, url], check=True)
            got.append(lab)
        for g in d.get("generations", []):
            if g.get("status") != "completed":
                pending += 1
    print("downloaded/present:", sorted(got, key=lambda s: (s[0], [int(x) for x in s[1:].split('-')])))
    print("not completed in these files:", pending)

if __name__ == "__main__":
    main(sys.argv[1:])
