"""Does the first-to-score chance hold up? Each week from 2025/26 on is predicted from earlier matches only. Saves data/processed/first_goal_test.json."""
import json
from model import *
def minute(s): a, _, b = str(s).partition("+"); return float(a) + float(b or 0) / 100
d = load(); t = walk_forward(d, "2025-26", "2026-27", **SETTINGS); g = pd.read_csv(OUT / "goals.csv", dtype={"minute": str}); g["m"] = g.minute.map(minute)
o = g.sort_values("m", kind="stable").groupby(["season", "home", "away"], as_index=False).first()[["season", "home", "away", "side", "m"]]; t = t.merge(o, on=["season", "home", "away"], how="left")
t = t[t.home_goals.notna()]; assert (t.side.isna() == (t.home_goals + t.away_goals == 0)).all()
y = np.where(t.side.isna(), 1, np.where(t.side == t.home, 0, 2)); n = t.xh + t.xa; any_ = 1 - np.exp(-n); p = np.c_[t.xh / n * any_, np.exp(-n), t.xa / n * any_]
base = np.tile(np.bincount(y, minlength=3) / len(y), (len(y), 1)); ll = lambda q: float(-np.log(q[np.arange(len(y)), y]).mean()); won = np.where(t.side == t.home, t.home_goals - t.away_goals, t.away_goals - t.home_goals)[t.side.notna()]
out = dict(matches=len(t), model=round(ll(p), 3), usual=round(ll(base), 3), right=round(float((p.argmax(1) == y).mean()), 3), usual_right=round(float(base[0].max()), 3), said=p.mean(0).round(3).tolist(), real=base[0].round(3).tolist(), then=[round(float(x), 3) for x in ((won > 0).mean(), (won == 0).mean(), (won < 0).mean())], minute=float(t.m.median()))
print(out); json.dump(out, open(OUT / "first_goal_test.json", "w"))
