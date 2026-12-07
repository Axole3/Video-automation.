"""Night-series scene kit: code-drawn moody blue sets in the style of the reference video
(rooms, mirror close-up, phone chat / lock screen / story / call, night street, hallway, party
window seen from outside, cake, letters, gifts) + white word-by-word captions."""
import math

import cairo

from clay import (W, H, Char, draw_char, rgb, light, dark, mix, blob, capsule, clay_box, clay_fill, rrect,
                  ellipse_path, soft_shadow, lamp_glow, grain_surface)
from story_ref import tw, draw_word

MAN = Char(skin=rgb("#e6b48f"), hair_style="short", hair=rgb("#2b211b"), shirt=rgb("#5d6b86"),
           pants=rgb("#2d3445"), nose=1.3, crooked=0.35, ears=1.4, buck_teeth=True, pimples=3,
           width=1.15, height=0.9, head=1.05, chin=1.15)
WOMAN = Char(skin=rgb("#f0c3a6"), hair_style="long", hair=rgb("#2a1a14"), shirt=rgb("#f2ece4"),
             dress=rgb("#a3263a"), pants=rgb("#2a2a33"), nose=0.78, lashes=True, lips=rgb("#b83a4a"),
             width=0.82, height=1.05, head=0.93, chin=0.85)
RIVAL = Char(skin=rgb("#e9b993"), hair_style="quiff", hair=rgb("#1f1510"), shirt=rgb("#f5f3ee"),
             jacket=rgb("#22252d"), pants=rgb("#1f2330"), nose=0.72, width=1.05, height=1.25, head=0.84,
             chin=1.45, legs=1.9, vshape=True)

NAVY = rgb("#1a2333")
FONT = "Poppins"


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def clean(s):
    return "".join(ch for ch in s if ord(ch) < 0x2000).strip()


def text(c, s, x, y, size, col=(1, 1, 1), bold=False, alpha=1.0, center=False):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    s = clean(s)
    e = c.text_extents(s)
    c.set_source_rgba(*col, alpha)
    c.move_to(x - (e.width / 2 + e.x_bearing if center else 0), y)
    c.show_text(s)
    return e.width


# ------------------------------------------------------------------ finishing
def night_finish(c, glow=(0.35, 0.45, 0.75), vign=0.7):
    g = cairo.RadialGradient(W * 0.5, H * 0.45, 100, W * 0.5, H * 0.5, H * 0.78)
    g.add_color_stop_rgba(0, *glow, 0.06)
    g.add_color_stop_rgba(1, 0, 0, 0.02, vign)
    c.set_source(g)
    c.paint()
    c.save()
    c.scale(2, 2)
    c.set_source_surface(grain_surface(), 0, 0)
    c.get_source().set_extend(cairo.EXTEND_REPEAT)
    c.paint()
    c.restore()


def cam(c, prog, z=0.05, cx=W / 2, cy=H * 0.55):
    s = 1 + z * prog
    c.translate(cx, cy)
    c.scale(s, s)
    c.translate(-cx, -cy)


# ------------------------------------------------------------------ characters from behind
def draw_back(c, ch, x, y, s, t, walk=False):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    sw = math.sin(t * 6) if walk else 0
    soft_shadow(c, 0, 0, 180, 30, 0.5)
    for k, sx in enumerate((-1, 1)):
        off = sw * 14 * (1 if k else -1)
        capsule(c, sx * 55, -170, sx * 58, -40 + off, 36, ch.pants)
        blob(c, sx * 60, -24 + off, 50, 26, rgb("#1d1714"))
    clay_box(c, -110, -420, 220, 270, 90, ch.shirt)
    for sx in (-1, 1):
        capsule(c, sx * 110, -380, sx * 128 + sw * 10 * sx, -210, 30, ch.shirt)
    blob(c, 0, -430, 40, 30, ch.skin)
    for sx in (-1, 1):
        blob(c, sx * 140, -560, 30 * ch.ears, 40 * ch.ears, ch.skin)
    blob(c, 0, -570, 150, 155, ch.hair if ch.hair_style != "long" else ch.hair)
    c.restore()


def back_head_fg(c, ch=None):
    """Big back-of-head silhouette in the foreground (looking at something)."""
    ch = ch or MAN
    c.save()
    c.translate(W / 2, H + 40)
    blob(c, 0, -120, 330, 260, dark(ch.shirt, 0.55))
    for sx in (-1, 1):
        blob(c, sx * 150, -420, 34 * ch.ears, 48 * ch.ears, dark(ch.skin, 0.45))
    blob(c, 0, -420, 165, 180, dark(ch.hair, 0.2))
    c.restore()


# ------------------------------------------------------------------ sets
def room_bg(c, t, lamp=True, door=True, dim=0.0):
    g = cairo.LinearGradient(0, 0, 0, 1300)
    g.add_color_stop_rgb(0, *dark(NAVY, 0.35))
    g.add_color_stop_rgb(1, *mix(NAVY, rgb("#34425e"), 0.6))
    c.set_source(g)
    c.rectangle(0, 0, W, 1300)
    c.fill()
    g = cairo.LinearGradient(0, 1300, 0, H)
    g.add_color_stop_rgb(0, 0.12, 0.09, 0.08)
    g.add_color_stop_rgb(1, 0.22, 0.16, 0.12)
    c.set_source(g)
    c.rectangle(0, 1300, W, H - 1300)
    c.fill()
    clay_box(c, 420, 330, 230, 290, 16, rgb("#4a3a2c"))      # picture frame
    clay_box(c, 445, 355, 180, 240, 10, rgb("#d6c19a"))
    lamp_glow(c, 535, 475, 160, a=0.25)
    if door:
        clay_box(c, 760, 560, 250, 760, 14, rgb("#3c2a20"))
        for k in range(3):
            clay_box(c, 790, 600 + k * 230, 190, 190, 10, rgb("#4a3427"))
        blob(c, 790, 950, 12, 12, rgb("#c9a45c"))
    if lamp:
        clay_box(c, 140, 900, 20, 430, 8, rgb("#2a2420"))
        blob(c, 150, 880, 90, 60, rgb("#f3dfb5"))
        lamp_glow(c, 150, 880, 520, a=0.42 * (1 - dim))
    if dim:
        c.set_source_rgba(0, 0.01, 0.05, dim)
        c.paint()


def balloons(c, t, n=5):
    cols = ("#c9324a", "#e9d8a6", "#c9324a", "#6c8fd6", "#e9d8a6")
    for k in range(n):
        x = 160 + k * 190
        y = 260 + 40 * math.sin(t * 1.3 + k)
        c.set_source_rgba(0.8, 0.8, 0.8, 0.5)
        c.set_line_width(2)
        c.move_to(x, y + 80)
        c.curve_to(x + 20, y + 300, x - 20, y + 500, x, y + 700)
        c.stroke()
        blob(c, x, y, 70, 85, rgb(cols[k % len(cols)]))


def wall_clock(c, x=870, y=250, r=80, hh=12, mm=0):
    blob(c, x, y, r, r, rgb("#efe6d6"))
    c.set_source_rgb(0.15, 0.12, 0.1)
    c.set_line_width(7)
    for a, L in ((hh % 12 / 12 + mm / 720, 0.5), (mm / 60, 0.75)):
        c.move_to(x, y)
        c.line_to(x + math.sin(a * 2 * math.pi) * r * L, y - math.cos(a * 2 * math.pi) * r * L)
        c.stroke()


def phone_in_hand(c, cx, cy, w, h, t, prog, draw_screen, shake=0.0):
    c.save()
    dx = math.sin(t * 60) * 6 * shake
    c.translate(cx + dx, cy)
    c.rotate(-0.03 + 0.01 * math.sin(t))
    soft_shadow(c, 0, h / 2 + 30, w * 0.6, 40, 0.6)
    blob(c, 30, h / 2 - 40, w * 0.42, h * 0.2, MAN.skin, rot=0.1)        # palm behind
    capsule(c, 40, h / 2 + 60, 120, h / 2 + 420, 150, MAN.skin)         # wrist / forearm
    clay_box(c, -w / 2 - 14, -h / 2 - 14, w + 28, h + 28, 70, rgb("#1b1d22"))
    c.save()
    rrect(c, -w / 2, -h / 2, w, h, 56)
    c.clip()
    c.translate(-w / 2, -h / 2)
    draw_screen(c, w, h, t, prog)
    c.restore()
    clay_box(c, -60, -h / 2 + 18, 120, 30, 15, rgb("#0b0c0f"))           # notch
    # fingers wrap the right edge, thumb on the left edge
    for k in range(4):
        blob(c, w / 2 + 4, 60 + k * 95, 40, 36, MAN.skin)
    blob(c, -w / 2 - 2, 260, 38, 80, MAN.skin, rot=0.25)
    c.restore()


def bokeh_bg(c, t, cols=((0.9, 0.3, 0.5), (0.3, 0.5, 0.9), (0.9, 0.7, 0.3))):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.05, 0.07, 0.12)
    g.add_color_stop_rgb(1, 0.1, 0.12, 0.2)
    c.set_source(g)
    c.paint()
    for k in range(14):
        x = (k * 173) % W
        y = 180 + (k * 297) % 1500
        col = cols[k % len(cols)]
        lamp_glow(c, x + 20 * math.sin(t * 0.5 + k), y, 70 + (k % 3) * 40, col=col, a=0.35)


# ------------------------------------------------------------------ phone screens
def chat_screen(spec):
    msgs = spec.get("msgs", [])
    status = spec.get("status", "en línea")

    def draw(c, w, h, t, prog):
        c.set_source_rgb(0.07, 0.09, 0.11)
        c.paint()
        text(c, "12:47", 70, 70, 28, bold=True)
        c.set_source_rgb(0.11, 0.14, 0.17)
        c.rectangle(0, 100, w, 150)
        c.fill()
        blob(c, 110, 175, 44, 44, rgb("#d98a9b"))
        text(c, "Ella ♥", 175, 168, 36, bold=True)
        online = status == "en línea"
        text(c, status, 175, 212, 26, col=(0.45, 0.85, 0.55) if online else (0.7, 0.7, 0.7))
        y = 320
        n_show = 1 + int(prog * len(msgs) * 1.4)
        for k, (who, s) in enumerate(msgs[:max(1, n_show)]):
            s = clean(s)
            c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            c.set_font_size(32)
            bw = min(w - 140, c.text_extents(s).width + 60)
            x = w - bw - 40 if who == "me" else 40
            clay_box(c, x, y, bw, 80, 26, rgb("#1f6f55") if who == "me" else rgb("#2a3138"))
            text(c, s, x + 30, y + 52, 32)
            if who == "me":
                tick = (0.35, 0.75, 1.0) if spec.get("seen") else (0.7, 0.7, 0.7)
                text(c, "✓✓", x + bw - 70, y + 74, 20, col=tick)
            y += 110
        if spec.get("seen"):
            text(c, "Visto", w - 140, y + 10, 26, col=(0.6, 0.65, 0.7))
        clay_box(c, 30, h - 130, w - 160, 80, 40, rgb("#1e2429"))
        if spec.get("typing"):
            vis = "¿quieres ver una pel"[:int((t * 8) % 20)]
            text(c, vis + ("|" if int(t * 2) % 2 else ""), 60, h - 78, 28)
        else:
            text(c, "Mensaje", 60, h - 78, 28, col=(0.5, 0.55, 0.6))
        blob(c, w - 80, h - 90, 40, 40, rgb("#1f8a62"))
    return draw


def couple_photo(c, x, y, s, t, a=None, b=None, mood_a="smile", mood_b="smile"):
    a, b = a or WOMAN, b or MAN
    draw_char(c, b, x + 120 * s, y, 0.55 * s, t, dict(mood=mood_b, look=-0.4, blink_seed=9))
    draw_char(c, a, x - 110 * s, y + 10 * s, 0.55 * s, t, dict(mood=mood_a, look=0.4, blink_seed=8))


def lock_screen(spec):
    def draw(c, w, h, t, prog):
        g = cairo.LinearGradient(0, 0, 0, h)
        g.add_color_stop_rgb(0, 0.85, 0.45, 0.38)
        g.add_color_stop_rgb(1, 0.25, 0.12, 0.25)
        c.set_source(g)
        c.paint()
        c.save()
        c.translate(w / 2, h * 0.95)
        if spec.get("photo"):
            couple_photo(c, 0, 0, 1.1, t, a=WOMAN, b=RIVAL, mood_a="laugh", mood_b="grin")
        else:
            couple_photo(c, 0, 0, 1.1, t, a=WOMAN, b=MAN)
        c.restore()
        text(c, "domingo, 22 de noviembre", w / 2, 190, 30, center=True)
        text(c, "1:12", w / 2, 340, 150, bold=True, center=True)
        if spec.get("note"):
            k = ease((prog - 0.12) * 4)
            if k > 0:
                y = -150 + 400 * k
                clay_box(c, 30, y, w - 60, 130, 34, rgb("#f1efea"))
                blob(c, 95, y + 65, 32, 32, rgb("#d98a9b"))
                text(c, "Ella ♥", 150, y + 52, 28, col=(0.1, 0.1, 0.1), bold=True)
                text(c, spec["note"], 150, y + 96, 26, col=(0.2, 0.2, 0.2))
    return draw


def story_screen(spec):
    def draw(c, w, h, t, prog):
        if spec.get("photo"):
            g = cairo.LinearGradient(0, 0, 0, h)
            g.add_color_stop_rgb(0, 0.55, 0.12, 0.22)
            g.add_color_stop_rgb(1, 0.15, 0.05, 0.12)
            c.set_source(g)
            c.paint()
            for k in range(9):
                lamp_glow(c, 60 + k * 70, 230 + 30 * math.sin(k), 40, col=(1, 0.8, 0.5), a=0.7)
            c.save()
            c.translate(w / 2, h * 0.97)
            couple_photo(c, 0, 0, 1.2, t, a=WOMAN, b=RIVAL, mood_a="laugh", mood_b="grin")
            c.restore()
        else:
            g = cairo.LinearGradient(0, 0, w, h)
            g.add_color_stop_rgb(0, 0.45, 0.2, 0.6)
            g.add_color_stop_rgb(1, 0.9, 0.4, 0.4)
            c.set_source(g)
            c.paint()
            clay_box(c, 60, h * 0.42, w - 120, 130, 30, rgb("#ffffff"))
            text(c, spec.get("text", ""), w / 2, h * 0.42 + 82, 34, col=(0.1, 0.1, 0.1), bold=True, center=True)
        for k in range(3):                       # story progress bars
            c.set_source_rgba(1, 1, 1, 0.4)
            c.rectangle(40 + k * (w - 80) / 3, 70, (w - 80) / 3 - 10, 6)
            c.fill()
        c.set_source_rgba(1, 1, 1, 0.95)
        c.rectangle(40, 70, ((w - 80) / 3 - 10) * min(1, prog * 1.2), 6)
        c.fill()
        blob(c, 85, 130, 30, 30, rgb("#d98a9b"))
        text(c, "ella", 130, 142, 28, bold=True)
    return draw


def call_screen(spec):
    def draw(c, w, h, t, prog):
        g = cairo.LinearGradient(0, 0, 0, h)
        g.add_color_stop_rgb(0, 0.12, 0.16, 0.24)
        g.add_color_stop_rgb(1, 0.05, 0.06, 0.1)
        c.set_source(g)
        c.paint()
        for k in range(3):
            r = 120 + ((t * 70 + k * 60) % 180)
            c.set_source_rgba(1, 1, 1, 0.25 * (1 - (r - 120) / 180))
            c.set_line_width(4)
            c.arc(w / 2, 480, r, 0, 2 * math.pi)
            c.stroke()
        blob(c, w / 2, 480, 110, 110, rgb("#d98a9b"))
        text(c, spec.get("name", "Ella"), w / 2, 700, 48, bold=True, center=True)
        text(c, "llamando...", w / 2, 760, 30, col=(0.7, 0.75, 0.8), center=True)
        blob(c, w / 2, h - 220, 70, 70, rgb("#e0453f"))
    return draw


def phone_scene(c, draw_screen, t, prog, shake=0.0):
    bokeh_bg(c, t)
    phone_in_hand(c, W / 2, H * 0.47, 620, 1220, t, prog, draw_screen, shake=shake)


# ------------------------------------------------------------------ outdoor / places
def street_bg(c, t, rain=False):
    g = cairo.LinearGradient(0, 0, 0, 1250)
    g.add_color_stop_rgb(0, 0.04, 0.06, 0.12)
    g.add_color_stop_rgb(1, 0.12, 0.14, 0.24)
    c.set_source(g)
    c.rectangle(0, 0, W, 1250)
    c.fill()
    for k in range(6):                       # buildings
        x = -40 + k * 200
        hgt = 520 + (k * 137) % 380
        clay_box(c, x, 1250 - hgt, 190, hgt, 10, rgb("#1c2233"))
        for wy in range(1250 - hgt + 40, 1200, 90):
            for wx in (x + 30, x + 110):
                if (wx + wy + k) % 3:
                    c.set_source_rgba(1, 0.8, 0.45, 0.35)
                    c.rectangle(wx, wy, 40, 50)
                    c.fill()
    g = cairo.LinearGradient(0, 1250, 0, H)
    g.add_color_stop_rgb(0, 0.12, 0.13, 0.18)
    g.add_color_stop_rgb(1, 0.2, 0.21, 0.27)
    c.set_source(g)
    c.rectangle(0, 1250, W, H - 1250)
    c.fill()
    for x in (180, 900):                     # lamp posts + wet reflections
        clay_box(c, x - 10, 700, 20, 560, 8, rgb("#2a2c33"))
        blob(c, x, 690, 40, 26, rgb("#ffe7b0"))
        lamp_glow(c, x, 700, 380, a=0.45)
        g = cairo.LinearGradient(0, 1260, 0, 1800)
        g.add_color_stop_rgba(0, 1, 0.85, 0.55, 0.25)
        g.add_color_stop_rgba(1, 1, 0.85, 0.55, 0)
        c.set_source(g)
        c.rectangle(x - 30, 1260, 60, 540)
        c.fill()
    if rain:
        c.set_source_rgba(0.75, 0.82, 1.0, 0.35)
        c.set_line_width(2)
        for k in range(140):
            x = (k * 97 + t * 50) % (W + 200) - 100
            y = (k * 233 + t * 1400) % H
            c.move_to(x, y)
            c.line_to(x - 8, y + 40)
        c.stroke()


def umbrella(c, x, y, r=200, col=rgb("#f0c24a")):
    c.new_path()
    c.arc(x, y, r, math.pi, 2 * math.pi)
    c.close_path()
    clay_fill(c, col, x, y - r / 2, r)
    c.new_path()
    c.set_source_rgb(0.2, 0.2, 0.2)
    c.set_line_width(8)
    c.move_to(x, y)
    c.line_to(x, y + 260)
    c.stroke()


def hall_bg(c, t):
    c.set_source_rgb(0.05, 0.06, 0.1)
    c.paint()
    vx, vy = W / 2, 820
    for k in range(8):                        # receding lamps
        d = k / 8
        for sx in (-1, 1):
            x = vx + sx * (480 - 400 * d)
            y = vy - 380 * (1 - d) + 40
            lamp_glow(c, x, y, 140 * (1 - d) + 30, a=0.55 * (1 - d * 0.6))
            clay_box(c, x - 6 * (1 - d) - 2, y, 12 * (1 - d) + 4, 900 * (1 - d) + 40, 3, rgb("#2b2d35"))
    g = cairo.LinearGradient(0, vy, 0, H)
    g.add_color_stop_rgb(0, 0.08, 0.08, 0.12)
    g.add_color_stop_rgb(1, 0.2, 0.18, 0.2)
    c.set_source(g)
    c.move_to(vx - 30, vy)
    c.line_to(vx + 30, vy)
    c.line_to(W, H)
    c.line_to(0, H)
    c.close_path()
    c.fill()


PLACES = {
    "party": ((0.62, 0.12, 0.22), (1.0, 0.75, 0.45)),
    "cafe": ((0.55, 0.3, 0.15), (1.0, 0.8, 0.5)),
    "home": ((0.6, 0.48, 0.28), (1.0, 0.9, 0.65)),
    "wedding": ((0.75, 0.62, 0.62), (1.0, 0.95, 0.85)),
    "cinema": ((0.12, 0.16, 0.35), (0.6, 0.75, 1.0)),
    "school": ((0.35, 0.14, 0.45), (0.95, 0.6, 1.0)),
}


def window_scene(c, spec, t, prog):
    room, lights = PLACES[spec.get("place", "party")]
    c.set_source_rgb(0.05, 0.06, 0.1)
    c.paint()
    wx, wy, ww, wh = 110, 360, 860, 900
    closed = spec.get("closed")
    lit = 1.0 if not closed else max(0.0, 1 - prog * 2.2)
    g = cairo.LinearGradient(0, wy, 0, wy + wh)
    g.add_color_stop_rgb(0, *mix(room, (0, 0, 0), 0.3 + 0.6 * (1 - lit)))
    g.add_color_stop_rgb(1, *mix(room, (0, 0, 0), 0.1 + 0.8 * (1 - lit)))
    c.set_source(g)
    c.rectangle(wx, wy, ww, wh)
    c.fill()
    c.save()
    c.rectangle(wx, wy, ww, wh)
    c.clip()
    if lit > 0.05:
        for k in range(12):                    # string lights
            x = wx + 40 + k * 70
            y = wy + 70 + 25 * math.sin(k * 0.9)
            lamp_glow(c, x, y, 55, col=lights, a=0.8 * lit * (0.8 + 0.2 * math.sin(t * 3 + k)))
        if spec.get("place") in ("party", "school"):
            for k in range(4):
                blob(c, wx + 120 + k * 220, wy + 260 + 20 * math.sin(t + k), 60, 72,
                     mix(rgb("#c9324a"), (0, 0, 0), 1 - lit))
        if spec.get("place") == "cinema":
            clay_box(c, wx + 80, wy + 120, ww - 160, 320, 10, rgb("#8fb3ff"))
        mood = spec.get("mood", "smile")
        pose = dict(mood="laugh" if mood == "laugh" else ("polite" if mood == "read" else
                                                          ("sad" if mood == "sad" else "smile")),
                    look=0.5, blink_seed=4)
        if mood == "wave":
            pose["arm_r"] = 2.6 + 0.3 * math.sin(t * 6)
        if spec.get("couple"):
            draw_char(c, RIVAL, wx + ww * 0.66, wy + wh + 40, 0.95, t, dict(mood="grin", look=-0.5, blink_seed=5))
            pose["lean"] = 0.07
            draw_char(c, WOMAN, wx + ww * 0.38, wy + wh + 40, 0.95, t, pose)
        else:
            draw_char(c, WOMAN, wx + ww * 0.5, wy + wh + 40, 1.0, t, pose)
        if mood == "read":
            clay_box(c, wx + ww * 0.5 - 70, wy + wh - 520, 140, 180, 8, rgb("#f6f1e6"))
        if closed and lit <= 0.05:
            pass
    c.restore()
    if closed:                                  # curtain closing
        k = ease(prog * 1.8)
        for sx, x0 in ((1, wx), (-1, wx + ww)):
            cw = ww / 2 * k
            clay_box(c, x0 if sx > 0 else x0 - cw, wy, cw, wh, 6, mix(rgb("#3d2733"), (0, 0, 0), 0.2))
    # window frame
    c.set_source_rgb(0.12, 0.1, 0.1)
    c.set_line_width(26)
    c.rectangle(wx, wy, ww, wh)
    c.stroke()
    lamp_glow(c, wx + ww / 2, wy + wh / 2, 700, col=lights, a=0.12 * (1 if not closed else 1 - prog))
    back_head_fg(c)


def cake_scene(c, spec, t, prog):
    room_bg(c, t, lamp=False, door=False, dim=0.35)
    clay_box(c, 60, 1250, 960, 60, 20, rgb("#5a3e2c"))
    clay_box(c, 90, 1300, 900, 600, 20, rgb("#432e22"))
    soft_shadow(c, 540, 1250, 300, 30, 0.6)
    clay_box(c, 290, 960, 500, 290, 40, rgb("#f1d7dd"))
    clay_box(c, 270, 940, 540, 60, 30, rgb("#fbeef1"))
    melt = spec.get("melt")
    for k in range(7):
        x = 330 + k * 70
        hgt = 140 * (1 - 0.75 * ease(prog * 1.2)) if melt else 140
        clay_box(c, x - 10, 940 - hgt, 20, hgt, 6, rgb("#f6e7b0"))
        fl = 1 - (0.8 * prog if melt else 0)
        if fl > 0.15:
            blob(c, x, 930 - hgt, 10 * fl, 20 * fl + 3 * math.sin(t * 15 + k), rgb("#ffcc55"))
            lamp_glow(c, x, 925 - hgt, 70 * fl, col=(1, 0.8, 0.4), a=0.5 * fl)


def letter_scene(c, spec, t, prog):
    bokeh_bg(c, t, cols=((1, 0.85, 0.6),))
    k = ease(prog * 1.5) if spec.get("open") else 0
    clay_box(c, 190, 700, 700, 480, 20, rgb("#efe6d8"))
    if k > 0:
        clay_box(c, 240, 700 - 420 * k, 600, 520, 14, rgb("#fffaf2"))
        if spec.get("note"):                     # a handwritten page instead of the wedding card
            top = 700 - 420 * k
            for j, ln in enumerate(spec["note"]):
                text(c, ln, W / 2, top + 120 + j * 75, 46, col=(0.4, 0.3, 0.3), center=True)
            for j in range(5):
                c.set_source_rgba(0.6, 0.65, 0.8, 0.35)
                c.set_line_width(2)
                c.move_to(280, top + 140 + j * 75); c.line_to(800, top + 140 + j * 75); c.stroke()
            return_card = True
        else:
            return_card = False
    if k > 0 and not return_card:
        text(c, "Nuestra Boda", W / 2, 700 - 420 * k + 140, 58, col=(0.55, 0.42, 0.3), bold=True, center=True)
        text(c, "Ella  &  Él", W / 2, 700 - 420 * k + 230, 44, col=(0.45, 0.35, 0.3), center=True)
        for sx in (-1, 1):
            c.set_source_rgb(0.85, 0.7, 0.35)
            c.set_line_width(10)
            c.arc(W / 2 + sx * 40, 700 - 420 * k + 340, 50, 0, 2 * math.pi)
            c.stroke()
    c.new_path()
    c.move_to(190, 700)
    c.line_to(540, 960)
    c.line_to(890, 700)
    c.set_source_rgb(0.85, 0.78, 0.68)
    c.set_line_width(6)
    c.stroke()
    blob(c, 540, 960, 50, 50, rgb("#b8343f"))


def gift_scene(c, spec, t, prog):
    if spec.get("trash"):
        bokeh_bg(c, t, cols=((0.4, 0.5, 0.7),))
        clay_box(c, 330, 900, 420, 700, 40, rgb("#4f5663"))
        for k in range(5):
            clay_box(c, 350 + k * 80, 920, 20, 660, 10, rgb("#434a56"))
        clay_box(c, 400, 830, 200, 130, 16, rgb("#c9324a"))
        return
    bokeh_bg(c, t, cols=((1, 0.8, 0.6), (0.9, 0.5, 0.6)))
    if spec.get("flower"):
        for k in range(6):
            a = k / 6 * 2 * math.pi + t * 0.3
            blob(c, 540 + math.cos(a) * 90, 900 + math.sin(a) * 90, 80, 60, rgb("#f3b6c6"), rot=a)
        blob(c, 540, 900, 60, 60, rgb("#f7e08a"))
        clay_box(c, 380, 1050, 320, 60, 30, rgb("#e7d7f0"))
        return
    clay_box(c, 260, 850, 560, 420, 40, rgb("#2b2f3a"))
    clay_box(c, 290, 880, 500, 360, 30, rgb("#f1e9dd"))
    c.set_source_rgb(0.85, 0.7, 0.35)
    c.set_line_width(6)
    c.new_path()
    c.arc(540, 960, 160, 0.15 * math.pi, 0.85 * math.pi)
    c.stroke()
    blob(c, 540, 1130, 40, 50, rgb("#e2c06a"))
    text(c, "E", 540, 1150, 46, col=(0.4, 0.3, 0.15), bold=True, center=True)
    lamp_glow(c, 540, 1120, 140 + 30 * math.sin(t * 4), col=(1, 1, 0.9), a=0.4)


def mirror_scene(c, spec, t, prog):
    c.set_source_rgb(0.18, 0.22, 0.3)
    c.paint()
    c.set_source_rgba(1, 1, 1, 0.07)
    c.set_line_width(3)
    for k in range(0, W, 120):
        c.move_to(k, 0)
        c.line_to(k, H)
    for k in range(0, H, 120):
        c.move_to(0, k)
        c.line_to(W, k)
    c.stroke()
    lamp_glow(c, W / 2, 200, 700, col=(0.85, 0.9, 1.0), a=0.25)
    mood = "smile" if spec.get("happy") else ("sad" if prog > 0.5 else "nervous")
    draw_char(c, MAN, W / 2, 2450, 2.3, t, dict(mood=mood, blink_seed=3, arm_l=0.1, arm_r=0.1))
    # measuring guides over the face (insecure self-inspection)
    c.set_source_rgba(1, 1, 1, 0.75)
    c.set_line_width(3)
    c.set_dash([12, 10])
    hx, hy = W / 2, 980
    k = ease(prog * 1.4)
    c.move_to(hx - 330 * k, hy - 40)
    c.line_to(hx + 330 * k, hy - 40)
    c.move_to(hx, hy - 380 * k)
    c.line_to(hx, hy + 330 * k)
    c.stroke()
    c.set_dash([])
    c.arc(hx, hy + 60, 330 * k, 0.15 * math.pi, 0.85 * math.pi)
    c.stroke()


def room_scene(c, spec, t, prog):
    dim = 0.55 if spec.get("dark") else 0.0
    room_bg(c, t, dim=0.0)
    if spec.get("balloons"):
        balloons(c, t)
    if spec.get("clock"):
        wall_clock(c, hh=12, mm=int(prog * 5))
    pose = spec.get("pose", "sad")
    p = dict(mood={"phone": "nervous", "sad": "sad", "happy": "smile", "write": "shy"}[pose], blink_seed=2)
    if pose == "phone":
        p.update(arm_r=0.9, arm_l=0.9, look=0.1, head_tilt=0.05)
    if pose == "sad":
        p.update(head_tilt=0.06, mood="cry" if spec.get("dark") else "sad")
    draw_char(c, MAN, 470, 1700, 1.05, t, p)
    if pose == "phone":
        clay_box(c, 430, 1330, 80, 140, 12, rgb("#15171c"))
        lamp_glow(c, 470, 1300, 200, col=(0.6, 0.75, 1.0), a=0.5)
    if pose == "write":
        clay_box(c, 200, 1420, 700, 50, 20, rgb("#5a3e2c"))
        clay_box(c, 420, 1370, 240, 60, 6, rgb("#f5efe2"))
    if dim:
        c.set_source_rgba(0, 0.01, 0.06, dim)
        c.paint()
        lamp_glow(c, 470, 1100, 260, col=(0.5, 0.65, 1.0), a=0.25)


def street_scene(c, spec, t, prog):
    street_bg(c, t, rain=spec.get("rain"))
    if spec.get("walk"):
        if spec.get("away"):
            draw_back(c, MAN, 540, 1700 - 300 * prog, 0.9 - 0.35 * prog, t, walk=True)
        else:
            draw_char(c, MAN, 200 + 650 * prog, 1720, 0.95, t, dict(mood="sad", bounce=0.4, look=0.5, blink_seed=1))
        return
    if spec.get("couple"):
        draw_char(c, RIVAL, 640, 1720, 0.95, t, dict(mood="grin", look=-0.4, blink_seed=5))
        draw_char(c, WOMAN, 420, 1720, 0.95, t, dict(mood="laugh", look=0.5, lean=0.06, blink_seed=6))
        if spec.get("umbrella"):
            umbrella(c, 530, 760, 300)
        return
    if spec.get("woman"):
        draw_char(c, WOMAN, 380 if spec.get("man") else 540, 1720, 0.95, t,
                  dict(mood="sad" if not spec.get("umbrella") else "smile", look=0.4, blink_seed=6))
        if spec.get("umbrella"):
            umbrella(c, 380 if spec.get("man") else 540, 820, 230)
    if spec.get("man"):
        x = 720 if spec.get("woman") else 540
        draw_char(c, MAN, x, 1720, 0.95, t, dict(mood="sad" if spec.get("sad") else "shy", look=-0.4,
                                                 blink_seed=2, arm_l=1.3 if spec.get("woman") else 0.15))
        if spec.get("woman"):
            umbrella(c, 430, 830, 200)


def hall_scene(c, spec, t, prog):
    hall_bg(c, t)
    draw_back(c, MAN, 540, 1750 - 380 * prog, 0.85 - 0.45 * prog, t, walk=True)


def draw_spec(c, spec, t, prog):
    kind = spec["t"]
    c.save()
    if kind == "chat":
        phone_scene(c, chat_screen(spec), t, prog)
    elif kind == "lock":
        phone_scene(c, lock_screen(spec), t, prog, shake=1.0 if prog < 0.15 else 0.0)
    elif kind == "story":
        phone_scene(c, story_screen(spec), t, prog)
    elif kind == "call":
        phone_scene(c, call_screen(spec), t, prog)
    else:
        cam(c, prog)
        fn = {"room": room_scene, "mirror": mirror_scene, "street": street_scene, "hall": hall_scene,
              "window": window_scene, "cake": cake_scene, "letter": letter_scene,
              "gift": gift_scene}.get(kind)
        if fn is None:
            from night_kit2 import SCENES
            fn = SCENES[kind]
        fn(c, spec, t, prog)
    c.restore()
    night_finish(c)


# ------------------------------------------------------------------ captions (reference style)
def caption_plain(c, words, t, end_card=False, size=54):
    lines, cur = [], []
    for wd in words:
        trial = " ".join(x[2] for x in cur + [wd])
        if tw(c, trial, size) > 860 and cur:
            lines.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    lines.append(cur)
    y0 = (H / 2 if end_card else H * 0.69) - (len(lines) - 1) * 36
    sp = tw(c, " ", size)
    for li, ln in enumerate(lines):
        full = " ".join(x[2] for x in ln)
        x = W / 2 - tw(c, full, size) / 2
        for a, b, w in ln:
            k = min(1.0, max(0.0, (t - a + 0.04) / 0.18))
            draw_word(c, w, x, y0 + li * 72, size, (1, 1, 1), 0.38 + 0.62 * k)
            x += tw(c, w, size) + sp
