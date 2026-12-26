"""Score, effects and mix. Everything is synthesised here or CC0 (sfx/), so there is no music licence to clear.
usage: audio.py <story> <kokoro.onnx> <voices.bin>   -> build/<story>/mix.wav"""
import json, sys, pathlib, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
here = pathlib.Path(__file__).parent; name = sys.argv[1]; out = here / "build" / name; SR = 48000
T = json.load(open(out / "timing.json")); S = [l["start"] for l in T["lines"]]; E = [l["end"] for l in T["lines"]]
n = int((T["total"]) * SR); rg = np.random.default_rng(4)
f = lambda x, lo=None, hi=None: sosfilt(butter(2, [lo, hi] if lo and hi else (lo or hi), "band" if lo and hi else ("high" if lo else "low"), fs=SR, output="sos"), x)
music, wet, fx = (np.zeros((n, 2)) for _ in range(3))
def add(bus, x, t, g=1.0, pan=0.0):
    i = int(t * SR); x = x[: max(0, n - i)]
    if i < 0 or not len(x): return
    bus[i:i + len(x), 0] += x * g * np.sqrt((1 - pan) / 2) * 1.41; bus[i:i + len(x), 1] += x * g * np.sqrt((1 + pan) / 2) * 1.41
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def piano(m, d=3.2, v=1.0):
    t = np.arange(int(d * SR)) / SR; f0 = hz(m); x = np.zeros_like(t)
    for k in range(1, 9):
        fk = f0 * k * np.sqrt(1 + .0004 * k * k)
        if fk < 9000: x += np.sin(2 * np.pi * fk * t + k) * np.exp(-t * (.9 + .55 * k)) * v ** (.6 * k) / k ** 1.5
    x *= 1 - np.exp(-t * 350); x += f(rg.standard_normal(len(t)), 200, 900) * np.exp(-t * 90) * .05
    return x * np.minimum(1, (d - t) * 5) * .22
def pluck(m, d=2.6, v=1.0):
    p = SR / hz(m); L = int(p); b = f(rg.uniform(-1, 1, L), hi=2200 + 3200 * v); b -= b.mean(); N = int(d * SR); y = np.zeros(N + L); y[:L] = b
    for i in range(L, N + L, L - 1):   # Karplus-Strong, one period per step
        j = min(N + L, i + L - 1); seg = y[i - L:j - L]; nx = y[i - L + 1:j - L + 1]; y[i:j] = .4975 * (seg + nx[:len(seg)])
    y = y[L:]; t = np.arange(N) / SR
    return (y + .5 * f(y, 90, 260)) * np.minimum(1, (d - t) * 6) * .5
def pad(ms, d, g=.03):
    t = np.arange(int(d * SR)) / SR; x = sum(np.sin(2 * np.pi * hz(m) * q * t + m * q) / (1 + i) for m in ms for i, q in enumerate((1, 1.003, 2.001)))
    return x * np.minimum(1, t / 1.6) * np.minimum(1, (d - t) / 1.6) * g
def noise(d, lo, hi, a=.02, r=.3):
    t = np.arange(int(d * SR)) / SR; return f(rg.standard_normal(len(t)), lo, hi) * np.minimum(1, t / a) * np.minimum(1, np.maximum(0, (d - t) / r))
def sfx(k):
    x, sr = sf.read(here / "sfx" / f"{k}.wav"); x = x.mean(1) if x.ndim > 1 else x; g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g); return x / (abs(x).max() + 1e-9)
def tone(fr, d, g=.2):
    t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * fr * t) * np.minimum(1, t * 200) * np.exp(-t * 5 / d) * g
def crowd(d, seed=0):
    """cafeteria murmur: several voices reading at once, blurred so no words can be made out"""
    from kokoro_onnx import Kokoro
    c = here / "build" / "crowd.npy"
    if not c.exists():
        k = Kokoro(*sys.argv[2:4]); line = "Did you see it? No, I was there yesterday, and then she said we could all go after class. Are you eating that? Come on, sit down, I will tell you the rest later."
        x = np.zeros(SR * 14)
        for i, v in enumerate(["am_puck", "af_bella", "am_fenrir", "af_nicole", "af_sky", "am_eric", "bf_emma"]):
            a, sr = k.create(line, voice=v, speed=1.1 + .05 * i, lang="en-us"); a = resample_poly(a, 2, 1); a = np.roll(np.resize(a, len(x)), i * 61000); x += a / a.std()
        np.save(c, f(x, 180, 1500) * .03)
    x = np.resize(np.load(c), int(d * SR)); t = np.arange(len(x)) / SR; return x * np.minimum(1, t / .3) * np.minimum(1, (d - t) / .4)
def arps(fn, chords, t0, t1, beat, bus, g=.5, v=.7, pat=(0, 2, 1, 3, 2, 1), hum=.012, wetg=.5):
    i, t = 0, t0
    while t < t1 - .05:
        ch = chords[(i // len(pat)) % len(chords)]; k = i % len(pat); m = ch[pat[k] % len(ch)]; x = fn(m, v=v * (1 if k == 0 else .85)); q = max(0, t + rg.uniform(-hum, hum)); ga = g * (1.1 if k == 0 else .8) * rg.uniform(.88, 1.08)
        cut = int((t1 - q) * SR) + int(.35 * SR); x = x[:cut].copy(); x[-int(.3 * SR):] *= np.linspace(1, 0, min(len(x), int(.3 * SR)))[-len(x):]
        add(bus, x, q, ga, (k - 2.5) * .09); add(wet, x, q, ga * wetg); i += 1; t += beat
def whoosh(t, g=.1): add(fx, noise(.4, 300, 2500, .15, .2), t - .15, g)
pop = lambda t, g=.25: add(fx, tone(880, .12, .3) + np.pad(tone(1320, .1, .25), (0, int(.02 * SR))), t, g)

if name == "headphones":
    A = [[45, 57, 60, 64], [41, 57, 60, 65], [48, 55, 60, 64], [43, 55, 59, 62]]
    arps(piano, A, 0, S[10] - .3, .46, music); arps(piano, [[45, 57, 60, 64], [41, 53, 60, 65]], S[10], S[14] - .2, .62, music, .38, .5)
    for i in range(0, int(S[14]), 11): add(wet, pad([[45, 52, 60], [41, 53, 60]][i // 11 % 2], 12), i, .8)
    # silence on the reveal, then the last four notes alone
    end = S[16]
    for i, m in enumerate([64, 60, 57, 52]): x = piano(m, 4.5, .5); add(music, x, end + .9 + i * .62, .6); add(wet, x, end + .9 + i * .62, .6)
    add(wet, pad([45, 52, 57], 4.6), end - .1, .9)
    b = f(np.resize(sfx("bus_interior"), n), hi=900); q = np.ones(n) * .10; mir = slice(int((S[8] - .2) * SR), int((S[10] - .2) * SR)); q[mir] = .0
    q[int((S[13] - .2) * SR):int((S[14] - .2) * SR)] = .04; q = fftconvolve(q, np.ones(4800) / 4800, "same"); fx += (b / b.std() * .12 * q)[:, None]
    whoosh(S[2] + .3, .09); add(fx, sfx("footstep_01"), S[2] + .75, .12)
    for i in range(7): add(fx, sfx(f"footstep_0{i % 2 + 1}"), S[10] + .15 + i * .42, .10 + .1 * np.sin(i / 6 * np.pi), .7 - i * .22)
    for t in (S[9] + .15, S[9] + 1.55): add(fx, sfx("pop"), t, .10)
    add(fx, sfx("air_hiss_1"), S[14] - .1, .12)
    for i in range(3): add(fx, tone(2600 - 300 * i, .09, .3), S[14] + 1.0 + i * .13, .22)
    whoosh(S[16] + 1.75, .07)
elif name == "song":
    G = [[43, 55, 59, 62], [42, 57, 62, 66], [40, 55, 59, 64], [48, 55, 60, 64]]; six = (0, 2, 3, 1, 3, 2)
    for i, (a, m) in enumerate([(.2, [55, 62]), (S[1] - .1, [52, 59]), (S[2] - .1, [48, 55]), (S[3] - .1, [50, 57])]): add(wet, pad(m, 4.6), a, 1.3); add(music, piano(m[1] + 12, 4, .5), a + .1, .4); add(wet, piano(m[1] + 12, 4, .5), a + .1, .5)
    add(fx, tone(1568, .8, .3) + tone(2093, .8, .2), S[3] + .75, .22); pop(S[3] + .55, .15)
    # day 9: halting, wrong notes. day 30: nearly there. day 52 and 61: the song
    for t, m in zip([.0, .7, 1.25, 2.3, 2.75, 3.5], [43, 59, 63, 43, 58, 62]): add(music, pluck(m, 1.2, .5), S[4] - .1 + t, .5); add(wet, pluck(m, 1.2, .5), S[4] - .1 + t, .15)
    arps(pluck, G, S[5] - .2, S[5] + 1.5, .3, music, .5, .7, six, .035, .15)
    for t in (S[5] + 1.5, S[5] + 1.72, S[5] + 1.94): add(fx, noise(.12, 60, 300, .002, .1), t, 1.1, -.7)
    arps(pluck, G, S[6] - .2, S[7] - .35, .26, music, .6, .85, six, .01, .3)
    arps(pluck, G, S[7] - .2, S[11] - .2, .26, music, .72, 1, six, .008, .9); add(wet, pad([43, 50, 59, 62], S[11] - S[7]), S[7], 1.4)
    x = np.zeros(int(3.6 * SR))
    for t in rg.uniform(0, 3.3, 420): c = noise(.03, 700, 3800, .001, .028) * rg.uniform(.2, 1); i = int(t * SR); x[i:i + len(c)] += c[:len(x) - i]
    t = np.arange(len(x)) / SR; add(fx, x * np.minimum(1, t / .8) * np.minimum(1, (3.6 - t) / 1.2), S[10] - .3, .16)
    pop(S[11] + .8, .5); pop(S[11] + 1.8, .4); add(wet, pad([40, 47], S[12] - S[11] + 1), S[11] - .2, 1.6)
    for i in range(4): add(fx, sfx(f"footstep_0{i % 2 + 1}"), S[12] - .1 + i * .32, .12, .6 - i * .15)
    add(wet, pad([48, 55, 64], S[14] - S[12]), S[12], 1.2); add(wet, pad([45, 52, 60], S[16] - S[14] + .4), S[14], 1.2)
    for a, m in [(S[12], 64), (S[13], 62), (S[13] + 2, 59), (S[14], 57), (S[15], 60)]: add(music, piano(m, 4, .5), a, .5); add(wet, piano(m, 4, .5), a, .5)
    # same halting first notes as day 9, then they find it: the end leads back into the start
    for t, m in zip([.0, .55, 1.0], [43, 59, 63]): add(music, pluck(m, 1, .5), S[16] - .1 + t, .5)
    arps(pluck, G, S[16] + 1.6, T["total"] - .3, .26, music, .6, .9, six, .01, .5)
elif name == "call":
    C = [[48, 55, 60, 64], [45, 55, 60, 64], [41, 53, 57, 64], [43, 55, 59, 62]]
    arps(piano, C, 0, S[5] - .25, .44, music, .42, .6); add(fx, crowd(S[5]), 0, .42)
    x = np.arange(int(1.1 * SR)) / SR; r = (np.sin(2 * np.pi * 740 * x) + np.sin(2 * np.pi * 932 * x) * .8 + .3 * np.sin(2 * np.pi * 1480 * x)) * (np.sin(2 * np.pi * 11 * x) > 0) * np.minimum(1, (1.1 - x) * 12) * .16; r = f(r, 300, 6000)
    ring0 = S[5] - .12; add(fx, r, ring0, .7); add(wet, r, ring0, .35); add(fx, r[:int(.9 * SR)], ring0 + 2.0, .7)
    for k in range(2): add(fx, noise(1.0, 90, 200, .02, .1), ring0 + 2 * k, .3)
    a = S[6] - .2; add(fx, crowd(S[7] - a), a, 1.0); add(wet, pad([38, 45, 46], S[7] - a + .3), a, 2)
    for i, m in enumerate([57, 60, 64, 62, 60, 57, 55, 52]): t = S[7] + i * 1.05; x = piano(m, 4, .5); add(music, x, t, .5); add(wet, x, t, .7)
    add(wet, pad([45, 52, 60], S[10] - S[7] + .5), S[7] - .2, 1.2); d = f(rg.standard_normal(int((S[10] - S[7]) * SR)), hi=160); add(fx, d, S[7] - .2, .1)
    for i in range(6): add(fx, sfx(f"footstep_0{i % 2 + 1}"), S[10] + i * .36, .13, -.7 + i * .1)
    add(fx, crowd(S[14] - S[10] + 14), S[10] - .2, .16); arps(piano, [C[1], C[2]], S[10], S[13] - .2, .56, music, .36, .5)
    add(wet, pad([45, 52], S[14] - S[13] + 1), S[13] - .1, 1.5)
    arps(piano, [C[2], C[1]], S[14], S[16] - .1, .62, music, .3, .45); arps(piano, [C[2], C[3], C[0]], S[16], S[17] + .4, .4, music, .48, .75)
    for m in (48, 55, 64, 67, 72): x = piano(m, 4.5, .8); add(music, x, S[17] + .75, .5); add(wet, x, S[17] + .75, .7)
    add(wet, pad([48, 55, 64], T["total"] - S[16]), S[16], 1.3); add(fx, sfx("tick"), S[17] + .8, .3)
    for l, o in ((2, .5), (3, 1.0), (4, .2), (8, .3), (9, .1), (12, .15), (12, 1.3), (14, .4), (15, 1.7), (16, .2)): add(fx, sfx("pop"), S[l] + o, .08)

elif name == "hoodie":
    A = [[50, 57, 62, 65], [46, 58, 62, 65], [41, 57, 60, 65], [48, 55, 60, 64]]; B = [[41, 57, 60, 65], [48, 55, 60, 64], [50, 57, 62, 65], [46, 58, 62, 65]]
    arps(piano, A, 0, S[7] - .2, .5, music, .46, .65); arps(piano, B, S[7], S[11] - .2, .42, music, .5, .78); add(wet, pad([53, 60, 65], S[11] - S[7]), S[7], 1.1)
    arps(piano, B, S[12], S[13] - .1, .28, music, .46, .85)
    wind = f(rg.standard_normal(n), 250, 900); g = np.zeros(n)
    for a, b, v in ((S[1], S[3], .05), (S[4], S[6], .06), (S[12], S[13], .05)): g[int((a - .2) * SR):int((b - .2) * SR)] = v
    fx += (wind * fftconvolve(g, np.ones(9600) / 9600, "same") * (1 + .5 * np.sin(np.arange(n) / SR * 1.7)))[:, None]
    whoosh(S[2] + 1.8, .10); whoosh(S[9] + 1.1, .07); pop(S[6] + .3, .16); pop(S[6] + 1.3, .16)
    for i in range(7): add(fx, sfx(f"footstep_0{i % 2 + 1}"), S[12] - .1 + i * .3, .14, -.6 + i * .2)
    for i, m in enumerate([62, 57, 53, 50]): x = piano(m, 4, .5); add(music, x, S[13] + i * .95, .5); add(wet, x, S[13] + i * .95, .6)
    add(wet, pad([38, 45], S[15] - S[14] + .5), S[14] - .2, 1.6)
    for i, m in enumerate([65, 62, 60, 57, 50]): x = piano(m, 4.5, .5); add(music, x, S[15] + 1.7 + i * .55, .55); add(wet, x, S[15] + 1.7 + i * .55, .65)
elif name == "ticket":
    A = [[43, 55, 59, 62], [40, 55, 59, 64], [48, 55, 60, 64], [50, 57, 62, 66]]
    arps(piano, A, 0, S[6] - .2, .48, music, .46, .65); add(wet, pad([43, 50, 59], S[6]), 0, .8)
    arps(piano, [A[2], A[3]], S[6], S[6] + 1.4, .24, music, .5, .85)
    add(fx, crowd(S[2]), 0, .3); cheer = crowd(S[9] - S[6]) + f(rg.standard_normal(len(crowd(S[9] - S[6]))), 500, 2600) * .012; q = np.arange(len(cheer)) / SR; add(fx, cheer * np.clip((q - 1.4) * 3, .15, 1), S[6] - .1, 1.0)
    add(fx, noise(.12, 60, 260, .002, .1), S[6] + .55, 1.4); whoosh(S[6] + 1.0, .12)
    r = f(rg.standard_normal(int((S[4] - S[3]) * SR)), 900, 6000); add(fx, r, S[3] - .2, .035)
    for i, m in enumerate([62, 59, 55, 52, 50]): x = piano(m, 4, .5); add(music, x, S[9] + i * .8, .5); add(wet, x, S[9] + i * .8, .6)
    add(wet, pad([40, 47, 55], S[11] - S[10] + .5), S[10] - .2, 1.2)
    for i in range(12): add(fx, noise(.07, 1200, 5000, .003, .05), S[11] + i * .13, .12)
    arps(piano, [A[2], A[3], A[1], A[0]], S[12] - .2, S[15] - .3, .44, music, .5, .72); add(wet, pad([48, 55, 64], S[15] - S[12]), S[12], 1.1)
    x = piano(62, 4, .5); add(music, x, S[15], .5); add(wet, x, S[15], .8)
    arps(piano, [[43, 55, 62, 67], [48, 60, 64, 67], [43, 59, 62, 67]], S[16], T["total"] - .3, .3, music, .55, .9); add(wet, pad([43, 55, 59, 62], T["total"] - S[16]), S[16], 1.7)
    for i in range(5): add(fx, sfx(f"footstep_0{i % 2 + 1}"), S[16] + .9 + i * .24, .13, -.6 + i * .1)
elif name == "party":
    A = [[41, 57, 60, 65], [48, 55, 60, 64], [46, 58, 62, 65], [48, 58, 60, 64]]; M = [[50, 57, 62, 65], [46, 58, 62, 65]]
    arps(piano, A, 0, S[5] - .2, .38, music, .48, .75); arps(piano, M, S[5], S[7] - .2, .62, music, .4, .5); add(wet, pad([50, 57, 65], S[7] - S[5]), S[5], .9)
    for t in np.arange(S[4] - .1, S[7] - .2, 1.0): add(fx, sfx("tick"), t, .16)
    for t in (S[7] + .85, S[7] + 1.35): x = tone(1319 if t < S[7] + 1 else 1047, 1.3, .35); add(fx, x, t, .55); add(wet, x, t, .25)
    arps(piano, A, S[8], S[9] - .2, .22, music, .46, .85)
    for i in range(8): add(fx, sfx(f"footstep_0{i % 2 + 1}"), S[8] - .1 + i * .23, .16, -.4 + i * .1)
    add(fx, sfx("air_hiss_1"), S[9], .05)
    for i, m in enumerate([62, 58, 57, 53, 50, 53, 57]): x = piano(m, 4, .5); add(music, x, S[9] + .5 + i * 1.0, .45); add(wet, x, S[9] + .5 + i * 1.0, .6)
    add(wet, pad([46, 53, 62], S[12] - S[10]), S[10], 1.0); pop(S[11] + .2, .2)
    arps(piano, A, S[12] + 1.9, S[15] - .3, .32, music, .5, .82); add(wet, pad([53, 60, 65], S[15] - S[12] - 1.5), S[12] + 1.7, 1.1); whoosh(S[12] + .7, .07); whoosh(S[12] + 2.2, .07)
    add(fx, crowd(S[15] - S[14]), S[14] - .2, .3)
    arps(piano, A, S[15], T["total"] - .3, .34, music, .52, .85); add(wet, pad([53, 57, 60, 65], T["total"] - S[16]), S[16], 1.6); x = tone(1319, 1.3, .35); add(fx, x, S[16] - .35, .4); add(fx, x * .8, S[16] - .05, .3)
else: sys.exit(f"no score for {name}")

t = np.arange(int(2.4 * SR)) / SR; ir = np.stack([f(rg.standard_normal(len(t)), 150, 4200) * np.exp(-t * 2.9) for _ in range(2)], 1); ir /= np.sqrt((ir ** 2).sum(0))
rev = np.stack([fftconvolve(wet[:, k], ir[:, k])[:n] for k in range(2)], 1)
v, sr = sf.read(out / "voice.wav"); v = resample_poly(v, 2, 1)[:n]; v = np.pad(v, (0, n - len(v))); v = f(v, lo=75); v += .22 * f(v, 120, 260)
env = np.sqrt(np.maximum(0, fftconvolve(v ** 2, np.ones(1440) / 1440, "same"))); v *= (np.maximum(env, 1e-4) / .1) ** -.25 * np.minimum(1, env / .004)
vr = np.stack([fftconvolve(v, ir[:, k] * np.exp(-t * 9))[:n] for k in range(2)], 1)
duck = fftconvolve((env > .01).astype(float), np.hanning(16000) / np.hanning(16000).sum(), "same"); duck = (1 - .42 * duck)[:, None]
bed = (music * .75 + rev * .55) * duck * .55 + fx * (1 - .3 * (1 - duck)) * .8
mix = v[:, None] * 1.0 + vr * .10 + bed
fade = np.ones(n); fade[-int(.35 * SR):] = np.linspace(1, 0, int(.35 * SR)); mix *= fade[:, None]
db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9); sp = env > .02
print(name, "voice over bed while speaking: %.1f dB" % (db(v[sp]) - db(bed[sp].mean(1))), "bed in gaps %.1f dB" % db(bed[~sp]))
sf.write(out / "mix.wav", mix / abs(mix).max() * .9, SR, subtype="PCM_24")
