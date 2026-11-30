"""72 'The Elevator' - fully code-animated clay-style episode (no AI images), whispered narration.
usage: python3 ep72_elevator.py"""
import math
import os
import sys

import cairo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shorts_batch as sb  # noqa: E402
from clay import (W, H, Char, draw_char, draw_cup, rgb, light, dark, blob, clay_box, rrect, clay_fill,  # noqa: E402
                  soft_shadow, wall, lamp_glow, finish, mix)
from batch20b_stories import STORIES  # noqa: E402

UGLY = Char(skin=rgb("#f0c1a0"), hair_style="combover", hair=rgb("#4a3426"), shirt=rgb("#e8dcc2"),
            tie=rgb("#c23a35"), nose=1.45, crooked=0.6, ears=1.6, unibrow=True, buck_teeth=True, pimples=5,
            width=1.25, height=0.85, head=1.08, chin=1.2)
GIRL = Char(skin=rgb("#f5cdb2"), hair_style="long", hair=rgb("#1f1717"), shirt=rgb("#f4efe6"),
            jacket=rgb("#c8323a"), pants=rgb("#2a2a33"), nose=0.8, lashes=True, lips=rgb("#c2414e"),
            width=0.85, height=1.05, head=0.95, chin=0.85)
HUNK = Char(skin=rgb("#e9b994"), hair_style="slick", hair=rgb("#2b1d14"), shirt=rgb("#f2f2f2"),
            jacket=rgb("#2c3e63"), tie=rgb("#33415e"), nose=0.85, width=1.0, height=1.25, head=0.95, chin=1.35)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def camera(c, prog, z=0.045, cx=W / 2, cy=H * 0.6):
    s = 1 + z * prog
    c.translate(cx, cy)
    c.scale(s, s)
    c.translate(-cx, -cy)


# ------------------------------------------------------------------ sets
def elevator_set(c, t, floor=None):
    steel = rgb("#b9b4ab")
    wall(c, steel, rgb("#6d5a4a"), horizon=1330)
    for k in range(5):                       # brushed steel panels
        x = 40 + k * 205
        rrect(c, x, 220, 185, 1060, 14)
        clay_fill(c, mix(steel, rgb("#d9d3c8"), 0.25 + 0.1 * (k % 2)), x + 92, 750, 600)
    c.new_path()
    # ceiling + light strip
    c.set_source_rgb(*dark(steel, 0.45))
    c.rectangle(0, 0, W, 200)
    c.fill()
    clay_box(c, 240, 120, 600, 46, 22, rgb("#fff3d6"))
    lamp_glow(c, W / 2, 150, 700, a=0.35)
    # floor indicator
    clay_box(c, 420, 240, 240, 80, 20, rgb("#2b2724"))
    if floor is not None:
        c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(52)
        txt = str(floor)
        e = c.text_extents(txt)
        c.set_source_rgb(1.0, 0.62, 0.25)
        c.move_to(540 - e.width / 2 - e.x_bearing, 300)
        c.show_text(txt)
    # handrail
    clay_box(c, 30, 1080, 1020, 34, 17, rgb("#d8d2c6"))


def lobby_set(c, t):
    wall(c, rgb("#d9c7a8"), rgb("#9a7b5f"), horizon=1300)
    for k in range(3):                       # tall warm windows
        x = 80 + k * 330
        clay_box(c, x, 220, 260, 760, 24, rgb("#f6e6c4"))
        lamp_glow(c, x + 130, 600, 420, a=0.25)
        c.set_source_rgba(0.5, 0.4, 0.3, 0.5)
        c.set_line_width(10)
        c.move_to(x + 130, 230)
        c.line_to(x + 130, 970)
        c.stroke()
    # plant
    clay_box(c, 880, 1110, 130, 180, 30, rgb("#8a5a3c"))
    for k in range(7):
        a = -1.2 + k * 0.4 + math.sin(t * 1.2 + k) * 0.03
        blob(c, 945 + math.sin(a) * 90, 1020 - math.cos(a) * 110, 40, 85, rgb("#4f8a4c"), rot=a)


def hallway_set(c, t):
    wall(c, rgb("#c7b8a3"), rgb("#7b6352"), horizon=1280)
    # perspective: back wall + doors
    clay_box(c, 330, 520, 420, 640, 20, rgb("#e3d6c2"))
    for x in (60, 860):
        clay_box(c, x, 420, 160, 760, 18, rgb("#8c5c3f"))
        blob(c, x + (130 if x < 500 else 30), 820, 12, 12, rgb("#e2b85a"))
    for y in (150, 380):
        clay_box(c, 380, y, 320, 40, 20, rgb("#fff3d6"))
        lamp_glow(c, 540, y + 20, 520, a=0.3)


def office_night_set(c, t):
    wall(c, rgb("#3c4766"), rgb("#2a2c3a"), horizon=1300)
    # window with night city
    clay_box(c, 150, 220, 780, 620, 26, rgb("#1b2440"))
    for k in range(26):
        bx = 180 + (k * 97) % 720
        bh = 120 + (k * 53) % 330
        clay_box(c, bx, 840 - bh, 60, bh, 6, rgb("#2b3557"))
        for w in range(3):
            if (k + w) % 3:
                c.set_source_rgba(1.0, 0.85, 0.45, 0.55 + 0.2 * math.sin(t * 2 + k + w))
                c.rectangle(bx + 12 + w * 14, 860 - bh + 20 + (w * 37) % max(1, bh - 60), 8, 10)
                c.fill()
    lamp_glow(c, 790, 980, 380, col=(1.0, 0.8, 0.45), a=0.4)


def desk(c, x, y, w, col=rgb("#8a5a3c")):
    soft_shadow(c, x + w / 2, y + 330, w * 0.55, 30, 0.5)
    clay_box(c, x, y, w, 70, 20, light(col, 0.05))
    clay_box(c, x + 20, y + 50, w - 40, 280, 20, col)


def button_panel(c, t, lit_upto):
    wall(c, rgb("#a8a39a"), rgb("#6d5a4a"), horizon=H)
    clay_box(c, 260, 200, 560, 1500, 60, rgb("#cdc7bc"))
    clay_box(c, 380, 270, 320, 120, 26, rgb("#2b2724"))
    c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(78)
    txt = str(max(1, lit_upto))
    e = c.text_extents(txt)
    c.set_source_rgb(1.0, 0.62, 0.25)
    c.move_to(540 - e.width / 2 - e.x_bearing, 360)
    c.show_text(txt)
    for n in range(12):
        col, row = n % 2, n // 2
        x, y = 430 + col * 220, 1520 - row * 200
        on = (n + 1) == lit_upto
        blob(c, x, y, 72, 72, rgb("#e7e1d6"))
        blob(c, x, y, 54, 54, rgb("#ffb347") if on else rgb("#bdb6aa"))
        if on:
            lamp_glow(c, x, y, 170, col=(1.0, 0.7, 0.3), a=0.55)
        c.set_font_size(44)
        s = str(n + 1)
        e = c.text_extents(s)
        c.set_source_rgb(0.25, 0.2, 0.18)
        c.move_to(x - e.width / 2 - e.x_bearing, y + e.height / 2)
        c.show_text(s)


# ------------------------------------------------------------------ scenes (line -> image no.)
def scene(c, n, ts, dur):
    prog = ts / max(dur, 0.01)
    c.save()
    if n == 1:      # every morning, same elevator
        camera(c, prog)
        elevator_set(c, ts, floor=1 + int(prog * 11))
        draw_char(c, UGLY, 540, 1660, 1.05, ts, dict(mood="shy", hold_r="cup", arm_r=0.55, look=0.3, blink_seed=1))
    elif n == 2:    # floor one to twelve
        button_panel(c, ts, 1 + min(11, int(prog * 12)))
    elif n == 3:    # bought her a coffee too
        camera(c, prog)
        lobby_set(c, ts)
        draw_char(c, UGLY, 520, 1700, 1.1, ts, dict(mood="smile", hold_r="cup", hold_l="cup", arm_r=0.6, arm_l=0.6,
                                                    bounce=0.6, blink_seed=2))
    elif n == 4:    # held it out when the doors closed
        camera(c, prog, z=0.06)
        elevator_set(c, ts, floor=3)
        a = 0.25 + 1.05 * ease(prog * 1.6)
        draw_char(c, UGLY, 470, 1660, 1.05, ts, dict(mood="nervous", hold_r="cup", arm_r=a, look=0.6, blink_seed=3))
    elif n == 5:    # she already had one
        camera(c, prog)
        elevator_set(c, ts, floor=7)
        draw_char(c, GIRL, 560, 1680, 1.05, ts, dict(mood="polite", hold_r="cup", arm_r=0.95, look=-0.4, blink_seed=4))
    elif n == 6:    # the handsome guy on floor nine
        camera(c, prog, z=0.03)
        hallway_set(c, ts)
        lean = 0.06 * math.sin(ts * 3)
        draw_char(c, HUNK, 690, 1700, 1.0, ts, dict(mood="smile", look=-0.6, blink_seed=5, talk=True))
        draw_char(c, GIRL, 380, 1700, 1.0, ts, dict(mood="laugh", look=0.7, lean=lean, arm_r=0.5, blink_seed=6))
    elif n == 7:    # drank both coffees, alone
        camera(c, prog, z=0.05, cy=H * 0.55)
        office_night_set(c, ts)
        draw_char(c, UGLY, 540, 1560, 1.0, ts, dict(mood="cry", head_tilt=0.08, look=0.0, blink_seed=7,
                                                    arm_l=0.05, arm_r=0.05))
        desk(c, 160, 1200, 760)
        draw_cup(c, 380, 1170)
        draw_cup(c, 700, 1170)
    c.restore()
    finish(c, warm=(0.55, 0.65, 1.0) if n == 7 else (1.0, 0.85, 0.6))


def main():
    st = [s for s in STORIES if s["id"] == 72][0]
    lines = []
    for k, (text, sc, who) in enumerate(st["lines"]):
        wl = text.split()
        hl = {wl[-1], max(wl, key=lambda w: len(w.strip(".,!?¿¡\"")))}
        lines.append((text, (k + 1) if sc else None, hl))
    sb.BD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build")
    sb.STORIES["pilot72"] = dict(
        out="72_the_elevator_v2.mp4", lines=lines,
        sfx=[(0, 0.2, "ding_1", 0.10), (1, 0.0, "tick", 0.06), (1, 0.6, "tick", 0.06), (1, 1.2, "ding_2", 0.08),
             (3, 0.5, "air_hiss_1", 0.05), (5, 0.3, "footstep_01", 0.18), (5, 0.7, "footstep_02", 0.16),
             (6, 0.2, "tick", 0.05)],
        amb=("bus_interior", 0, 6, 0.04))
    sb.render("pilot72", scene_fn=scene)


if __name__ == "__main__":
    main()
