"""Code-drawn clay-toy characters and sets (no AI images).

Look: soft 3D 'plasticine' shading (offset radial gradients), soft contact shadows, warm light,
a fine matte grain and a light vignette. Characters follow the reference style: big round head,
small black bead eyes with a white glint, thick dark brows, a big round pink nose, rosy cheeks,
short rounded body, mitten hands, stubby legs.
"""
import math
import random

import cairo
import numpy as np

W, H = 1080, 1920


# ---------------------------------------------------------------- colour helpers
def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, k):
    return tuple(a[i] * (1 - k) + b[i] * k for i in range(3))


def light(c, k=0.35):
    return mix(c, (1, 1, 1), k)


def dark(c, k=0.35):
    return mix(c, (0, 0, 0), k)


# ---------------------------------------------------------------- clay primitives
def clay_fill(c, col, cx, cy, r, alpha=1.0):
    """Fill current path with a soft clay gradient lit from the upper-left."""
    g = cairo.RadialGradient(cx - r * 0.35, cy - r * 0.45, r * 0.05, cx, cy, r * 1.25)
    g.add_color_stop_rgba(0, *light(col, 0.32), alpha)
    g.add_color_stop_rgba(0.55, *col, alpha)
    g.add_color_stop_rgba(1, *dark(col, 0.32), alpha)
    c.set_source(g)
    c.fill_preserve()
    # faint rim / edge darkening keeps the matte look
    c.set_source_rgba(*dark(col, 0.45), 0.25 * alpha)
    c.set_line_width(max(1.5, r * 0.03))
    c.stroke()


def ellipse_path(c, cx, cy, rx, ry, rot=0.0):
    c.save()
    c.translate(cx, cy)
    c.rotate(rot)
    c.scale(rx, ry)
    c.arc(0, 0, 1, 0, 2 * math.pi)
    c.restore()


def blob(c, cx, cy, rx, ry, col, rot=0.0, alpha=1.0):
    c.new_path()
    ellipse_path(c, cx, cy, rx, ry, rot)
    clay_fill(c, col, cx, cy, max(rx, ry), alpha)
    c.new_path()


def capsule(c, x1, y1, x2, y2, r, col):
    ang = math.atan2(y2 - y1, x2 - x1)
    c.new_path()
    c.arc(x2, y2, r, ang - math.pi / 2, ang + math.pi / 2)
    c.arc(x1, y1, r, ang + math.pi / 2, ang + 3 * math.pi / 2)
    c.close_path()
    clay_fill(c, col, (x1 + x2) / 2, (y1 + y2) / 2, r + math.hypot(x2 - x1, y2 - y1) / 2)
    c.new_path()


def rrect(c, x, y, w, h, r):
    c.new_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def clay_box(c, x, y, w, h, r, col):
    rrect(c, x, y, w, h, r)
    clay_fill(c, col, x + w / 2, y + h / 2, max(w, h) / 2)
    c.new_path()


def soft_shadow(c, cx, cy, rx, ry, a=0.35):
    for k in range(10, 0, -1):
        f = k / 10
        c.new_path()
        ellipse_path(c, cx, cy, rx * (0.6 + 0.6 * f), ry * (0.6 + 0.6 * f))
        c.set_source_rgba(0, 0, 0, a * 0.12 * (1.1 - f))
        c.fill()


# ---------------------------------------------------------------- finishing passes
_GRAIN = None


def grain_surface():
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(7)
        n = (rng.normal(0, 1, (H // 2, W // 2)) * 18 + 128).clip(0, 255).astype(np.uint8)
        a = np.zeros((H // 2, W // 2, 4), np.uint8)
        a[..., 0] = a[..., 1] = a[..., 2] = n
        a[..., 3] = 22
        a[..., :3] = (a[..., :3].astype(np.uint16) * 22 // 255).astype(np.uint8)  # premultiplied
        _GRAIN = cairo.ImageSurface.create_for_data(memoryview(a.copy()), cairo.FORMAT_ARGB32, W // 2, H // 2)
    return _GRAIN


def finish(c, warm=(1.0, 0.85, 0.6), vignette=0.55):
    # warm light wash
    g = cairo.RadialGradient(W * 0.4, H * 0.3, 50, W * 0.5, H * 0.5, H * 0.75)
    g.add_color_stop_rgba(0, *warm, 0.10)
    g.add_color_stop_rgba(1, 0, 0, 0, vignette)
    c.set_source(g)
    c.paint()
    c.save()
    c.scale(2, 2)
    c.set_source_surface(grain_surface(), 0, 0)
    c.get_source().set_extend(cairo.EXTEND_REPEAT)
    c.paint()
    c.restore()


# ---------------------------------------------------------------- characters
class Char:
    def __init__(self, **kw):
        self.skin = rgb("#f2c4a5")
        self.hair = rgb("#3b2a20")
        self.hair_style = "short"        # short, combover, long, slick, bun, bald
        self.shirt = rgb("#7aa6d6")
        self.pants = rgb("#2f3c57")
        self.tie = None
        self.jacket = None
        self.dress = None
        self.nose = 1.0                  # size multiplier
        self.nose_col = rgb("#e9878a")
        self.crooked = 0.0               # nose bend (ugly)
        self.ears = 1.0
        self.unibrow = False
        self.buck_teeth = False
        self.pimples = 0
        self.width = 1.0                 # body width
        self.height = 1.0
        self.head = 1.0
        self.chin = 1.0                  # jaw width (handsome = square)
        self.lashes = False
        self.lips = None
        self.apron = None
        self.cap = rgb("#6b4a2e")
        self.flour = False
        self.legs = 1.0
        self.vshape = False
        self.__dict__.update(kw)


def draw_char(c, ch, x, y, s, t, pose=None):
    """Draw a character standing with feet at (x, y). s = scale (1.0 ~ 900px tall).
    pose keys: mood (smile|shy|sad|cry|laugh|polite|nervous|neutral), look (-1..1),
    arm_l / arm_r (angle in rad from hanging down, positive = raise forward/out),
    hold_r / hold_l ('cup' | None), sit (bool), head_tilt, blink_seed, lean."""
    p = dict(mood="neutral", look=0.0, arm_l=0.15, arm_r=0.15, hold_r=None, hold_l=None, sit=False,
             head_tilt=0.0, blink_seed=0, lean=0.0, bounce=0.0, talk=False)
    p.update(pose or {})
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    breath = math.sin(t * 2.1 + p["blink_seed"]) * 4
    bob = -abs(math.sin(t * 3.5)) * 14 * p["bounce"]
    c.translate(0, bob)
    c.rotate(p["lean"])
    bw = 170 * ch.width
    bh = 260 * ch.height
    # shadow
    soft_shadow(c, 0, 0, bw * 1.1, 30, 0.45)
    hip_y = (-170 if not p["sit"] else -150) * ch.legs
    # legs
    if not p["sit"]:
        for sx in (-1, 1):
            capsule(c, sx * bw * 0.32, hip_y, sx * bw * 0.34, -38, 36 * ch.width ** 0.5, ch.pants)
            blob(c, sx * bw * 0.34 + sx * 10, -22, 52, 28, rgb("#3a2b25"))
    torso_top = hip_y - bh + breath
    if ch.hair_style == "long":
        hr0 = 150 * ch.head
        c.save()
        c.translate(p["look"] * 12, torso_top - 10)
        c.rotate(p["head_tilt"])
        cy0 = -hr0 * 0.95
        c.new_path()
        c.move_to(-hr0 * 1.02, cy0 - hr0 * 0.6)
        c.curve_to(-hr0 * 1.25, cy0 + hr0 * 0.3, -hr0 * 1.15, cy0 + hr0 * 1.25, -hr0 * 0.8, cy0 + hr0 * 1.45)
        c.line_to(hr0 * 0.8, cy0 + hr0 * 1.45)
        c.curve_to(hr0 * 1.15, cy0 + hr0 * 1.25, hr0 * 1.25, cy0 + hr0 * 0.3, hr0 * 1.02, cy0 - hr0 * 0.6)
        c.close_path()
        clay_fill(c, ch.hair, 0, cy0 + hr0 * 0.4, hr0 * 1.2)
        c.new_path()
        c.restore()
    # body (dress / shirt)
    if ch.dress:
        c.new_path()
        c.move_to(-bw * 0.55, torso_top + 40)
        c.curve_to(-bw * 0.7, hip_y - 40, -bw * 1.0, hip_y + 60, -bw * 0.95, hip_y + 110)
        c.line_to(bw * 0.95, hip_y + 110)
        c.curve_to(bw * 1.0, hip_y + 60, bw * 0.7, hip_y - 40, bw * 0.55, torso_top + 40)
        c.close_path()
        clay_fill(c, ch.dress, 0, (torso_top + hip_y) / 2, bh * 0.7)
        c.new_path()
    else:
        if ch.vshape:   # broad shoulders tapering to a slim waist
            c.new_path()
            c.move_to(-bw * 0.78, torso_top + 30)
            c.curve_to(-bw * 0.8, torso_top - 5, bw * 0.8, torso_top - 5, bw * 0.78, torso_top + 30)
            c.curve_to(bw * 0.7, torso_top + bh * 0.5, bw * 0.45, hip_y - 20, bw * 0.42, hip_y + 20)
            c.line_to(-bw * 0.42, hip_y + 20)
            c.curve_to(-bw * 0.45, hip_y - 20, -bw * 0.7, torso_top + bh * 0.5, -bw * 0.78, torso_top + 30)
            c.close_path()
            clay_fill(c, ch.shirt, 0, (torso_top + hip_y) / 2, bh * 0.7)
            c.new_path()
        else:
            clay_box(c, -bw * 0.62, torso_top, bw * 1.24, bh + 25, bw * 0.55, ch.shirt)
        if ch.jacket:
            for sx in (-1, 1):
                c.new_path()
                c.move_to(sx * bw * 0.1, torso_top + 10)
                sw = 0.8 if ch.vshape else 0.62
                ww = 0.44 if ch.vshape else 0.62
                c.line_to(sx * bw * sw, torso_top + 30)
                c.line_to(sx * bw * ww, hip_y + 20)
                c.line_to(sx * bw * 0.16, hip_y + 20)
                c.close_path()
                clay_fill(c, ch.jacket, sx * bw * 0.4, (torso_top + hip_y) / 2, bh * 0.6)
                c.new_path()
        if ch.apron:
            clay_box(c, -bw * 0.45, torso_top + 70, bw * 0.9, bh - 10, 30, ch.apron)
            c.set_source_rgba(*dark(ch.apron, 0.3), 0.6)
            c.set_line_width(6)
            c.move_to(-bw * 0.42, torso_top + 70)
            c.line_to(-bw * 0.2, torso_top + 15)
            c.move_to(bw * 0.42, torso_top + 70)
            c.line_to(bw * 0.2, torso_top + 15)
            c.stroke()
        if ch.tie:
            c.new_path()
            c.move_to(-13, torso_top + 18)
            c.line_to(13, torso_top + 18)
            c.line_to(20, torso_top + bh * 0.62)
            c.line_to(0, torso_top + bh * 0.72)
            c.line_to(-20, torso_top + bh * 0.62)
            c.close_path()
            clay_fill(c, ch.tie, 0, torso_top + bh * 0.4, 60)
            c.new_path()
        # collar
        for sx in (-1, 1):
            c.new_path()
            c.move_to(0, torso_top + 26)
            c.line_to(sx * 48, torso_top + 4)
            c.line_to(sx * 40, torso_top + 40)
            c.close_path()
            clay_fill(c, light(ch.shirt, 0.5) if not ch.jacket else rgb("#f4efe6"), sx * 30, torso_top + 20, 40)
            c.new_path()
    # arms
    sh_y = torso_top + 55
    hands = {}
    for side, key in ((-1, "arm_l"), (1, "arm_r")):
        a = p[key]
        sx = side * bw * (0.76 if ch.vshape else 0.6)
        L = 175 * ch.height ** 0.5
        ex = sx + side * math.sin(a) * L * 0.95
        ey = sh_y + math.cos(a) * L
        col = ch.jacket or (ch.shirt if not ch.dress else ch.skin)
        capsule(c, sx, sh_y, ex, ey, 30, col)
        hands[side] = (ex, ey)
    # neck + head
    hx = p["look"] * 12
    hy = torso_top - 10
    hr = 150 * ch.head
    c.save()
    c.translate(hx, hy)
    c.rotate(p["head_tilt"])
    draw_head(c, ch, hr, t, p)
    c.restore()
    # hands + held items (drawn over body)
    for side in (-1, 1):
        ex, ey = hands[side]
        item = p["hold_r"] if side == 1 else p["hold_l"]
        if item == "cup":
            draw_cup(c, ex + side * 6, ey - 30)
        blob(c, ex, ey, 30, 27, ch.skin)
    c.restore()
    return hands


def draw_head(c, ch, hr, t, p):
    mood = p["mood"]
    cy = -hr * 0.95
    # ears, level with the eyes
    er = 30 * ch.ears
    for sx in (-1, 1):
        ex0 = sx * hr * 0.92
        blob(c, ex0, cy - hr * 0.05, er * 0.75, er, ch.skin)
        blob(c, ex0 + sx * 3, cy - hr * 0.05, er * 0.38, er * 0.55, dark(ch.skin, 0.2))
    # face: rounded egg / jaw shape
    c.new_path()
    c.move_to(0, cy - hr)
    c.curve_to(hr * 0.98, cy - hr, hr * 1.0, cy + hr * 0.25, hr * 0.62 * ch.chin, cy + hr * 0.78)
    c.curve_to(hr * 0.35, cy + hr * 1.02, -hr * 0.35, cy + hr * 1.02, -hr * 0.62 * ch.chin, cy + hr * 0.78)
    c.curve_to(-hr * 1.0, cy + hr * 0.25, -hr * 0.98, cy - hr, 0, cy - hr)
    c.close_path()
    clay_fill(c, ch.skin, 0, cy, hr)
    c.new_path()
    sk_d = dark(ch.skin, 0.22)
    g = cairo.RadialGradient(-hr * 0.25, cy - hr * 0.55, 2, -hr * 0.25, cy - hr * 0.55, hr * 0.45)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.22)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.set_source(g)
    c.arc(-hr * 0.25, cy - hr * 0.55, hr * 0.45, 0, 2 * math.pi)
    c.fill()
    ey = cy - hr * 0.1
    ex = hr * 0.36
    look = p["look"] * 7
    # eye sockets (soft shading ties the eyes into the face)
    for sx in (-1, 1):
        g = cairo.RadialGradient(sx * ex, ey, 4, sx * ex, ey, hr * 0.3)
        g.add_color_stop_rgba(0, *sk_d, 0.28)
        g.add_color_stop_rgba(1, *sk_d, 0)
        c.set_source(g)
        c.arc(sx * ex, ey, hr * 0.3, 0, 2 * math.pi)
        c.fill()
    # cheeks
    for sx in (-1, 1):
        g = cairo.RadialGradient(sx * hr * 0.52, cy + hr * 0.3, 2, sx * hr * 0.52, cy + hr * 0.3, hr * 0.26)
        g.add_color_stop_rgba(0, 0.95, 0.45, 0.45, 0.4)
        g.add_color_stop_rgba(1, 0.95, 0.45, 0.45, 0)
        c.set_source(g)
        c.arc(sx * hr * 0.52, cy + hr * 0.3, hr * 0.26, 0, 2 * math.pi)
        c.fill()
    # pimples: only on cheeks / forehead / chin, small and subtle
    spots = [(-0.55, 0.42), (0.6, 0.38), (-0.25, -0.62), (0.32, -0.7), (0.15, 0.85), (-0.66, 0.2), (0.7, 0.18)]
    for k in range(min(ch.pimples, len(spots))):
        px, py = spots[k]
        blob(c, px * hr, cy + py * hr, 6, 5, rgb("#cf6a62"))
    # eyes: white, iris/pupil, glint, upper lid
    blink = (t * 1.0 + p["blink_seed"] * 0.37) % 3.7 < 0.12
    sad = mood in ("sad", "cry")
    ew, eh = 30, 26 if not sad else 20
    for sx in (-1, 1):
        x0 = sx * ex
        if blink:
            c.set_source_rgb(0.18, 0.12, 0.1)
            c.set_line_width(6)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(x0 - ew, ey + 2)
            c.curve_to(x0 - ew * 0.4, ey + 10, x0 + ew * 0.4, ey + 10, x0 + ew, ey + 2)
            c.stroke()
            continue
        c.new_path()
        ellipse_path(c, x0, ey, ew, eh)
        c.set_source_rgb(0.98, 0.97, 0.94)
        c.fill_preserve()
        c.set_source_rgba(0.3, 0.2, 0.18, 0.5)
        c.set_line_width(3)
        c.stroke()
        c.save()
        ellipse_path(c, x0, ey, ew, eh)
        c.clip()
        blob(c, x0 + look, ey + 3, 16, 18, rgb("#2a1c16"))
        c.set_source_rgba(1, 1, 1, 0.95)
        c.arc(x0 + look - 5, ey - 4, 5, 0, 2 * math.pi)
        c.fill()
        # heavy upper lid when sad / shy
        lid = {"sad": 0.45, "cry": 0.5, "shy": 0.25, "nervous": 0.15, "polite": 0.2}.get(mood, 0.08)
        c.set_source_rgb(*dark(ch.skin, 0.08))
        c.rectangle(x0 - ew, ey - eh, ew * 2, eh * 2 * lid)
        c.fill()
        c.restore()
        c.set_source_rgb(0.18, 0.12, 0.1)
        c.set_line_width(5 if not ch.lashes else 6)
        c.new_path()
        c.arc(x0, ey + eh * 0.15, ew * 1.02, math.pi * 1.12, math.pi * 1.88)
        c.stroke()
        if ch.lashes:
            for k in range(3):
                ax = x0 + sx * (ew * 0.55 + k * 6)
                c.move_to(ax, ey - eh * 0.8 + k * 4)
                c.line_to(ax + sx * 10, ey - eh * 1.15 + k * 4)
                c.stroke()
    # brows
    c.set_source_rgb(*dark(ch.hair, 0.3))
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(12 if not ch.lashes else 7)
    by = ey - 46
    tilt = {"sad": 12, "cry": 14, "nervous": 9, "shy": 5, "polite": 3}.get(mood, 0)
    if ch.unibrow:
        c.move_to(-ex - 34, by + tilt)
        c.curve_to(-ex * 0.3, by - 8, ex * 0.3, by - 8, ex + 34, by + tilt)
        c.stroke()
    else:
        for sx in (-1, 1):
            c.move_to(sx * (ex + 32), by + tilt)
            c.curve_to(sx * ex, by - 10, sx * (ex - 10), by - 8, sx * (ex - 26), by - tilt * 0.5)
            c.stroke()
    # nose: ONE connected shape (bridge -> bulb), centred between the eyes and mouth
    nr = 27 * ch.nose
    bend = ch.crooked * 14
    top_y = ey + 8
    tip_y = cy + hr * 0.3
    c.new_path()
    c.move_to(-10, top_y)
    c.curve_to(-14 + bend * 0.3, top_y + (tip_y - top_y) * 0.55, -nr * 1.05 + bend, tip_y - nr * 0.75,
               -nr * 1.05 + bend, tip_y + nr * 0.1)
    c.curve_to(-nr * 1.05 + bend, tip_y + nr * 0.95, nr * 1.05 + bend, tip_y + nr * 0.95, nr * 1.05 + bend, tip_y + nr * 0.1)
    c.curve_to(nr * 1.05 + bend, tip_y - nr * 0.75, 14 + bend * 0.3, top_y + (tip_y - top_y) * 0.55, 10, top_y)
    c.close_path()
    clay_fill(c, mix(ch.skin, ch.nose_col, 0.75), bend, tip_y - nr * 0.2, nr * 1.4)
    c.new_path()
    c.set_source_rgba(1, 1, 1, 0.35)
    c.new_path()
    ellipse_path(c, bend - nr * 0.35, tip_y - nr * 0.2, nr * 0.28, nr * 0.2, -0.4)
    c.fill()
    for sx in (-1, 1):   # nostrils
        blob(c, bend + sx * nr * 0.42, tip_y + nr * 0.5, nr * 0.16, nr * 0.1, dark(ch.nose_col, 0.5))
    g = cairo.RadialGradient(bend, tip_y + nr * 1.1, 2, bend, tip_y + nr * 1.1, nr * 1.3)
    g.add_color_stop_rgba(0, *sk_d, 0.35)
    g.add_color_stop_rgba(1, *sk_d, 0)
    c.set_source(g)
    c.arc(bend, tip_y + nr * 1.1, nr * 1.3, 0, math.pi)
    c.fill()
    # mouth with lips; buck teeth hang from the upper lip
    my = cy + hr * 0.64
    lip = ch.lips or dark(mix(ch.skin, rgb("#c4646a"), 0.6), 0.1)
    talk = p["talk"] and (math.sin(t * 14) > 0)
    w = {"smile": 44, "shy": 30, "laugh": 50, "polite": 34, "nervous": 34}.get(mood, 28)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    if mood == "grin":
        c.new_path()
        c.move_to(-48, my - 8)
        c.curve_to(-26, my + 34, 26, my + 34, 48, my - 8)
        c.curve_to(20, my - 2, -20, my - 2, -48, my - 8)
        c.set_source_rgb(0.97, 0.96, 0.93)
        c.fill_preserve()
        c.set_source_rgb(*dark(lip, 0.3))
        c.set_line_width(5)
        c.stroke()
    elif mood in ("laugh",) or talk:
        c.new_path()
        c.move_to(-w, my - 4)
        c.curve_to(-w * 0.5, my + 44, w * 0.5, my + 44, w, my - 4)
        c.curve_to(w * 0.4, my + 4, -w * 0.4, my + 4, -w, my - 4)
        c.set_source_rgb(0.4, 0.1, 0.12)
        c.fill()
        c.rectangle(-w * 0.6, my, w * 1.2, 10)
        c.set_source_rgb(0.97, 0.95, 0.9)
        c.fill()
    else:
        if mood in ("smile", "shy", "polite"):
            curve = 18
        elif mood in ("sad", "cry"):
            curve = -14
        else:
            curve = 2
        c.set_source_rgb(*dark(lip, 0.25))
        c.set_line_width(8)
        c.move_to(-w, my - curve * 0.3)
        c.curve_to(-w * 0.4, my + curve, w * 0.4, my + curve, w, my - curve * 0.3)
        c.stroke()
        c.set_source_rgba(*lip, 0.85)
        c.set_line_width(5)
        c.move_to(-w * 0.6, my + curve * 0.55 + 7)
        c.curve_to(-w * 0.2, my + curve * 0.8 + 11, w * 0.2, my + curve * 0.8 + 11, w * 0.6, my + curve * 0.55 + 7)
        c.stroke()
        if ch.buck_teeth:
            ty = my + curve * 0.7 - 2
            for sx in (-1, 1):
                clay_box(c, sx * 11 - 10, ty, 20, 24, 5, rgb("#f6efda"))
            c.set_source_rgb(*dark(lip, 0.25))
            c.set_line_width(7)
            c.move_to(-22, ty + 1)
            c.line_to(22, ty + 1)
            c.stroke()
    if ch.flour:
        for fx, fy, r in ((-0.5, 0.35, 16), (0.42, -0.5, 12), (0.55, 0.45, 10)):
            c.set_source_rgba(1, 1, 1, 0.55)
            c.arc(fx * hr, cy + fy * hr, r, 0, 2 * math.pi)
            c.fill()
    # tears
    if mood == "cry":
        k = (t * 0.6) % 1.0
        blob(c, ex + 10, ey + 26 + k * 120, 8, 13, rgb("#9cd4f5"), alpha=1 - k * 0.6)
    top = cy - hr
    style = ch.hair_style
    if style == "short":
        c.new_path()
        c.move_to(-hr * 0.98, cy - hr * 0.25)
        c.curve_to(-hr * 1.05, top - hr * 0.25, hr * 1.05, top - hr * 0.25, hr * 0.98, cy - hr * 0.25)
        c.curve_to(hr * 0.6, top + hr * 0.15, -hr * 0.6, top + hr * 0.25, -hr * 0.98, cy - hr * 0.25)
        clay_fill(c, ch.hair, 0, top, hr)
        c.new_path()
    elif style == "slick":
        c.new_path()
        c.move_to(-hr * 0.98, cy - hr * 0.3)
        c.curve_to(-hr * 1.0, top - hr * 0.35, hr * 1.1, top - hr * 0.3, hr * 0.98, cy - hr * 0.3)
        c.curve_to(hr * 0.5, top + hr * 0.05, -hr * 0.2, top + hr * 0.35, -hr * 0.98, cy - hr * 0.3)
        clay_fill(c, ch.hair, 0, top, hr)
        c.new_path()
    elif style == "combover":
        for sx in (-1, 1):
            blob(c, sx * hr * 0.86, cy - hr * 0.42, hr * 0.13, hr * 0.22, ch.hair)
        c.set_source_rgba(*ch.hair, 0.95)
        c.set_line_width(7)
        for k in range(4):
            c.move_to(-hr * 0.85, cy - hr * (0.55 + k * 0.08))
            c.curve_to(-hr * 0.3, top - 10 + k * 6, hr * 0.3, top - 6 + k * 6, hr * 0.8, cy - hr * (0.6 + k * 0.06))
            c.stroke()
    elif style == "long":
        c.new_path()
        c.move_to(-hr * 1.05, cy)
        c.curve_to(-hr * 1.1, top - hr * 0.3, hr * 1.1, top - hr * 0.3, hr * 1.05, cy)
        c.curve_to(hr * 0.75, top + hr * 0.1, -hr * 0.3, top + hr * 0.5, -hr * 1.05, cy)
        clay_fill(c, ch.hair, 0, top, hr)
        c.new_path()
    elif style == "quiff":
        c.new_path()
        c.move_to(-hr * 0.98, cy - hr * 0.3)
        c.curve_to(-hr * 1.05, top - hr * 0.2, -hr * 0.2, top - hr * 0.55, hr * 0.55, top - hr * 0.45)
        c.curve_to(hr * 1.15, top - hr * 0.3, hr * 1.05, cy - hr * 0.55, hr * 0.98, cy - hr * 0.3)
        c.curve_to(hr * 0.6, top + hr * 0.08, -hr * 0.3, top + hr * 0.3, -hr * 0.98, cy - hr * 0.3)
        c.close_path()
        clay_fill(c, ch.hair, 0, top - hr * 0.2, hr * 1.1)
        c.new_path()
        c.set_source_rgba(*light(ch.hair, 0.35), 0.6)
        c.set_line_width(6)
        for k in range(3):
            c.move_to(-hr * 0.5 + k * 30, top + 10)
            c.curve_to(-hr * 0.1 + k * 30, top - hr * 0.3, hr * 0.3 + k * 25, top - hr * 0.38, hr * 0.6 + k * 15, top - hr * 0.3)
            c.stroke()
    elif style in ("baker", "cap"):
        if style == "baker":
            clay_box(c, -hr * 0.85, top - hr * 0.05, hr * 1.7, hr * 0.38, hr * 0.12, rgb("#f7f4ee"))
            for k, dx in enumerate((-0.45, 0.0, 0.45)):
                blob(c, dx * hr, top - hr * (0.25 + 0.1 * (k == 1)), hr * 0.42, hr * 0.36, rgb("#fbf9f4"))
        else:
            c.new_path()
            c.move_to(-hr * 0.95, cy - hr * 0.45)
            c.curve_to(-hr * 0.95, top - hr * 0.3, hr * 0.95, top - hr * 0.3, hr * 0.95, cy - hr * 0.45)
            c.close_path()
            clay_fill(c, ch.cap, 0, top, hr)
            c.new_path()
            clay_box(c, -hr * 0.2, cy - hr * 0.55, hr * 1.35, hr * 0.16, hr * 0.08, dark(ch.cap, 0.1))
    elif style == "bun":
        blob(c, 0, top - hr * 0.15, hr * 0.38, hr * 0.32, ch.hair)
        c.new_path()
        c.move_to(-hr * 1.0, cy - hr * 0.1)
        c.curve_to(-hr * 1.05, top - hr * 0.2, hr * 1.05, top - hr * 0.2, hr * 1.0, cy - hr * 0.1)
        c.curve_to(hr * 0.7, top + hr * 0.2, -hr * 0.7, top + hr * 0.2, -hr * 1.0, cy - hr * 0.1)
        clay_fill(c, ch.hair, 0, top, hr)
        c.new_path()


def draw_cup(c, x, y, col=rgb("#f4eee4")):
    clay_box(c, x - 26, y - 34, 52, 68, 10, col)
    clay_box(c, x - 26, y - 8, 52, 22, 4, rgb("#b07a4b"))
    blob(c, x, y - 34, 28, 8, rgb("#6b4a2e"))


# ---------------------------------------------------------------- sets
def wall(c, col, floor_col, horizon=1250):
    g = cairo.LinearGradient(0, 0, 0, horizon)
    g.add_color_stop_rgb(0, *dark(col, 0.25))
    g.add_color_stop_rgb(1, *light(col, 0.08))
    c.set_source(g)
    c.rectangle(0, 0, W, horizon)
    c.fill()
    g = cairo.LinearGradient(0, horizon, 0, H)
    g.add_color_stop_rgb(0, *dark(floor_col, 0.2))
    g.add_color_stop_rgb(1, *light(floor_col, 0.12))
    c.set_source(g)
    c.rectangle(0, horizon, W, H - horizon)
    c.fill()
    c.set_source_rgba(0, 0, 0, 0.25)
    c.rectangle(0, horizon - 4, W, 10)
    c.fill()


def lamp_glow(c, x, y, r, col=(1.0, 0.85, 0.55), a=0.45):
    g = cairo.RadialGradient(x, y, 5, x, y, r)
    g.add_color_stop_rgba(0, *col, a)
    g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()
