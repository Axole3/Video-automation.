"""Engagement call-to-action overlays: drawn icons (heart, comment, save, share, follow)
and animated pills that slide in toward the platform's right-hand button column."""
import math

from common import W, text, text_width, rounded_rect, ease_out_back, ease_out


def pop(t, dur=0.35):
    """Scale-in that is already ~full size on frame 0 (so thumbnails/first frame show the hook)."""
    return ease_out_back(0.35 + 0.65 * max(0.0, t) / dur)


def icon_heart(c, x, y, s, rgb=(1, 0.23, 0.36)):
    c.save()
    c.translate(x, y)
    k = s / 100
    c.scale(k, k)
    c.move_to(0, 38)
    c.curve_to(-30, 15, -50, 0, -50, -18)
    c.curve_to(-50, -40, -25, -50, 0, -28)
    c.curve_to(25, -50, 50, -40, 50, -18)
    c.curve_to(50, 0, 30, 15, 0, 38)
    c.close_path()
    c.set_source_rgb(*rgb)
    c.fill()
    c.restore()


def icon_comment(c, x, y, s, rgb=(1, 1, 1)):
    c.save()
    c.translate(x, y)
    k = s / 100
    c.scale(k, k)
    rounded_rect(c, -48, -40, 96, 70, 26)
    c.set_source_rgb(*rgb)
    c.fill()
    c.move_to(-22, 25)
    c.line_to(-34, 46)
    c.line_to(0, 28)
    c.close_path()
    c.fill()
    c.set_source_rgb(0.1, 0.1, 0.14)
    for dx in (-22, 0, 22):
        c.arc(dx, -5, 7, 0, 2 * math.pi)
        c.fill()
    c.restore()


def icon_save(c, x, y, s, rgb=(1, 0.82, 0.23)):
    c.save()
    c.translate(x, y)
    k = s / 100
    c.scale(k, k)
    c.move_to(-32, -44)
    c.line_to(32, -44)
    c.line_to(32, 44)
    c.line_to(0, 20)
    c.line_to(-32, 44)
    c.close_path()
    c.set_source_rgb(*rgb)
    c.fill()
    c.restore()


def icon_share(c, x, y, s, rgb=(1, 1, 1)):
    c.save()
    c.translate(x, y)
    k = s / 100
    c.scale(k, k)
    c.move_to(46, -6)
    c.line_to(6, -42)
    c.line_to(6, -20)
    c.curve_to(-30, -18, -48, 10, -46, 40)
    c.curve_to(-32, 14, -14, 8, 6, 8)
    c.line_to(6, 30)
    c.close_path()
    c.set_source_rgb(*rgb)
    c.fill()
    c.restore()


def icon_follow(c, x, y, s, rgb=(1, 0.17, 0.33)):
    c.save()
    c.translate(x, y)
    k = s / 100
    c.scale(k, k)
    c.arc(0, 0, 46, 0, 2 * math.pi)
    c.set_source_rgb(*rgb)
    c.fill()
    c.set_source_rgb(1, 1, 1)
    c.rectangle(-26, -7, 52, 14)
    c.fill()
    c.rectangle(-7, -26, 14, 52)
    c.fill()
    c.restore()


ICONS = {"like": icon_heart, "comment": icon_comment, "save": icon_save,
         "share": icon_share, "follow": icon_follow}


def cta_pill(c, t, kind, label, y, dur=3.0, size=46):
    """Pill that slides in from the right (where the like/comment buttons live),
    with an icon that pulses and a chevron pointing at the button column."""
    if t < 0 or t > dur:
        return
    a_in = ease_out(t / 0.35)
    a_out = 1 - ease_out((t - (dur - 0.3)) / 0.3) if t > dur - 0.3 else 1
    alpha = a_out
    tw = text_width(c, label, size, font="Inter")
    pw = tw + 170
    x = W / 2 - pw / 2 + (1 - a_in) * 700
    h = 104
    rounded_rect(c, x, y - h / 2, pw, h, h / 2)
    c.set_source_rgba(0.05, 0.05, 0.09, 0.82 * alpha)
    c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.9 * alpha)
    c.set_line_width(4)
    c.stroke()
    pulse = 1 + 0.18 * max(0, math.sin(t * 2 * math.pi * 1.6))
    c.push_group()
    ICONS[kind](c, x + 62, y, 62 * pulse)
    c.pop_group_to_source()
    c.paint_with_alpha(alpha)
    text(c, label, x + 110 + tw / 2, y, size, (1, 1, 1), font="Inter", alpha=alpha)
    # chevrons nudging toward the right-hand action buttons
    for i in range(2):
        off = (t * 60 + i * 26) % 52
        c.set_source_rgba(1, 1, 1, alpha * (0.9 - i * 0.4))
        cx = x + pw + 22 + off * 0.4 + i * 26
        c.set_line_width(7)
        c.move_to(cx, y - 16)
        c.line_to(cx + 16, y)
        c.line_to(cx, y + 16)
        c.stroke()


def end_actions(c, t, y, items, size=44):
    """Stacked end-card rows: [(kind, label), ...] popping in one after another."""
    for i, (kind, label) in enumerate(items):
        a = t - i * 0.25
        if a <= 0:
            continue
        s = ease_out_back(a / 0.35)
        yy = y + i * 105
        tw = text_width(c, label, size, font="Inter")
        x0 = W / 2 - (tw + 90) / 2
        c.save()
        c.translate(W / 2, yy)
        c.scale(s, s)
        c.translate(-W / 2, -yy)
        ICONS[kind](c, x0 + 30, yy, 66)
        text(c, label, x0 + 90 + tw / 2, yy, size, (1, 1, 1), font="Inter", stroke=8)
        c.restore()
