"""Each player's goals per full match, and an honest test of it.
Settings are chosen by predicting 21 August to 7 November from last season. The test is 8 November onwards, predicted from what was known on 7 November."""
import json
import numpy as np, pandas as pd
from build import OUT, RAW, SEASON
from lineups import remember
from squads import all_squads, key

LAST, CUT = "2025-26", "2026-11-08"
SETTINGS = dict(worth=16, last=.75)      # chosen below: how many matches the usual rate for his position is worth, and how much last season counts
FULL = lambda q: q.starts * .9 + q.subs * .27   # full matches played, as a guess: starters usually go off a little early

def with_goals(q, g, m):
    """Full matches and goals for every player. A page can be a match behind, so goals are counted only up to the last match its table covers.
    Manchester City give only a total, so theirs is shared out to eleven players a match."""
    q = q.copy(); q["full"] = FULL(q); q["goals"] = 0; g = g[g.kind != "own goal"].assign(key=lambda x: x.player.map(key))
    for c, x in q.groupby("club"):
        days = sorted(m.match_date[(m.home == c) | (m.away == c)]); covered = min(round(x.starts.sum() / 11), len(days)); n = g.key[(g.side == c) & (g.match_date <= (days[covered - 1] if covered else ""))].value_counts()
        if x.subs.sum() == 0: q.loc[x.index, "full"] = x.starts * 11 * covered / x.starts.sum()
        q.loc[x.index, "goals"] = x.key.map(n).fillna(0).astype(int); q.loc[x.index, "covered"] = covered
    return q

def usual(q):
    """Goals per full match for each position, from last season."""
    s = q.groupby("position")[["goals", "full"]].sum(); return (s.goals / s.full).to_dict()

def rates(now, last, typical, worth, last_counts):
    """This season, some of last season, and the usual rate for his position. A few lucky goals can't make someone a star."""
    old = last.groupby("key")[["goals", "full"]].sum(); g0, f0 = now.key.map(old.goals).fillna(0), now.key.map(old.full).fillna(0); p = now.position.map(typical)
    return (now.goals + last_counts * g0 + worth * p) / (now.full + last_counts * f0 + worth)

def tables(folder, season, end="9"):
    """Everyone's goals and full matches, from the club pages in one folder."""
    m = pd.read_csv(OUT / "matches.csv"); m = m[(m.tier == 1) & m.home_goals.notna() & (m.season == season) & (m.match_date < end)]
    return with_goals(all_squads(RAW / folder), pd.read_csv(OUT / "goals.csv").merge(m[["season", "home", "away", "match_date"]], on=["season", "home", "away"]), m)

def squads_now():
    """This season's players with a rate each. Last season's table is saved once, because it doesn't change."""
    file = OUT / "last_season.csv"
    if not file.exists(): tables("wikipedia_last", LAST)[["player", "key", "position", "club", "goals", "full"]].round(2).to_csv(file, index=False)
    last = pd.read_csv(file); q = tables("wikipedia", SEASON); q["covered"] = q.covered.fillna(0)
    # A table that no longer adds up is swapped for the last one that did
    keep = OUT / "squads.csv"
    if keep.exists():
        old = pd.read_csv(keep); played = old.groupby("club").covered.first(); x = q.groupby("club").agg(starts=("starts", "sum"), subs=("subs", "sum"), covered=("covered", "first"))
        bad = [c for c in played.index if c not in x.index or x.covered[c] < played[c] or (x.subs[c] and abs(x.starts[c] - 11 * x.covered[c]) > 6)]
        if bad: print("squad tables with a problem, kept the last good ones:", bad); q = pd.concat([q[~q.club.isin(bad)], old[old.club.isin(bad)]], ignore_index=True)
        assert len(bad) <= 6, "too many squad tables have a problem"
    remember(q)
    q["gone"] = q.gone.astype(bool); q = q.sort_values(["club", "key"], kind="stable", ignore_index=True); q.drop(columns="rate", errors="ignore").round(3).to_csv(keep, index=False); q["rate"] = rates(q, last, usual(last), SETTINGS["worth"], SETTINGS["last"]); return q

def poisson_loss(y, mu): mu = np.maximum(mu, 1e-6); return float((mu - y * np.log(mu)).sum())

if __name__ == "__main__":
    last, nov, now = tables("wikipedia_last", LAST), tables("wikipedia_nov", SEASON, CUT), tables("wikipedia", SEASON); typical = usual(last)
    print({k: round(v, 3) for k, v in typical.items()}, "last season's matches covered", last.groupby("club").covered.first().min(), "goals", last.goals.sum())
    left_out = [c for c, x in nov.groupby("club") if x.covered.iloc[0] < 8]; print("left out of the test, no November table:", left_out); nov, now = nov[~nov.club.isin(left_out)], now[~now.club.isin(left_out)]
    # Tuning: before a ball was kicked this season
    empty = nov.assign(goals=0, full=0.0); best = min(((poisson_loss(nov.goals, rates(empty, last, typical, w, l) * nov.full), w, l) for w in (2, 4, 6, 8, 12, 16, 24) for l in (.15, .25, .5, .75, 1))); print("chosen", best)
    # Test: goals from 8 November, given how much each player then played
    t = now.merge(nov[["club", "key", "goals", "full"]], on=["club", "key"], how="left", suffixes=("_end", "")).fillna({"goals": 0, "full": 0.0}); t["y"], t["played"] = t.goals_end - t.goals, (t.full_end - t.full); print("negative", t[(t.played < -.5) | (t.y < 0)][["club", "player", "full", "full_end", "y"]].to_string()); t = t[t.played > 0]
    mine = rates(t, last, typical, best[1], best[2]); out = {}
    for name, r in (("position only", t.position.map(typical)), ("his own goals only", (t.goals / t.full.where(t.full > 0)).fillna(0).clip(lower=.005)), ("mine", mine)): mu = r * t.played; out[name] = round(poisson_loss(t.y, mu) / t.y.sum(), 4); print(name, out[name], "goals expected", round(mu.sum(), 1), "real", t.y.sum())
    t["rate"] = mine; t["group"] = pd.cut(t.rate, [0, .05, .1, .2, .35, 2]); s = t.groupby("group", observed=True).agg(players=("y", "size"), played=("played", "sum"), real=("y", "sum"), said=("rate", lambda x: (x * t.loc[x.index, "played"]).sum())); print(s.round(1).to_string())
    print(t.sort_values("rate", ascending=False)[["player", "club", "rate", "played", "y"]].head(12).round(2).to_string())
    json.dump(dict(typical={k: round(v, 4) for k, v in typical.items()}, left_out=left_out, chosen=dict(worth=best[1], last=best[2]), losses=out, players=len(t), goals=int(t.y.sum()), groups=[dict(played=round(r.played, 1), said=round(r.said, 1), real=int(r.real)) for r in s.itertuples()]), open(OUT / "scorer_test.json", "w"), indent=1)
