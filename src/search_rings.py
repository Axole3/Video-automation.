"""Find seeds for ring-race variants. usage: python3 search_rings.py <variant>"""
import sys
import v1_ring_escape as v
from batch2 import RING_VARIANTS


def stats(seed):
    s = v.Sim(seed).run_headless()
    if s.done_t is None:
        return None
    running = [0] * len(v.BALLS)
    leader, changes, max_deficit_of_winner = None, 0, 0
    breaks = [e for e in s.events if e[1] == "break"]
    win = max(range(len(v.BALLS)), key=lambda i: s.score[i])
    tied_late = False
    for idx, (_, _, (k, bi)) in enumerate(breaks):
        running[bi] += 1
        m = max(running)
        leaders = [i for i, x in enumerate(running) if x == m]
        if len(leaders) == 1 and leaders[0] != leader:
            changes += leader is not None
            leader = leaders[0]
        max_deficit_of_winner = max(max_deficit_of_winner, m - running[win])
        if idx >= len(breaks) - 3 and len(leaders) > 1:
            tied_late = True
    sc = sorted(s.score, reverse=True)
    return dict(seed=seed, dur=round(s.done_t, 1), score=s.score, margin=sc[0] - sc[1],
                changes=changes, deficit=max_deficit_of_winner, tied_late=tied_late)


if __name__ == "__main__":
    name = sys.argv[1]
    cfg = RING_VARIANTS[name]["cfg"]
    v.apply_config(cfg)
    want = RING_VARIANTS[name]["want"]
    res = []
    for seed in range(1000, 1500):
        r = stats(seed)
        if r and r["margin"] >= 1 and want(r):
            res.append(r)
    res.sort(key=lambda r: (-r["changes"], -r["deficit"]))
    for r in res[:6]:
        print(r)
