"""Version 2: machine learning on the same matches. It learns home win, draw or away win from form, Elo, rest days and version 1's own chances.
Trained on 2008/09 to 2018/19, tested on 2019/20 onwards. Kept only if it beats version 1."""
import json, warnings
from collections import defaultdict, deque
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from evaluate import RHO
from model import *

def features(d):
    """One row per match, using only what was known before that day. Elo: points move from loser to winner, more for a surprise."""
    d = d[d.home_goals.notna()].sort_values(["match_date", "tier"]); elo = {}; form, shots, seen = defaultdict(lambda: deque(maxlen=6)), defaultdict(lambda: deque(maxlen=6)), {}; out = []
    for day, today in d.groupby("day", sort=True):
        rows = list(today.itertuples())
        for m in rows:
            for c in (m.home, m.away): elo.setdefault(c, 1500 if m.tier == 1 else 1350)
            mean = lambda q, e: sum(q) / len(q) if q else e
            rest = [min(day - seen.get(c, day - 14), 14) for c in (m.home, m.away)]
            out.append((m.Index, elo[m.home] - elo[m.away], mean(form[m.home], 1.35) - mean(form[m.away], 1.35), mean(shots[m.home], 0) - mean(shots[m.away], 0), rest[0] - rest[1], *rest))
        for m in rows:
            h, a = m.home_goals, m.away_goals; p = 1 / (1 + 10 ** (-(elo[m.home] + 60 - elo[m.away]) / 400)); step = 20 * np.log1p(abs(h - a) + 1) * ((h > a) + .5 * (h == a) - p); elo[m.home] += step; elo[m.away] -= step
            for c, f, g in ((m.home, h, a), (m.away, a, h)): form[c].append(3 if f > g else 1 if f == g else 0); shots[c].append(f - g); seen[c] = day
    return pd.DataFrame(out, columns=["i", "elo", "form", "goal_difference", "rest", "rest_home", "rest_away"]).set_index("i")

if __name__ == "__main__":
    warnings.filterwarnings("ignore"); d = load(); t = walk_forward(d, "2008-09", "2026-27", **SETTINGS).join(features(d)).sort_values("day"); v1 = outcome(grid(t.xh, t.xa, RHO)); t["home_edge"], t["draw_edge"] = np.log(v1[:, 0] / v1[:, 2]), np.log(v1[:, 1]); y = result(t.home_goals, t.away_goals)
    old = (t.season < "2019-20").to_numpy(); own = ["elo", "form", "goal_difference", "rest", "rest_home", "rest_away"]; both = own + ["home_edge", "draw_edge"]; cv = TimeSeriesSplit(5); rows = [("Version 1", v1[~old])]
    for name, cols in (("without version 1", own), ("with version 1", both)):
        for kind, m, grid_ in (("Logistic regression", make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)), {"logisticregression__C": [.003, .01, .03, .1, 1]}),
                               ("Gradient boosting", HistGradientBoostingClassifier(random_state=1), {"learning_rate": [.02, .05], "max_iter": [50, 100, 200], "max_leaf_nodes": [4, 8], "min_samples_leaf": [50]})):
            fit = GridSearchCV(m, grid_, cv=cv, scoring="neg_log_loss", n_jobs=4).fit(t.loc[old, cols], y[old]); rows.append((f"{kind}, {name}", fit.predict_proba(t.loc[~old, cols])))
    base = np.tile(np.bincount(y[old], minlength=3) / old.sum(), ((~old).sum(), 1)); rows.insert(0, ("Same chances every match", base)); Y = y[~old]; one = -np.log(v1[~old][np.arange(len(Y)), Y]); rng = np.random.default_rng(1); pick = rng.integers(0, len(Y), (4000, len(Y))); table = []
    for name, p in rows:
        l = -np.log(p[np.arange(len(Y)), Y]); gap = (l - one)[pick].mean(1); table.append(dict(model=name, log_loss=round(l.mean(), 4), right=round(float((p.argmax(1) == Y).mean()), 3), gap=round((l - one).mean(), 4), low=round(np.quantile(gap, .025), 4), high=round(np.quantile(gap, .975), 4)))
    print(old.sum(), "train", len(Y), "test"); print(pd.DataFrame(table).to_string()); (OUT / "versions.json").write_text(json.dumps(dict(train=int(old.sum()), test=len(Y), models=table), indent=1))
