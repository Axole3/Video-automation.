# Video-automation

Procedurally generated vertical short-form videos (1080x1920) for TikTok, YouTube Shorts and Reels.

- `videos/`: finished, ready-to-post MP4s plus `POSTING_GUIDE.md` (captions, hashtags, tips)
- `src/`: generators (pycairo + numpy + ffmpeg); all audio is synthesized

```
pip install pycairo numpy
cd src
python3 v1_ring_escape.py render 206 ../build/v1.mp4   # `search` finds close-race seeds
python3 v2_odd_one_out.py ../build/v2.mp4
python3 v3_stop_at_10.py ../build/v3.mp4
```
