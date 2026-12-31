"""Expected goals for any two clubs, from results only. Each club gets an attack and a defence rating."""
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/processed"
# Chosen on the seasons up to 2018/19 (src/tune.py), then left alone
SETTINGS = dict(half_life=300, ridge=1)
WINDOW = 5 * 365

def load():
    d = pd.read_csv(OUT / "matches.csv", parse_dates=["match_date"]); d["day"] = (d.match_date - pd.Timestamp("2000-01-01")).dt.days
    return d

class Ratings:
    """log(goals) = average + home + my attack - your defence. Recent matches count more, and clubs with few matches stay near average."""
    def __init__(self, d, day, half_life, ridge, start=None):
        past = d[(d.day < day) & (d.day >= day - WINDOW) & d.home_goals.notna()]
        season = d.season[d.day >= day].min() if (d.day >= day).any() else d.season.max()
        clubs = sorted(set(past.home) | set(past.away)); at = {c: i for i, c in enumerate(clubs)}; n = len(clubs)
        # Second-division clubs get their own average. Clubs that move up or down show how far apart the divisions are
        last = past[past.season < season]; last = last[last.season == last.season.max()]; top = set(last.home[last.tier == 1])
        low = np.array([c not in top for c in clubs], float)
        h, a, m = past.home.map(at).to_numpy(), past.away.map(at).to_numpy(), len(past); w = .5 ** ((day - past.day.to_numpy()) / half_life)
        X = np.zeros((2 * m, 4 + 2 * n)); r = np.arange(m); X[:, 0] = 1; X[r, 1] = 1
        for rows, i, j in ((r, h, a), (r + m, a, h)):
            X[rows, 2] = low[i]; X[rows, 3] = -low[j]; X[rows, 4 + i] = 1; X[rows, 4 + n + j] = -1
        y = np.r_[past.home_goals, past.away_goals].astype(float); w = np.r_[w, w]; P = np.r_[1e-3, 1e-3, 1e-3, 1e-3, np.full(2 * n, ridge)]
        b = np.zeros(4 + 2 * n); b[0] = np.log(y.mean())
        if start is not None:
            b[:4] = start.b[:4]
            for c, i in at.items():
                if c in start.at: k = start.at[c]; b[4 + i], b[4 + n + i] = start.b[4 + k], start.b[4 + len(start.at) + k]
        for _ in range(25):
            mu = np.exp(X @ b); step = np.linalg.solve((X * (w * mu)[:, None]).T @ X + np.diag(P), X.T @ (w * (y - mu)) - P * b); b += np.clip(step, -1, 1)
            if np.abs(step).max() < 1e-5: break
        self.b, self.at, self.low, self.n = b, at, low, n

    def club(self, c):
        i = self.at[c]; return self.b[4 + i] + self.b[2] * self.low[i], self.b[4 + self.n + i] + self.b[3] * self.low[i]
    def expected(self, home, away):
        (ah, dh), (aa, da) = self.club(home), self.club(away); return np.exp(self.b[0] + self.b[1] + ah - da), np.exp(self.b[0] + aa - dh)

def grid(lh, la, rho=0.0, n=11):
    """Chance of every scoreline. rho moves a little weight between 0-0, 1-1, 1-0 and 0-1, which plain Poisson gets slightly wrong."""
    k = np.arange(n); f = np.cumprod(np.r_[1.0, k[1:]]); lh, la = np.atleast_1d(lh)[:, None], np.atleast_1d(la)[:, None]
    g = (np.exp(-lh) * lh ** k / f)[:, :, None] * (np.exp(-la) * la ** k / f)[:, None, :]; lh, la = lh[:, 0], la[:, 0]
    g[:, 0, 0] *= 1 - lh * la * rho; g[:, 0, 1] *= 1 + lh * rho; g[:, 1, 0] *= 1 + la * rho; g[:, 1, 1] *= 1 - rho
    return g / g.sum((1, 2), keepdims=True)

def rounded(lh, la):
    """Each side's expected goals, rounded. Shown as the score on 1 January 2027."""
    return np.floor(np.asarray(lh) + .5).astype(int), np.floor(np.asarray(la) + .5).astype(int)

CLEAR = .4   # a side with more than this chance of winning never gets a draw as its score
def shown(lh, la, g):
    """The score to show: expected goals, rounded. If that is a draw but one side is the clear favourite, its likeliest win is shown instead."""
    h, a = rounded(np.atleast_1d(lh), np.atleast_1d(la)); p = outcome(g); n = g.shape[1]; i, j = np.indices((n, n)); home = p[:, 0] >= p[:, 2]
    best = (g * np.where(home[:, None, None], i > j, i < j)).reshape(len(g), -1).argmax(1); fix = (h == a) & (np.maximum(p[:, 0], p[:, 2]) > CLEAR)
    return np.where(fix, best // n, h), np.where(fix, best % n, a)

def outcome(g):
    n = g.shape[1]; low = np.tril(np.ones((n, n)), -1); return np.stack([(g * low).sum((1, 2)), np.trace(g, axis1=1, axis2=2), (g * low.T).sum((1, 2))], 1)

def result(h, a): return np.where(h > a, 0, np.where(h == a, 1, 2))
def log_loss(p, y): return float(-np.log(p[np.arange(len(y)), y]).mean())

def walk_forward(d, first, last, **settings):
    """Predicts each week using only matches played before that week."""
    t = d[(d.tier == 1) & (d.season >= first) & (d.season <= last) & d.home_goals.notna()].copy(); model, out = None, []
    for week, m in t.groupby((t.day - 3) // 7):
        model = Ratings(d, m.day.min(), start=model, **settings)
        out += [(i, *model.expected(h, a)) for i, h, a in zip(m.index, m.home, m.away)]
    e = pd.DataFrame(out, columns=["i", "xh", "xa"]).set_index("i"); return t.join(e)
