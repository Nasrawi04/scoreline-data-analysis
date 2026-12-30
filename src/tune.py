"""Picks the model's settings on 2011/12 to 2018/19 only. Later seasons are kept for the real test."""
import os
os.environ["OPENBLAS_NUM_THREADS"] = os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
import itertools, time
from concurrent.futures import ProcessPoolExecutor
from model import *

def run(s):
    d = load(); t = walk_forward(d, "2011-12", "2018-19", **s); y = result(t.home_goals, t.away_goals)
    return s, min((log_loss(outcome(grid(t.xh, t.xa, rho)), y), rho) for rho in (0, -.04, -.08, -.12)), log_loss(outcome(grid(t.xh, t.xa)), y), len(t)

if __name__ == "__main__":
    t0 = time.time(); S = [dict(half_life=h, ridge=r) for h, r in itertools.product((250, 300, 365, 430), (.5, 1, 2))]
    with ProcessPoolExecutor(6) as p:
        for s, best, plain, n in sorted(p.map(run, S), key=lambda x: x[1]): print(s, "log loss %.4f with rho %s, %.4f without" % (*best, plain), n)
    print(round(time.time() - t0), "seconds")
