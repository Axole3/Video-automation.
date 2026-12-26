# Video-automation: Undertow ASMR

A generator for a new ASMR format. One physics simulation drives both the picture and the binaural
sound, so each contact you see is one you hear.

## The format

**Rule:** the screen is your head. The left edge is your left ear, the right edge is your right ear.

| Phase | Time | What happens | Research behind it |
|---|---|---|---|
| Glide | 0 to 5.2 s | Crisp, detailed sound crosses toward one ear in 1.6 s strokes, getting closer | Cyclic ~1.6 s stereo patterns beat white noise for tingles (Fang et al.); slow, detailed action (Barratt et al.) |
| Drop | 5.2 to 7.2 s | The object presses in at one ear. Highs vanish, warm lows bloom, loudness holds | Darker, louder and more one-sided sound tracks frisson (Koumura et al.); falling ~5 kHz energy precedes tingles by 0.75 to 1.5 s (Terashima et al.) |
| Hush | 7.2 to 9.6 s | Near silence while the surface heals | The response peaks about 2 s after the sound changes (Koumura et al.) |

No music (71% say it inhibits tingles) and one trigger at a time (Barratt et al.).

**This is a research-based hypothesis, not a proven result.** Nobody has tested this combination on
listeners, the studies are small, and one of them measured frisson to an ASMR clip rather than tingles.

Sources: [Barratt 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5633022) ·
[Koumura 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8107501) ·
[Terashima 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11444235) ·
[Fang 2025](https://arxiv.org/html/2504.00621v4)

## Build

    pip install numpy scipy pillow soundfile      # plus ffmpeg, g++, Inter font
    cd undertow
    g++ -O3 -march=native -ffast-math -fopenmp -o render render.cpp
    python3 make.py short all        # ten 1080x1920 loops, about 7 min each on 4 cores
    python3 make.py block all        # scenes for the long videos
    python3 make.py long garden      # also: tingle, descent

Output goes to `out/` (not committed: too large for git). Seeds are fixed, so a rebuild gives the same videos.

| File | Job |
|---|---|
| `render.cpp` | material simulation and renderer (10 materials) |
| `choreo.py` | the Glide / Drop / Hush motion; materials' tools and pressure |
| `sound.py` | sound synthesis, 3D placement, mastering |
| `make.py` | captions, loops, chapters, final files. New seed = new video |
| `kemar48.npz` | MIT KEMAR head measurements (Gardner & Martin, 1994), resampled and equalised |
