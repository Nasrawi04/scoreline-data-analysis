"""The real test: seasons from 2019/20, which played no part in choosing the settings. Each week is predicted from earlier matches only."""
import json, sys
from model import *

RHO = -.04
def binary(p, y): p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6); y = np.asarray(y, float); return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))

def all_chances(xh, xa, share):
    """Everything the page shows, from the two expected goals. share: part of the goals that come before half-time."""
    g = grid(xh, xa, RHO); n = g.shape[1]; tot = np.add.outer(np.arange(n), np.arange(n))
    xh, xa = np.asarray(xh), np.asarray(xa); g1, g2 = grid(xh * share, xa * share), grid(xh * (1 - share), xa * (1 - share)); f, s = xh + 0, xa + 0
    t1, t2 = (f + s) * share, (f + s) * (1 - share); half = grid(t1, t2)
    return dict(result=outcome(g), first=outcome(g1), second=outcome(g2), more=outcome(half), over15=(g * (tot > 1)).sum((1, 2)), over25=(g * (tot > 2)).sum((1, 2)), over35=(g * (tot > 3)).sum((1, 2)),
                both=g[:, 1:, 1:].sum((1, 2)), clean_home=g[:, :, 0].sum(1), clean_away=g[:, 0, :].sum(1)), g

if __name__ == "__main__":
    d = load(); old = d[(d.tier == 1) & (d.season < "2019-20") & d.home_half.notna()]
    share = (old.home_half + old.away_half).sum() / (old.home_goals + old.away_goals).sum()
    t = walk_forward(d, "2019-20", "2026-27", **SETTINGS); t = t[t.home_half.notna()]; p, g = all_chances(t.xh, t.xa, share)
    h, a, h1, a1 = (t[c].to_numpy(int) for c in ("home_goals", "away_goals", "home_half", "away_half")); oh, oa, o1, o2 = (old[c].to_numpy(int) for c in ("home_goals", "away_goals", "home_half", "away_half"))
    three = dict(result=(result(h, a), result(oh, oa)), first=(result(h1, a1), result(o1, o2)), second=(result(h - h1, a - a1), result(oh - o1, oa - o2)), more=(result(h1 + a1, h - h1 + a - a1), result(o1 + o2, oh - o1 + oa - o2)))
    two = dict(over15=(h + a > 1, oh + oa > 1), over25=(h + a > 2, oh + oa > 2), over35=(h + a > 3, oh + oa > 3), both=((h > 0) & (a > 0), (oh > 0) & (oa > 0)), clean_home=(a == 0, oa == 0), clean_away=(h == 0, oh == 0))
    rows = []
    for k, (y, o) in three.items():
        base = np.bincount(o, minlength=3) / len(o); rows.append((k, log_loss(np.tile(base, (len(y), 1)), y), log_loss(p[k], y), (y == base.argmax()).mean(), (p[k].argmax(1) == y).mean(), p[k].mean(0).round(3), (np.bincount(y, minlength=3) / len(y)).round(3)))
    for k, (y, o) in two.items():
        b = o.mean(); rows.append((k, binary(np.full(len(y), b), y), binary(p[k], y), max(y.mean(), 1 - y.mean()), ((p[k] > .5) == y).mean(), p[k].mean().round(3), y.mean().round(3)))
    s = pd.DataFrame(rows, columns=["what", "same_every_match", "model", "usual_right", "model_right", "model_says", "really"]); print(len(t), "matches, first-half share", round(share, 3)); print(s.round(4).to_string())
    top = g.reshape(len(g), -1).argmax(1); print("exact score right", ((top // 11 == h) & (top % 11 == a)).mean().round(3), "always 1-1", ((h == 1) & (a == 1)).mean().round(3))
    for name, (u, v) in {"likeliest": (top // 11, top % 11), "rounded": rounded(t.xh, t.xa), "shown": shown(t.xh, t.xa, g)}.items(): print(f"score shown, {name}: exact {((u == h) & (v == a)).mean():.3f}, right winner {(result(u, v) == three['result'][0]).mean():.3f}, says 1-1 {((u == 1) & (v == 1)).mean():.3f}, says draw {(u == v).mean():.3f} (really {(h == a).mean():.3f}), goals {(u + v).mean():.2f} against {(h + a).mean():.2f} real")
    q = pd.DataFrame({"p": p["result"].ravel(), "y": np.eye(3)[three["result"][0]].ravel()}); q["bin"] = (q.p * 10).astype(int); q = q.groupby("bin").agg(said=("p", "mean"), happened=("y", "mean"), n=("y", "size")); print(q.round(3).to_string()); q.to_csv(OUT / "test_calibration.csv", index=False)
    print(t.assign(l=-np.log(p["result"][np.arange(len(t)), three["result"][0]])).groupby("season").l.mean().round(4).to_dict())
    up = {s: set(d.home[(d.season == s) & (d.tier == 1)]) - set(d.home[(d.season == q) & (d.tier == 1)]) for q, s in zip(sorted(d.season.unique()), sorted(d.season.unique())[1:])}
    m = np.array([(x.home in up[x.season]) != (x.away in up[x.season]) for x in t.itertuples()]); pts = lambda c, x: np.where(c, x[:, 0], x[:, 2]); first = np.array([x.home in up[x.season] for x in t.itertuples()])
    print("promoted clubs, wins against others: model", pts(first, p["result"])[m].mean().round(3), "real", np.where(first, h > a, a > h)[m].mean().round(3), m.sum())
