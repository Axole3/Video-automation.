"""More night-series sets for the 20-video batch: restaurant table, camera/polaroid photo, car at night
(with rear-view mirror), rooftop under the stars, gym, city bus, concert tickets, concert/karaoke
stage, pencil drawing, night beach (name in the sand). Plus a hook title for the first seconds and
per-video casting (a different man, woman and rival in every video).
Characters are read from night_kit at draw time, so swapping nk.MAN / nk.WOMAN / nk.RIVAL recasts."""
import copy
import math

import cairo

import night_kit as nk
from clay import W, H, rgb, mix, dark, light, blob, capsule, clay_box, draw_char, lamp_glow, soft_shadow
from night_kit import ease, text, bokeh_bg, back_head_fg, draw_back, couple_photo


def cast(base, **kw):
    ch = copy.copy(base)
    ch.__dict__.update(kw)
    return ch


def stars(c, t, n=70):
    for k in range(n):
        x = (k * 389) % W
        y = 60 + (k * 211) % 900
        a = 0.35 + 0.35 * math.sin(t * 1.7 + k * 1.3)
        c.set_source_rgba(1, 1, 1, a)
        c.arc(x, y, 2 + (k % 3), 0, 2 * math.pi)
        c.fill()


def night_sky(c, t, top=(0.02, 0.03, 0.09), bot=(0.1, 0.12, 0.26), y1=1300):
    g = cairo.LinearGradient(0, 0, 0, y1)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bot)
    c.set_source(g)
    c.rectangle(0, 0, W, y1)
    c.fill()
    stars(c, t)


def skyline(c, y=1300, col=rgb("#141a2a")):
    for k in range(9):
        x = -60 + k * 140
        hgt = 260 + (k * 173) % 330
        clay_box(c, x, y - hgt, 132, hgt + 40, 6, col)
        for wy in range(int(y - hgt + 30), int(y), 60):
            for wx in (x + 22, x + 78):
                if (wx * 7 + wy * 3 + k) % 5 < 2:
                    c.set_source_rgba(1, 0.82, 0.5, 0.45)
                    c.rectangle(wx, wy, 28, 34)
                    c.fill()


# ------------------------------------------------------------------ restaurant / dinner table
def table_scene(c, spec, t, prog):
    dark_ = spec.get("dark")
    bokeh_bg(c, t, cols=((1.0, 0.7, 0.4), (0.9, 0.45, 0.35), (1.0, 0.85, 0.6)))
    if spec.get("couple"):
        draw_char(c, nk.RIVAL, 710, 1720, 1.1, t, dict(mood="grin", look=-0.5, blink_seed=5))
        draw_char(c, nk.WOMAN, 370, 1730, 1.1, t, dict(mood="laugh", look=0.5, lean=0.06, blink_seed=6))
    elif spec.get("woman"):
        draw_char(c, nk.WOMAN, 540, 1720, 1.15, t, dict(mood=spec.get("mood", "smile"), look=0.1, blink_seed=6))
    elif spec.get("man"):
        draw_char(c, nk.MAN, 540, 1720, 1.15, t, dict(mood="sad", head_tilt=0.06, blink_seed=2))
    else:                                       # empty chair
        clay_box(c, 380, 1050, 320, 520, 60, rgb("#4a2f24"))
        clay_box(c, 410, 1080, 260, 440, 50, rgb("#5c3a2c"))
    # table + cloth
    clay_box(c, -40, 1430, W + 80, 600, 30, rgb("#efe6d8"))
    clay_box(c, -40, 1430, W + 80, 60, 30, rgb("#f8f2e8"))
    for x in (230, 850):                        # plates
        blob(c, x, 1560, 150, 50, rgb("#fbfaf6"))
        blob(c, x, 1556, 100, 32, rgb("#e9e2d6") if not spec.get("food") else rgb("#e0a24a"))
    if spec.get("heart"):
        blob(c, 540, 1600, 110, 40, rgb("#f4eee4"))
        blob(c, 540, 1590, 80, 26, rgb("#b98457"))
        for sx in (-1, 1):
            blob(c, 540 + sx * 14, 1586, 16, 12, rgb("#f6ebdc"))
        blob(c, 540, 1596, 14, 10, rgb("#f6ebdc"))
    # candle
    clay_box(c, 520, 1400, 40, 130, 10, rgb("#f3eadb"))
    if not dark_ or prog < 0.4:
        fl = 1 + 0.12 * math.sin(t * 13)
        blob(c, 540, 1380, 14 * fl, 30 * fl, rgb("#ffcf6a"))
        lamp_glow(c, 540, 1380, 320, col=(1, 0.78, 0.45), a=0.55)
    if dark_:
        c.set_source_rgba(0, 0.01, 0.05, min(0.7, prog * 1.2))
        c.paint()


# ------------------------------------------------------------------ photo: camera viewfinder / polaroid
def photo_scene(c, spec, t, prog):
    if spec.get("torn"):
        bokeh_bg(c, t, cols=((0.5, 0.6, 0.9),))
        c.save()
        c.translate(540, 900)
        c.rotate(-0.05)
        clay_box(c, -330, -420, 660, 800, 14, rgb("#f7f4ee"))
        c.rectangle(-290, -380, 580, 600)
        c.clip()
        bokeh_bg(c, t, cols=((1, 0.6, 0.6), (1, 0.85, 0.5)))
        couple_photo(c, 0, 230, 1.15, t, a=nk.WOMAN, b=nk.RIVAL, mood_a="laugh", mood_b="grin")
        c.restore()
        # the torn-off piece with him on it, fallen below
        c.save()
        c.translate(820, 1560)
        c.rotate(0.5)
        clay_box(c, -110, -150, 220, 300, 10, rgb("#efeae2"))
        c.rectangle(-90, -130, 180, 220)
        c.clip()
        draw_char(c, nk.MAN, 0, 260, 0.55, t, dict(mood="smile", blink_seed=3))
        c.restore()
        return
    bokeh_bg(c, t, cols=((1, 0.6, 0.5), (0.9, 0.5, 0.8), (1, 0.85, 0.5)))
    couple_photo(c, 540, 1500, 1.9, t, a=nk.WOMAN, b=nk.RIVAL, mood_a="laugh", mood_b="grin")
    # viewfinder overlay
    c.set_source_rgba(1, 1, 1, 0.85)
    c.set_line_width(8)
    for (x, y, dx, dy) in ((120, 300, 1, 1), (960, 300, -1, 1), (120, 1500, 1, -1), (960, 1500, -1, -1)):
        c.move_to(x, y + dy * 90)
        c.line_to(x, y)
        c.line_to(x + dx * 90, y)
        c.stroke()
    c.set_source_rgba(1, 1, 1, 0.25)
    c.set_line_width(2)
    for k in (1, 2):
        c.move_to(120 + 280 * k, 300)
        c.line_to(120 + 280 * k, 1500)
        c.move_to(120, 300 + 400 * k)
        c.line_to(960, 300 + 400 * k)
    c.stroke()
    blob(c, 540, 1700, 80, 80, rgb("#f4f4f4"))
    blob(c, 540, 1700, 62, 62, rgb("#dcdcdc"))
    if spec.get("flash") and 0.35 < prog < 0.5:
        c.set_source_rgba(1, 1, 1, 1 - abs(prog - 0.42) / 0.08)
        c.paint()


# ------------------------------------------------------------------ car at night
def car_scene(c, spec, t, prog):
    night_sky(c, t, y1=1100)
    c.save()
    c.translate(-(t * 60) % 280, 0)
    for k in range(10):                         # city lights sliding past
        lamp_glow(c, k * 280 + 60, 760 + 60 * math.sin(k * 1.7), 90, col=(1, 0.75, 0.4), a=0.5)
        lamp_glow(c, k * 280 + 200, 900, 60, col=(0.6, 0.7, 1.0), a=0.4)
    c.restore()
    if spec.get("rain", True):
        c.set_source_rgba(0.8, 0.85, 1, 0.25)
        c.set_line_width(3)
        for k in range(40):
            x = (k * 97 + t * 30) % W
            y = (k * 173 + t * 400) % 1100
            c.move_to(x, y)
            c.line_to(x - 6, y + 40)
        c.stroke()
    # dashboard
    clay_box(c, -40, 1100, W + 80, 900, 60, rgb("#12141b"))
    clay_box(c, 120, 1180, 300, 120, 20, rgb("#0b0d12"))
    lamp_glow(c, 270, 1240, 180, col=(0.4, 0.7, 1.0), a=0.35)
    if spec.get("music"):
        clay_box(c, 620, 1180, 330, 120, 20, rgb("#0d1a2c"))
        clay_box(c, 650, 1260, 270 * (0.2 + 0.7 * prog), 12, 6, rgb("#6fa8ff"))
        text(c, "su canción", 785, 1225, 30, col=(0.8, 0.9, 1), center=True)
        lamp_glow(c, 785, 1240, 200, col=(0.4, 0.6, 1.0), a=0.4)
    # steering wheel
    c.set_source_rgb(0.08, 0.08, 0.1)
    c.set_line_width(48)
    c.arc(330, 1560, 230, 0, 2 * math.pi)
    c.stroke()
    # rear-view mirror with the back seat in it
    mx, my, mw, mh = 250, 130, 580, 300
    clay_box(c, mx - 12, my - 12, mw + 24, mh + 24, 40, rgb("#0c0d10"))
    c.save()
    nk.rrect(c, mx, my, mw, mh, 32) if hasattr(nk, "rrect") else c.rectangle(mx, my, mw, mh)
    c.clip()
    c.set_source_rgb(0.12, 0.13, 0.2)
    c.paint()
    rear = spec.get("rear")
    if rear == "woman":
        draw_char(c, nk.WOMAN, mx + mw / 2, my + 150 + 640 * 0.6, 0.6, t,
                  dict(mood=spec.get("mood", "sad"), look=0.3, blink_seed=6))
    elif rear == "couple":
        draw_char(c, nk.RIVAL, mx + mw * 0.7, my + 140 + 640 * 0.55, 0.55, t, dict(mood="grin", look=-0.5, blink_seed=5))
        draw_char(c, nk.WOMAN, mx + mw * 0.32, my + 160 + 640 * 0.55, 0.55, t, dict(mood="laugh", look=0.5, lean=0.1,
                                                                      blink_seed=6))
    c.restore()
    capsule(c, 540, 0, 540, my - 10, 16, rgb("#0c0d10"))
    back_head_fg(c, nk.MAN)


# ------------------------------------------------------------------ rooftop under the stars
def rooftop_scene(c, spec, t, prog):
    night_sky(c, t, y1=1400)
    blob(c, 820, 300, 90, 90, rgb("#f3efe0"))
    lamp_glow(c, 820, 300, 320, col=(0.9, 0.92, 1.0), a=0.3)
    if spec.get("shooting") and prog < 0.6:
        k = prog / 0.6
        c.set_source_rgba(1, 1, 1, 1 - k)
        c.set_line_width(4)
        c.move_to(200 + 500 * k, 200 + 200 * k)
        c.line_to(120 + 500 * k, 160 + 200 * k)
        c.stroke()
    skyline(c, 1400)
    clay_box(c, -40, 1480, W + 80, 500, 10, rgb("#262a36"))
    clay_box(c, -40, 1440, W + 80, 70, 10, rgb("#343949"))
    if spec.get("couple"):
        draw_back(c, nk.RIVAL, 640, 1560, 0.75, t)
        draw_back(c, nk.WOMAN, 430, 1570, 0.7, t)
    else:
        if spec.get("woman"):
            draw_back(c, nk.WOMAN, 400, 1570, 0.7, t)
        draw_back(c, nk.MAN, 660 if spec.get("woman") else 540, 1560, 0.75, t)


# ------------------------------------------------------------------ gym
def gym_scene(c, spec, t, prog):
    c.set_source_rgb(0.07, 0.08, 0.11)
    c.paint()
    for y in (140, 220):                        # neon strips
        clay_box(c, 80, y, 920, 14, 7, rgb("#7fd4ff"))
        lamp_glow(c, 540, y, 600, col=(0.45, 0.8, 1.0), a=0.15)
    clay_box(c, 60, 360, 960, 900, 20, rgb("#1b2230"))       # mirror wall
    c.set_source_rgba(1, 1, 1, 0.06)
    c.set_line_width(40)
    c.move_to(200, 1260)
    c.line_to(520, 360)
    c.stroke()
    clay_box(c, -40, 1260, W + 80, 700, 10, rgb("#22242b"))
    for k in range(6):                          # dumbbell rack
        x = 120 + k * 150
        capsule(c, x, 1340, x + 90, 1340, 10, rgb("#8a8f99"))
        blob(c, x, 1340, 26, 30, rgb("#2d3038"))
        blob(c, x + 90, 1340, 26, 30, rgb("#2d3038"))
    lift = 0.6 + 1.3 * (0.5 + 0.5 * math.sin(t * 3))

    def bell(x, y):
        capsule(c, x - 40, y, x + 40, y, 9, rgb("#9aa0aa"))
        blob(c, x - 44, y, 20, 26, rgb("#2d3038"))
        blob(c, x + 44, y, 20, 26, rgb("#2d3038"))
    if spec.get("couple"):
        draw_char(c, nk.RIVAL, 660, 1800, 0.95, t, dict(mood="grin", look=-0.5, blink_seed=5))
        draw_char(c, nk.WOMAN, 420, 1800, 0.92, t, dict(mood="laugh", look=0.5, lean=0.06, blink_seed=6))
        if spec.get("man"):
            draw_char(c, nk.MAN, 960, 1880, 0.6, t, dict(mood="sad", look=-0.6, blink_seed=2))
        return
    if spec.get("rival"):
        draw_char(c, nk.RIVAL, 540, 1820, 1.05, t, dict(mood="grin", arm_r=lift, blink_seed=5))
        return
    if spec.get("woman"):
        draw_char(c, nk.WOMAN, 360 if spec.get("man") else 540, 1800, 0.95, t,
                  dict(mood="smile", look=0.5, blink_seed=6))
    if spec.get("man"):
        x = 700 if spec.get("woman") else 540
        draw_char(c, nk.MAN, x, 1820, 1.0, t, dict(mood="nervous" if spec.get("woman") else "sad",
                                                    arm_r=lift if not spec.get("woman") else 0.2,
                                                    look=-0.4, blink_seed=2))
        if not spec.get("woman"):
            bell(540 + 230 * math.sin(lift) * 1.0, 1820 - 400 - 240 * math.cos(lift) * 0.6)


# ------------------------------------------------------------------ city bus
def bus_scene(c, spec, t, prog):
    c.set_source_rgb(0.1, 0.11, 0.15)
    c.paint()
    wx, wy, ww, wh = 80, 250, 920, 640          # long side window
    c.save()
    c.rectangle(wx, wy, ww, wh)
    c.clip()
    night_sky(c, t, y1=wy + wh)
    c.translate(-(t * 220) % 300, 0)
    for k in range(8):
        lamp_glow(c, wx + k * 300, wy + 350 + 80 * math.sin(k), 120, col=(1, 0.75, 0.4), a=0.55)
    c.restore()
    c.set_source_rgba(0.8, 0.85, 1, 0.2)
    c.set_line_width(3)
    for k in range(25):
        x = wx + (k * 131) % ww
        y = wy + (k * 89 + t * 120) % wh
        c.move_to(x, y)
        c.line_to(x - 20, y + 10)
    c.stroke()
    c.set_source_rgb(0.05, 0.05, 0.07)
    c.set_line_width(24)
    c.rectangle(wx, wy, ww, wh)
    c.stroke()
    clay_box(c, 0, 120, W, 40, 10, rgb("#c9c3b4"))          # handrail
    lamp_glow(c, 540, 80, 500, col=(0.8, 0.9, 1.0), a=0.2)
    if spec.get("woman"):                       # she sits by the window, a few rows ahead
        draw_char(c, nk.WOMAN, 720, 1560, 1.0, t, dict(mood="neutral", look=0.7, blink_seed=6))
    for x, s in ((260, 1.0), (760, 1.0)):       # seat backs
        clay_box(c, x - 210, 1180, 420, 620, 70, rgb("#2c4a7a"))
        clay_box(c, x - 180, 1210, 360, 120, 50, rgb("#3a5d94"))
    back_head_fg(c, nk.MAN)


# ------------------------------------------------------------------ tickets
def tickets_scene(c, spec, t, prog):
    bokeh_bg(c, t, cols=((0.8, 0.4, 1.0), (0.3, 0.6, 1.0)))
    n = 1 if spec.get("one") else 2
    if spec.get("one"):
        clay_box(c, 240, 980, 600, 420, 40, rgb("#3b2a20"))   # wallet
    for k in range(n):
        c.save()
        c.translate(540 + (k - (n - 1) / 2) * 60, 880 + k * 90)
        c.rotate(-0.12 + 0.18 * k)
        clay_box(c, -300, -130, 600, 260, 22, rgb("#f4d46a") if k == 0 else rgb("#8fd0ff"))
        c.set_source_rgba(0, 0, 0, 0.35)
        c.set_line_width(4)
        c.set_dash([10, 10])
        c.move_to(160, -120)
        c.line_to(160, 120)
        c.stroke()
        c.set_dash([])
        text(c, "CONCIERTO", -70, -20, 52, col=(0.15, 0.12, 0.2), bold=True, center=True)
        text(c, "FILA 2  ·  ASIENTO %d" % (14 + k), -70, 50, 30, col=(0.2, 0.18, 0.25), center=True)
        c.restore()
    lamp_glow(c, 540, 900, 380, col=(1, 0.95, 0.8), a=0.25)


# ------------------------------------------------------------------ concert / karaoke stage
def concert_scene(c, spec, t, prog):
    c.set_source_rgb(0.03, 0.03, 0.07)
    c.paint()
    for k in range(5):                          # light beams
        a = -0.5 + k * 0.25 + 0.15 * math.sin(t * 0.8 + k)
        col = ((0.9, 0.3, 0.7), (0.3, 0.5, 1.0), (1.0, 0.8, 0.4))[k % 3]
        c.save()
        c.translate(150 + k * 195, 40)
        c.rotate(a)
        g = cairo.LinearGradient(0, 0, 0, 1500)
        g.add_color_stop_rgba(0, *col, 0.45)
        g.add_color_stop_rgba(1, *col, 0.0)
        c.set_source(g)
        c.move_to(-12, 0)
        c.line_to(12, 0)
        c.line_to(160, 1500)
        c.line_to(-160, 1500)
        c.close_path()
        c.fill()
        c.restore()
    stage = spec.get("stage")                   # "man" | "rival" on stage, else the crowd view
    if stage:
        clay_box(c, -40, 1500, W + 80, 500, 20, rgb("#1a1820"))
        who = nk.MAN if stage == "man" else nk.RIVAL
        lamp_glow(c, 540, 1100, 520, col=(1, 0.95, 0.85), a=0.35)
        draw_char(c, who, 540, 1560, 1.0, t, dict(mood="shy" if stage == "man" else "grin",
                                                  arm_r=1.9, blink_seed=4))
        capsule(c, 650, 960, 610, 1000, 12, rgb("#222222"))
        blob(c, 660, 950, 24, 30, rgb("#555555"))
        for k in range(9):                      # crowd heads in front
            blob(c, k * 135, 1870 + 20 * math.sin(t * 2 + k), 90, 100, rgb("#0a0a10"))
        return
    for k in range(10):
        blob(c, k * 120, 1500 + 30 * math.sin(k), 80, 90, rgb("#14121c"))
    if spec.get("couple"):
        draw_char(c, nk.RIVAL, 660, 1850, 1.0, t, dict(mood="grin", look=-0.4, arm_r=2.5, blink_seed=5,
                                                      bounce=0.6))
        draw_char(c, nk.WOMAN, 420, 1850, 0.95, t, dict(mood="laugh", look=0.4, arm_l=2.6, blink_seed=6,
                                                       bounce=0.8))
    for k in range(9):
        blob(c, k * 135, 1900 + 20 * math.sin(t * 2.5 + k), 90, 100, rgb("#08080d"))


# ------------------------------------------------------------------ pencil drawing of her
def drawing_scene(c, spec, t, prog):
    c.set_source_rgb(0.32, 0.22, 0.15)
    c.paint()
    for k in range(0, H, 90):
        c.set_source_rgba(0, 0, 0, 0.08)
        c.rectangle(0, k, W, 4)
        c.fill()
    c.save()
    c.translate(540, 900)
    c.rotate(0.03)
    clay_box(c, -360, -520, 720, 960, 12, rgb("#f6f2e8"))
    c.rectangle(-330, -490, 660, 900)
    c.clip()
    g = 0.55
    sketch = cast(nk.WOMAN, skin=(0.97, 0.96, 0.93), hair=(g * 0.5,) * 3, dress=(0.85, 0.85, 0.85),
                  shirt=(0.92, 0.92, 0.92), lips=(0.55, 0.55, 0.55), pants=(0.8, 0.8, 0.8),
                  nose_col=(0.75, 0.75, 0.75))
    reveal = min(1.0, 0.35 + prog * 1.2) if spec.get("drawing") else 1.0
    c.rectangle(-330, -490, 660, 900 * reveal)
    c.clip()
    draw_char(c, sketch, 0, 900, 1.45, t, dict(mood="smile", blink_seed=99))
    c.restore()
    capsule(c, 700, 1500, 960, 1300, 14, rgb("#e7b84b"))
    blob(c, 700, 1500, 14, 14, rgb("#3a3a3a"))
    if spec.get("torn"):
        c.set_source_rgba(0, 0, 0, 0.45)
        c.set_line_width(6)
        c.move_to(300, 400)
        for k in range(12):
            c.line_to(300 + 40 * k, 400 + (40 if k % 2 else 0) + 90 * k)
        c.stroke()


# ------------------------------------------------------------------ night beach
def beach_scene(c, spec, t, prog):
    night_sky(c, t, top=(0.02, 0.03, 0.08), bot=(0.12, 0.13, 0.28), y1=900)
    blob(c, 540, 330, 80, 80, rgb("#f4f0e2"))
    g = cairo.LinearGradient(0, 900, 0, 1250)
    g.add_color_stop_rgb(0, 0.06, 0.1, 0.2)
    g.add_color_stop_rgb(1, 0.1, 0.16, 0.28)
    c.set_source(g)
    c.rectangle(0, 900, W, 350)
    c.fill()
    for k in range(10):                         # moon path on the water
        c.set_source_rgba(1, 1, 0.9, 0.35 - k * 0.03)
        c.rectangle(540 - 60 + 10 * math.sin(t * 2 + k), 920 + k * 32, 120 - k * 6, 8)
        c.fill()
    g = cairo.LinearGradient(0, 1250, 0, H)
    g.add_color_stop_rgb(0, 0.42, 0.37, 0.33)
    g.add_color_stop_rgb(1, 0.28, 0.25, 0.24)
    c.set_source(g)
    c.rectangle(0, 1250, W, H - 1250)
    c.fill()
    name = spec.get("name")
    wash = spec.get("wash")
    if name:
        a = 1.0 - (ease((prog - 0.35) * 2.0) if wash else 0.0)
        if spec.get("writing"):
            a *= min(1.0, prog * 1.8)
        text(c, name, 540, 1560, 150, col=(0.2, 0.16, 0.14), bold=True, alpha=max(0.0, a) * 0.9, center=True)
    wave = 1250 + (ease(prog * 1.6) * 420 if wash else 30 + 20 * math.sin(t * 1.3))
    if wash:
        wave = 1250 + 450 * math.sin(min(1.0, prog * 1.2) * math.pi)
    c.set_source_rgba(0.75, 0.85, 0.95, 0.55)
    c.move_to(0, 1250)
    for x in range(0, W + 40, 40):
        c.line_to(x, wave + 18 * math.sin(x / 70 + t * 2))
    c.line_to(W, 1250)
    c.close_path()
    c.fill()
    if spec.get("couple"):
        x = 260 + 500 * prog
        draw_char(c, nk.RIVAL, x + 120, 1720, 0.7, t, dict(mood="grin", look=-0.4, bounce=0.4, blink_seed=5))
        draw_char(c, nk.WOMAN, x - 60, 1725, 0.68, t, dict(mood="laugh", look=0.4, bounce=0.4, blink_seed=6))
    elif spec.get("woman"):
        draw_char(c, nk.WOMAN, 260 + 500 * prog, 1720, 0.7, t, dict(mood="smile", bounce=0.4, blink_seed=6))
    elif spec.get("man"):
        draw_char(c, nk.MAN, 820, 1760, 0.75, t, dict(mood="sad" if not spec.get("hope") else "shy",
                                                       look=-0.6, blink_seed=2))


def cat(c, x, y, s=1.0):
    blob(c, x, y, 70 * s, 50 * s, rgb("#3b3b42"))
    blob(c, x + 60 * s, y - 40 * s, 40 * s, 36 * s, rgb("#3b3b42"))
    for sx in (-1, 1):
        c.move_to(x + 60 * s + sx * 30 * s, y - 60 * s)
        c.line_to(x + 60 * s + sx * 16 * s, y - 95 * s)
        c.line_to(x + 60 * s + sx * 2 * s, y - 66 * s)
        c.set_source_rgb(0.23, 0.23, 0.26)
        c.fill()
    for sx in (-1, 1):
        blob(c, x + 60 * s + sx * 14 * s, y - 44 * s, 6 * s, 7 * s, rgb("#e8d36a"))
    capsule(c, x - 60 * s, y, x - 110 * s, y - 70 * s, 10 * s, rgb("#3b3b42"))


def street_plus(c, spec, t, prog):
    nk.street_scene(c, spec, t, prog)
    if spec.get("cat"):
        cat(c, 800, 1730, 1.4)


SCENES = dict(table=table_scene, photo=photo_scene, car=car_scene, rooftop=rooftop_scene, gym=gym_scene,
              bus=bus_scene, tickets=tickets_scene, concert=concert_scene, drawing=drawing_scene,
              beach=beach_scene, street2=street_plus)


# ------------------------------------------------------------------ hook title (first seconds)
def make_caption(hook, size=54):
    def cap(c, words, t, end_card=False):
        nk.caption_plain(c, words, t, end_card, size)
        if hook and t < 3.2:
            a = min(1.0, t / 0.25) * min(1.0, (3.2 - t) / 0.4)
            lines = hook.split("\n")
            for k, ln in enumerate(lines):
                y = 250 + k * 86
                wdt = nk.tw(c, ln, 66) + 60
                c.set_source_rgba(0, 0, 0, 0.55 * a)
                nk.rrect(c, W / 2 - wdt / 2, y - 62, wdt, 84, 18) if hasattr(nk, "rrect") else None
                c.fill()
                text(c, ln, W / 2, y, 66, col=(1, 1, 1), bold=True, alpha=a, center=True)
    return cap
