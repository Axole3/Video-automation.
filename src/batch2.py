"""Batch 2: ten videos built from the three formats, with engagement CTAs.

usage:
  python3 batch2.py list
  python3 batch2.py render <name> <out.mp4>
"""
import sys

RED, BLUE, GREEN, YELLOW = ("RED", "#ff3b5c"), ("BLUE", "#3b8bff"), ("GREEN", "#2ee86e"), ("YELLOW", "#ffd23b")
PURPLE, ORANGE = ("PURPLE", "#b36bff"), ("ORANGE", "#ff8a3b")

RING_CTAS = [(0.22, "comment", "Comment your color NOW"),
             (0.60, "like", "Double-tap if yours is winning")]


def ring_end(part):
    return [("follow", f"Follow for Part {part}"), ("save", "Save it & rewatch"),
            ("comment", "Did you call it?")]


RING_VARIANTS = {
    "04_ring_race_part2": dict(
        seed=None,
        cfg=dict(TITLE=("WHICH BALL BREAKS", "THE MOST RINGS? PT.2"),
                 BALLS=[RED, BLUE, GREEN, YELLOW], CTAS=RING_CTAS, END_ITEMS=ring_end(3),
                 OUTRO=4.8),
        want=lambda r: r["tied_late"] and r["margin"] == 1 and 32 < r["dur"] < 50),
    "05_ring_duel_red_vs_blue": dict(
        seed=None,
        cfg=dict(TITLE=("RED vs BLUE", "WHO BREAKS MORE RINGS?"), BALLS=[RED, BLUE],
                 CTAS=[(0.22, "comment", "Team RED or team BLUE?"),
                       (0.60, "share", "Send this to your rival")],
                 END_ITEMS=ring_end(2), OUTRO=4.8),
        want=lambda r: r["margin"] == 1 and r["changes"] >= 2 and 30 < r["dur"] < 50),
    "06_ring_six_ball_chaos": dict(
        seed=None,
        cfg=dict(TITLE=("6 BALLS. 15 RINGS.", "WHO BREAKS THE MOST?"),
                 BALLS=[RED, BLUE, GREEN, YELLOW, PURPLE, ORANGE], N_RINGS=15, DR=26,
                 CTAS=RING_CTAS, END_ITEMS=ring_end(2), OUTRO=4.8),
        want=lambda r: r["margin"] == 1 and r["tied_late"] and 32 < r["dur"] < 55),
    "07_ring_comeback": dict(
        seed=None,
        cfg=dict(TITLE=("WHO WINS?", "(WATCH TILL THE END)"),
                 BALLS=[RED, BLUE, GREEN, YELLOW],
                 CTAS=[(0.22, "comment", "Comment who you think wins"),
                       (0.60, "like", "Double-tap if you'd never guess")],
                 END_ITEMS=ring_end(2), OUTRO=4.8),
        want=lambda r: r["deficit"] >= 3 and 32 < r["dur"] < 52),
}

ODD_END = lambda part: [("comment", "Comment your score /5"),
                        ("share", "Send to someone who'd fail"),
                        ("follow", f"Follow for Part {part}")]
BK, BD = "Inter Display Black", "Inter"
ODD_VARIANTS = {
    "08_odd_one_out_part2": dict(PART="PART 2", SALT=2, LEVELS=[
        ("E", "F", 7, 10, 4.0, "EASY", "#2ee86e", BK),
        ("b", "d", 7, 10, 5.0, "MEDIUM", "#3bc8ff", BD),
        ("5", "S", 8, 11, 5.0, "HARD", "#ffd23b", BK),
        ("VV", "W", 6, 12, 6.0, "EXPERT", "#ff8a3b", BK),
        ("O", "0", 8, 12, 6.0, "IMPOSSIBLE", "#ff3b5c", BK)]),
    "09_odd_one_out_part3": dict(PART="PART 3", SALT=3, LEVELS=[
        ("X", "Y", 7, 10, 4.0, "EASY", "#2ee86e", BK),
        ("C", "G", 7, 10, 5.0, "MEDIUM", "#3bc8ff", BK),
        ("P", "R", 8, 11, 5.0, "HARD", "#ffd23b", BK),
        ("cl", "d", 7, 12, 6.0, "EXPERT", "#ff8a3b", BD),
        ("ö", "ő", 9, 13, 6.0, "IMPOSSIBLE", "#ff3b5c", BD)]),
    "10_odd_one_out_part4": dict(PART="PART 4", SALT=4, LEVELS=[
        ("1", "7", 7, 10, 4.0, "EASY", "#2ee86e", BK),
        ("6", "8", 7, 10, 5.0, "MEDIUM", "#3bc8ff", BK),
        ("2", "Z", 8, 11, 5.0, "HARD", "#ffd23b", BK),
        ("69", "96", 6, 12, 6.0, "EXPERT", "#ff8a3b", BK),
        ("é", "è", 9, 13, 6.0, "IMPOSSIBLE", "#ff3b5c", BD)]),
}
for k, v in ODD_VARIANTS.items():
    nxt = int(v["PART"].split()[1]) + 1
    v.update(REVEAL_CTA=True, END_ITEMS=ODD_END(nxt), OUTRO=4.6)

STOP_VARIANTS = {
    "11_stop_at_7_77": dict(
        TARGET=7.77, RUN=10.0,
        CTAS=[(2.5, "comment", "Comment your time after")],
        END_ITEMS=[("comment", "Comment your time"), ("save", "Save it & try again"),
                   ("share", "Challenge a friend")]),
    "12_stop_blind_timer": dict(
        TARGET=10.0, RUN=12.5, BLIND_AFTER=3.0,
        TITLE=("BLIND TIMER:", "STOP AT 10.00"),
        SUBTITLE="Numbers vanish at 3s. Trust your gut.",
        CTAS=[(4.0, "comment", "Comment how close you got")],
        END_ITEMS=[("comment", "Comment your time"), ("save", "Save it & try again"),
                   ("share", "Challenge a friend")]),
    "13_stop_2x_speed": dict(
        TARGET=10.0, SPEED=2.0, RUN=6.25,
        TITLE=("2X SPEED:", "STOP AT 10.00"),
        SUBTITLE="It's twice as fast. Good luck.",
        CTAS=[],
        END_ITEMS=[("comment", "Comment your time"), ("save", "Save it & try again"),
                   ("share", "Challenge a friend")]),
}

# seeds chosen with search_rings.py (filled in below)
SEEDS = {"04_ring_race_part2": 1172, "05_ring_duel_red_vs_blue": 1217,
         "06_ring_six_ball_chaos": 1409, "07_ring_comeback": 1270}


def render(name, out):
    if name in RING_VARIANTS:
        import v1_ring_escape as m
        m.apply_config(RING_VARIANTS[name]["cfg"])
        m.render(SEEDS[name], out + ".video.mp4", out + ".wav", out)
    elif name in ODD_VARIANTS:
        import v2_odd_one_out as m
        m.apply_config(ODD_VARIANTS[name])
        m.render(out + ".video.mp4", out + ".wav", out)
    else:
        import v3_stop_at_10 as m
        m.apply_config(STOP_VARIANTS[name])
        m.render(out + ".video.mp4", out + ".wav", out)


if __name__ == "__main__":
    if sys.argv[1] == "list":
        print("\n".join([*RING_VARIANTS, *ODD_VARIANTS, *STOP_VARIANTS]))
    else:
        render(sys.argv[2], sys.argv[3])
