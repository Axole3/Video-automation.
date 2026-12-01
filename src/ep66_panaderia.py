"""66 'La Panadería' - fully code-animated clay-style episode in Spanish, whispered narration.
usage: python3 ep66_panaderia.py [still]"""
import math
import os
import sys

import cairo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shorts_batch as sb  # noqa: E402
from clay import (W, H, Char, draw_char, rgb, light, dark, blob, clay_box, clay_fill, ellipse_path,  # noqa: E402
                  soft_shadow, wall, lamp_glow, finish)

BAKER = Char(skin=rgb("#efbf9c"), hair_style="baker", hair=rgb("#3d2b20"), shirt=rgb("#f3eee6"),
             apron=rgb("#e9dcc3"), pants=rgb("#5a4a3e"), nose=1.45, crooked=0.6, ears=1.5, unibrow=True,
             buck_teeth=True, pimples=4, width=1.3, height=0.85, head=1.08, chin=1.2, flour=True)
GIRL = Char(skin=rgb("#f5cdb2"), hair_style="long", hair=rgb("#4a2c1c"), shirt=rgb("#f4efe6"),
            jacket=rgb("#c8323a"), pants=rgb("#2a2a33"), nose=0.8, lashes=True, lips=rgb("#c2414e"),
            width=0.85, height=1.05, head=0.95, chin=0.85)
HUNK = Char(skin=rgb("#eab995"), hair_style="quiff", hair=rgb("#2a1a12"), shirt=rgb("#f7f5f0"),
            jacket=rgb("#2f5d9a"), pants=rgb("#2b3244"), nose=0.72, width=1.05, height=1.25, head=0.84, chin=1.45,
            legs=1.9, vshape=True)

LINES = [
    ("Cada mañana, le guardaba el pan más fresco.", 1),
    ("Ella siempre le sonreía.", 2),
    ("Él horneó un pastel con su nombre.", 3),
    ("Esta mañana, ella entró feliz.", 4),
    ("Le enseñó su anillo de compromiso.", 5),
    ("Con el repartidor guapo.", 6),
    ("Él escondió el pastel.", 7),
    ("Le dio todo... menos lo que ella quería ver.", None),
]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def camera(c, prog, z=0.045, cx=W / 2, cy=H * 0.6):
    s = 1 + z * prog
    c.translate(cx, cy)
    c.scale(s, s)
    c.translate(-cx, -cy)


# ------------------------------------------------------------------ props
def loaf(c, x, y, s=1.0, col=rgb("#c98a4b")):
    blob(c, x, y, 70 * s, 34 * s, col)
    c.set_source_rgba(*dark(col, 0.35), 0.8)
    c.set_line_width(5 * s)
    for k in (-1, 0, 1):
        c.move_to(x + k * 26 * s - 10 * s, y - 18 * s)
        c.line_to(x + k * 26 * s + 10 * s, y + 4 * s)
        c.stroke()


def croissant(c, x, y, s=1.0):
    for k in range(-2, 3):
        blob(c, x + k * 18 * s, y + abs(k) * 6 * s, 22 * s, 18 * s, rgb("#d79a55"))


def heart_path(c, x, y, r):
    c.new_path()
    c.move_to(x, y + r * 0.9)
    c.curve_to(x - r * 1.4, y - r * 0.1, x - r * 0.7, y - r * 1.2, x, y - r * 0.45)
    c.curve_to(x + r * 0.7, y - r * 1.2, x + r * 1.4, y - r * 0.1, x, y + r * 0.9)
    c.close_path()


def heart_cake(c, x, y, r=120, deco=1.0):
    soft_shadow(c, x, y + r * 0.95, r * 1.2, 22, 0.4)
    clay_box(c, x - r * 1.25, y + r * 0.55, r * 2.5, 30, 14, rgb("#e8e2d8"))      # plate
    heart_path(c, x, y, r)
    clay_fill(c, rgb("#f3a9b8"), x, y, r)
    c.new_path()
    # frosting dots appear while decorating
    n = int(12 * deco)
    for k in range(n):
        a = k / 12 * 2 * math.pi
        blob(c, x + math.cos(a) * r * 0.55, y - r * 0.15 + math.sin(a) * r * 0.42, 11, 11, rgb("#fff6f8"))
    if deco > 0.9:
        heart_path(c, x, y - r * 0.12, r * 0.28)
        clay_fill(c, rgb("#d8344f"), x, y - r * 0.12, r * 0.3)
        c.new_path()


def counter(c, y=1330, col=rgb("#a8744d")):
    clay_box(c, -20, y, W + 40, 70, 24, light(col, 0.12))
    clay_box(c, 0, y + 50, W, H - y, 20, col)
    for k in range(4):
        clay_box(c, 60 + k * 260, y + 140, 210, 300, 24, dark(col, 0.08))


# ------------------------------------------------------------------ sets
def bakery_set(c, t, door=False):
    wall(c, rgb("#e6cfa6"), rgb("#9b7656"), horizon=1260)
    # shelves of bread
    for row, sy in enumerate((330, 600, 870)):
        clay_box(c, 70, sy + 40, 940, 34, 14, rgb("#8a5a3c"))
        for k in range(5):
            if (k + row) % 2:
                loaf(c, 170 + k * 185, sy, 0.9)
            else:
                croissant(c, 170 + k * 185, sy + 8, 0.9)
    for x in (270, 810):
        lamp_glow(c, x, 120, 520, a=0.35)
        blob(c, x, 120, 70, 40, rgb("#f6e3b4"))


def street_set(c, t):
    g = cairo.LinearGradient(0, 0, 0, 1200)
    g.add_color_stop_rgb(0, 0.62, 0.78, 0.9)
    g.add_color_stop_rgb(1, 0.95, 0.88, 0.75)
    c.set_source(g)
    c.rectangle(0, 0, W, 1250)
    c.fill()
    clay_box(c, -30, 250, 560, 1010, 20, rgb("#d99b6e"))           # bakery front
    clay_box(c, 40, 420, 420, 300, 20, rgb("#fbe7c0"))
    lamp_glow(c, 250, 560, 300, a=0.3)
    for k in range(6):                                              # awning stripes
        clay_box(c, -20 + k * 95, 300, 95, 90, 8, rgb("#c8323a") if k % 2 else rgb("#f6efe3"))
    # delivery van
    clay_box(c, 600, 820, 520, 380, 50, rgb("#f1ece2"))
    clay_box(c, 600, 900, 160, 140, 20, rgb("#9cc6e0"))
    for wx in (700, 1000):
        blob(c, wx, 1210, 70, 70, rgb("#2d2a28"))
        blob(c, wx, 1210, 30, 30, rgb("#9a948c"))
    c.set_source_rgb(0.1, 0.1, 0.1)
    c.rectangle(0, 1250, W, H - 1250)
    c.set_source_rgb(0.55, 0.53, 0.5)
    c.fill()
    clay_box(c, -20, 1250, W + 40, 60, 10, rgb("#bdb7ad"))


def kitchen_set(c, t):
    wall(c, rgb("#e9dcc4"), rgb("#8f7a66"), horizon=1260)
    for x in (120, 580):                                            # ovens
        clay_box(c, x, 330, 380, 420, 30, rgb("#8d8a86"))
        clay_box(c, x + 40, 420, 300, 200, 20, rgb("#2b2624"))
        lamp_glow(c, x + 190, 520, 230, col=(1.0, 0.55, 0.2), a=0.45 + 0.08 * math.sin(t * 5 + x))
    clay_box(c, 60, 1250, 960, 60, 24, rgb("#cfc6b8"))              # work table top
    clay_box(c, 90, 1300, 900, 500, 20, rgb("#a8744d"))


def ring_closeup(c, t):
    g = cairo.RadialGradient(540, 900, 50, 540, 900, 1100)
    g.add_color_stop_rgb(0, 0.95, 0.85, 0.7)
    g.add_color_stop_rgb(1, 0.55, 0.38, 0.28)
    c.set_source(g)
    c.paint()
    skin = GIRL.skin
    # back of a hand with four fingers + thumb
    blob(c, 540, 1180, 230, 200, skin)
    for k, (dx, L) in enumerate(((-150, 330), (-50, 380), (55, 370), (155, 310))):
        c.save()
        c.translate(540 + dx, 1050)
        c.rotate((k - 1.5) * 0.08)
        blob(c, 0, -L / 2, 52, L / 2, skin)
        blob(c, 0, -L + 30, 34, 24, light(rgb("#f3b2b5"), 0.2))      # nail
        c.restore()
    blob(c, 300, 1200, 70, 150, skin, rot=-0.7)
    # ring on the ring finger
    c.save()
    c.translate(540 - 50, 1050)
    c.new_path()
    ellipse_path(c, 0, -150, 60, 22)
    c.set_line_width(20)
    c.set_source_rgb(0.95, 0.76, 0.3)
    c.stroke()
    c.restore()
    # diamond + sparkle
    dx, dy = 490, 870
    c.new_path()
    c.move_to(dx, dy - 50)
    c.line_to(dx + 44, dy)
    c.line_to(dx, dy + 34)
    c.line_to(dx - 44, dy)
    c.close_path()
    clay_fill(c, rgb("#e9f6ff"), dx, dy, 50)
    k = 0.5 + 0.5 * math.sin(t * 6)
    lamp_glow(c, dx, dy, 160 + 60 * k, col=(1, 1, 1), a=0.5)
    c.set_source_rgba(1, 1, 1, 0.9)
    c.set_line_width(5)
    for a in range(4):
        ang = a * math.pi / 4 + t
        c.move_to(dx + math.cos(ang) * 30, dy + math.sin(ang) * 30)
        c.line_to(dx + math.cos(ang) * (80 + 40 * k), dy + math.sin(ang) * (80 + 40 * k))
        c.stroke()


# ------------------------------------------------------------------ scenes
def scene(c, n, ts, dur):
    prog = ts / max(dur, 0.01)
    c.save()
    if n == 1:      # saving her the freshest bread
        camera(c, prog)
        bakery_set(c, ts)
        draw_char(c, BAKER, 540, 1640, 1.25, ts, dict(mood="smile", arm_r=0.9, arm_l=0.9, blink_seed=1))
        counter(c, y=1450)
        loaf(c, 540, 1425, 1.2)
        c.set_source_rgba(0.93, 0.87, 0.74, 0.85)                   # paper wrap
        c.rectangle(470, 1410, 140, 40)
        c.fill()
    elif n == 2:    # she always smiled at him
        camera(c, prog)
        bakery_set(c, ts)
        counter(c, y=1500)
        draw_char(c, GIRL, 540, 1800, 1.15, ts, dict(mood="smile", look=0.3, blink_seed=2))
    elif n == 3:    # baked a cake with her name
        camera(c, prog, z=0.035)
        kitchen_set(c, ts)
        arm = 1.2 + 0.15 * math.sin(ts * 6)
        draw_char(c, BAKER, 360, 1560, 1.0, ts, dict(mood="shy", arm_r=arm, look=0.6, blink_seed=3))
        heart_cake(c, 700, 1160, 130, deco=ease(prog * 1.2))
    elif n == 4:    # she walked in happy
        bakery_set(c, ts)
        x = 160 + 380 * ease(prog * 1.3)
        draw_char(c, GIRL, x, 1720, 1.1, ts, dict(mood="laugh", bounce=0.8, look=0.4, blink_seed=4))
        bell = math.sin(ts * 12) * math.exp(-ts * 1.5) * 0.4
        c.save()
        c.translate(140, 240)
        c.rotate(bell)
        blob(c, 0, 60, 36, 42, rgb("#e2b85a"))
        c.restore()
    elif n == 5:    # engagement ring
        camera(c, prog, z=0.05, cx=490, cy=900)
        c.translate(490, 900)
        c.scale(1.7, 1.7)
        c.translate(-490, -980)
        ring_closeup(c, ts)
    elif n == 6:    # with the handsome delivery guy
        camera(c, prog, z=0.03)
        street_set(c, ts)
        draw_char(c, HUNK, 700, 1730, 1.08, ts, dict(mood="grin", look=-0.5, arm_l=0.9, blink_seed=5))
        draw_char(c, GIRL, 430, 1730, 1.0, ts, dict(mood="laugh", look=0.6, lean=0.08, arm_r=1.0, blink_seed=6))
    elif n == 7:    # he hid the cake
        camera(c, prog, z=0.05)
        bakery_set(c, ts)
        draw_char(c, BAKER, 540, 1640, 1.25, ts, dict(mood="cry", head_tilt=0.07, blink_seed=7, arm_l=0.6,
                                                      arm_r=0.6))
        cy = 1360 + 260 * ease(prog * 1.4)
        heart_cake(c, 540, cy, 110, deco=1.0)
        counter(c, y=1450)
    c.restore()
    finish(c, warm=(1.0, 0.82, 0.55) if n != 7 else (0.7, 0.72, 0.9))


LINES_EN = [
    ("Every morning, he saved her the freshest bread.", 1),
    ("She always smiled at him.", 2),
    ("He baked a cake with her name on it.", 3),
    ("This morning, she walked in happy.", 4),
    ("She showed him her engagement ring.", 5),
    ("From the handsome delivery guy.", 6),
    ("He hid the cake.", 7),
    ("He gave her everything... except what she wanted to see.", None),
]


def main(lang="es"):
    key, out, src = ("ep66", "66_la_panaderia_v2.mp4", LINES) if lang == "es" else \
        ("ep66en", "66_the_baker_en.mp4", LINES_EN)
    lines = []
    for text, img in src:
        wl = text.split()
        hl = {wl[-1], max(wl, key=lambda w: len(w.strip(".,!?¿¡\"")))}
        lines.append((text, img, hl))
    sb.BD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build")
    sb.STORIES[key] = dict(
        out=out, lines=lines,
        sfx=[(0, 0.4, "tick", 0.06), (2, 0.3, "pop", 0.06), (3, 0.0, "ding_1", 0.12), (3, 0.3, "footstep_01", 0.16),
             (3, 0.7, "footstep_02", 0.14), (4, 0.2, "ding_3", 0.08), (6, 0.3, "hit_03", 0.10)],
        amb=("bus_interior", 0, 7, 0.035))
    sb.render(key, scene_fn=scene)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        from PIL import Image
        tiles = []
        for n in range(1, 8):
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            c = cairo.Context(s)
            scene(c, n, 1.5, 3.0)
            s.write_to_png("/tmp/st%d.png" % n)
            tiles.append(Image.open("/tmp/st%d.png" % n).convert("RGB").resize((216, 384)))
        o = Image.new("RGB", (216 * 7, 384))
        for k, im in enumerate(tiles):
            o.paste(im, (216 * k, 0))
        o.save(sys.argv[2])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "es")
