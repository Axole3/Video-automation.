# Clay stories

Narrated clay-style story videos, 1080x1920, about a minute each, with a female narrator (Kokoro `af_heart`).
Stories: `headphones`, `song`, `call`, `hoodie`, `ticket`, `party`.
Every step runs locally; the voice is Kokoro (open weights), and the music is synthesised in `audio.py`.

    pip install kokoro-onnx faster-whisper soundfile scipy numpy
    # kokoro-v1.0.onnx and voices-v1.0.bin: github.com/thewh1teagle/kokoro-onnx, release model-files-v1.0
    python3 voice.py  song kokoro-v1.0.onnx voices-v1.0.bin   # narration + word timings
    python3 audio.py  song kokoro-v1.0.onnx voices-v1.0.bin   # music, effects, mix
    node render.js    song stills 0,10,20,30                  # quick look: build/song/stills.jpg
    node render.js    song video                              # silent picture (needs playwright + ffmpeg)
    ./build.sh        song /absolute/path/out.mp4             # final file, -14 LUFS

- `stories.json`: narration, pauses, `*highlighted*` caption words. Change text here, then rerun all steps.
- `story_<name>.js`: the scenes, keyed to narration lines, so they follow the voice timing.
- `sets.js`: rooms and props shared by several stories.
- `engine.js`: clay lighting, characters, captions, camera.

Output goes to `build/`, which is not committed. Fonts: Poppins (OFL). `sfx/`: CC0, see `sfx/CREDITS.md`.
