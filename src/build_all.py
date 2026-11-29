"""Re-render every video in videos/ (e.g. after changing sounds).

usage: python3 build_all.py [name-filter]      (runs 4 renders in parallel)
"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "..", "build", "final")
VIDEOS = os.path.join(ROOT, "..", "videos")

JOBS = [
    ("01_ring_escape", ["v1_ring_escape.py", "render", "206", "{out}"]),
    ("02_odd_one_out", ["v2_odd_one_out.py", "{out}"]),
    ("03_stop_at_10", ["v3_stop_at_10.py", "{out}"]),
    ("04_ring_race_part2", ["batch2.py", "render", "04_ring_race_part2", "{out}"]),
    ("05_ring_duel_red_vs_blue", ["batch2.py", "render", "05_ring_duel_red_vs_blue", "{out}"]),
    ("06_ring_six_ball_chaos", ["batch2.py", "render", "06_ring_six_ball_chaos", "{out}"]),
    ("07_ring_comeback", ["batch2.py", "render", "07_ring_comeback", "{out}"]),
    ("08_odd_one_out_part2", ["batch2.py", "render", "08_odd_one_out_part2", "{out}"]),
    ("09_odd_one_out_part3", ["batch2.py", "render", "09_odd_one_out_part3", "{out}"]),
    ("10_odd_one_out_part4", ["batch2.py", "render", "10_odd_one_out_part4", "{out}"]),
    ("11_stop_at_7_77", ["batch2.py", "render", "11_stop_at_7_77", "{out}"]),
    ("12_stop_blind_timer", ["batch2.py", "render", "12_stop_blind_timer", "{out}"]),
    ("13_stop_2x_speed", ["batch2.py", "render", "13_stop_2x_speed", "{out}"]),
    ("14_liquid_will_it_overflow", ["liquid_videos.py", "overflow", "{out}"]),
    ("15_liquid_plinko", ["liquid_videos.py", "plinko", "{out}"]),
    ("16_liquid_which_cup_fills_first", ["liquid_videos.py", "cups", "{out}"]),
    ("17_illusion_black_and_white", ["batch3_videos.py", "afterimage", "{out}"]),
    ("18_say_the_color_test", ["batch3_videos.py", "stroop", "{out}"]),
    ("19_hidden_number_test", ["batch3_videos.py", "numbers", "{out}"]),
    ("20_memory_test", ["batch3_videos.py", "memory", "{out}"]),
    ("21_mind_reading_trick", ["batch3_videos.py", "mindread", "{out}"]),
    ("22_would_you_rather", ["batch3_videos.py", "wyr", "{out}"]),
    ("23_pick_a_gift", ["batch3_videos.py", "gifts", "{out}"]),
    ("24_liquid_which_ball_overflows", ["liquid_videos2.py", "balls", "{out}"]),
    ("25_liquid_plinko_7_bins", ["liquid_videos2.py", "plinko7", "{out}"]),
    ("26_liquid_which_cup_fills_first_pt2", ["liquid_videos2.py", "cups2", "{out}"]),
    ("27_liquid_color_race_lanes", ["liquid_videos2.py", "lanes", "{out}"]),
    ("28_liquid_guess_the_final_color", ["liquid_videos2.py", "colormix", "{out}"]),
    ("29_liquid_hourglass_how_long", ["liquid_videos2.py", "hourglass", "{out}"]),
    ("30_liquid_which_glass_holds_more", ["liquid_videos2.py", "whichmore", "{out}"]),
    ("31_liquid_dam_break_houses", ["liquid_videos2.py", "dam", "{out}"]),
    ("32_liquid_funnel_race", ["liquid_videos2.py", "funnels", "{out}"]),
    ("33_liquid_which_shape_fills_first", ["liquid_videos2.py", "shapes", "{out}"]),
]


def run(job):
    name, cmd = job
    out = os.path.join(OUT, name + ".mp4")
    args = ["python3"] + [c.format(out=out) for c in cmd]
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    ok = r.returncode == 0 and os.path.exists(out)
    if ok:
        shutil.copy(out, os.path.join(VIDEOS, name + ".mp4"))
    last = (r.stdout.strip().splitlines() or [""])[-1]
    print(("OK  " if ok else "FAIL"), name, last if ok else r.stderr[-800:], flush=True)
    return ok


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    jobs = [j for j in JOBS if flt in j[0]]
    # longest renders first so the pool stays busy
    jobs.sort(key=lambda j: 0 if ("ring" in j[0] or "liquid" in j[0]) else 1)
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(run, jobs))
    print(f"{sum(res)}/{len(res)} rendered")
