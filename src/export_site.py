"""Everything the website needs, in one small file. Only averages and ratings: the page does the prediction maths itself."""
import datetime as dt, glob, json, re
from evaluate import RHO
from model import *
from predict import first_half_share, usual_goals
from scorers import squads_now

SHORT = {"Brighton & Hove Albion": "Brighton", "Manchester City": "Man City", "Manchester United": "Man United", "Newcastle United": "Newcastle", "Nottingham Forest": "Forest", "Tottenham Hotspur": "Spurs",
         "Leeds United": "Leeds", "Coventry City": "Coventry", "Hull City": "Hull", "Ipswich Town": "Ipswich", "Crystal Palace": "Palace", "Aston Villa": "Villa"}
CODE = {"Aston Villa": "AVL", "Bournemouth": "BOU", "Brighton & Hove Albion": "BHA", "Crystal Palace": "CRY", "Manchester City": "MCI", "Manchester United": "MUN", "Nottingham Forest": "NFO"}

def record(t, name):
    H = (t.home == name).to_numpy(); f, a, f1, a1 = (np.where(H, t[x], t[y]).astype(int) for x, y in (("home_goals", "away_goals"), ("away_goals", "home_goals"), ("home_half", "away_half"), ("away_half", "home_half")))
    part = lambda m: [int(m.sum()), int((f > a)[m].sum()), int((f == a)[m].sum()), int((f < a)[m].sum()), int(f[m].sum()), int(a[m].sum())]; opp = np.where(H, t.away, t.home)
    return dict(all=part(H | True), home=part(H), away=part(~H), first=[int(f1.sum()), int(a1.sum())], first_result=[int((f1 > a1).sum()), int((f1 == a1).sum()), int((f1 < a1).sum())], clean=int((a == 0).sum()), blank=int((f == 0).sum()), both=int(((f > 0) & (a > 0)).sum()), over25=int((f + a > 2).sum()),
                last=[[str(x.match_date.date()), o, int(h), int(p), int(q)] for x, o, h, p, q in zip(t.itertuples(), opp, H, f, a)][-6:])

def past_predictions(d):
    """What was said before kick-off next to what happened."""
    out = []
    for p in sorted(glob.glob(str(ROOT / "predictions/*.json"))):
        s = json.load(open(p)); day = pd.Timestamp(Path(p).stem)
        for m in s["matches"]:
            r = d[(d.season == d.season.max()) & (d.tier == 1) & (d.home == m["home"]) & (d.away == m["away"])].iloc[0]; done = pd.notna(r.home_goals)
            if r.match_date != day: continue   # moved to another day, where it gets a new prediction
            out.append(dict(date=str(day.date()), made=s["made"], home=m["home"], away=m["away"], chance=m["result"], goals=m["expected_goals"], score=m["likely_scores"][0], **({"call": m["predicted_score"]} if "predicted_score" in m else {}), real=[int(r.home_goals), int(r.away_goals)] if done else None))
    return out

if __name__ == "__main__":
    d = load(); now = d[(d.season == d.season.max()) & (d.tier == 1)].sort_values("match_date"); done = now[now.home_goals.notna()]; clubs = sorted(set(now.home)); today = max(pd.Timestamp(dt.date.today()), done.match_date.max()); day = (today - pd.Timestamp("2000-01-01")).days
    r = Ratings(d, day, **SETTINGS); usual, q = usual_goals(r, d), squads_now(); g = pd.read_csv(OUT / "goals.csv"); g = g[g.season == d.season.max()].copy(); minute = g.minute.astype(str).str.extract(r"(\d+)")[0].astype(int); g["part"] = ((minute - 1) // 15).clip(0, 5); at = {c: i for i, c in enumerate(clubs)}; rows = []
    lines = json.load(open(OUT / "lineups.json")) if (OUT / "lineups.json").exists() else {}   # who started each club's latest match
    for c in clubs:
        t = done[(done.home == c) | (done.away == c)]; x = record(t, c); a, b = r.club(c); mine = g[(g.home == c) | (g.away == c)]; x["last"] = [[l[0], at[l[1]], *l[2:]] for l in x["last"]]
        squad = q[(q.club == c) & ~q.gone & (q.full > 0) & (q.position != "GK")].sort_values("rate", ascending=False)
        rows.append(dict(name=c, short=SHORT.get(c, c), code=CODE.get(c, re.sub(r"[^A-Z]", "", c.upper())[:3]), attack=round(float(a), 5), defence=round(float(b), 5), usual=round(usual[c], 4), **x, scored_at=[int(((mine.side == c) & (mine.part == k)).sum()) for k in range(6)], conceded_at=[int(((mine.side != c) & (mine.part == k)).sum()) for k in range(6)],
                         squad=[[p.player, p.position, round(p.rate, 3), int(p.goals), int(p.starts), int(p.subs)] for p in squad.itertuples()], total=bool(q[q.club == c].subs.sum() == 0), keeper=q[(q.club == c) & (q.position == "GK")].sort_values("starts").player.iloc[-1], **({"lineup": {k: lines[c][k] for k in ("n", "gk", "ten")}} if "ten" in lines.get(c, {}) else {}), covered=int(q[q.club == c].covered.iloc[0])))
    top = sorted(range(20), key=lambda i: (-(rows[i]["all"][1] * 3 + rows[i]["all"][2]), rows[i]["all"][5] - rows[i]["all"][4], -rows[i]["all"][4])); [rows[i].update(place=k + 1) for k, i in enumerate(top)]
    met = {}; old = d[(d.tier == 1) & d.home_goals.notna() & d.home.isin(clubs) & d.away.isin(clubs)].sort_values("match_date")
    for m in old.itertuples(): met.setdefault("-".join(map(str, sorted((at[m.home], at[m.away])))), []).append([str(m.match_date.date()), at[m.home], int(m.home_goals), int(m.away_goals)])
    goals = {}; [goals.setdefault((x.home, x.away), []).append([int(x.side == x.away), x.player, str(x.minute), x.kind]) for x in pd.read_csv(OUT / "goals.csv", keep_default_na=False).query("season == @d.season.max()").itertuples()]
    matches = [dict(d=str(m.match_date.date()), h=at[m.home], a=at[m.away], **(dict(s=[int(m.home_goals), int(m.away_goals)], half=[int(m.home_half), int(m.away_half)], goals=goals.get((m.home, m.away), [])) if pd.notna(m.home_goals) else {})) for m in now.sort_values(["match_date", "home"]).itertuples()]
    test = json.load(open(OUT / "versions.json")); w = walk = pd.read_csv(OUT / "test_calibration.csv"); s = json.load(open(OUT / "scorer_test.json"))
    site = dict(updated=str(dt.date.today()), data_to=str(done.match_date.max().date()), share=first_half_share(d), rho=RHO, base=[float(r.b[0]), float(r.b[1])], clubs=rows, average=dict(goals=round(float((done.home_goals + done.away_goals).mean()), 3), home=round(float(done.home_goals.mean()), 3), away=round(float(done.away_goals.mean()), 3), matches=len(done)),
                next=[[str(m.match_date.date()), at[m.home], at[m.away]] for m in now[now.home_goals.isna() & (now.match_date >= today)].itertuples()], met={k: [len(v), sum((x[2] > x[3]) if x[1] == int(k.split("-")[0]) else (x[3] > x[2]) for x in v), sum(x[2] == x[3] for x in v), v[-5:]] for k, v in met.items()},
                test=dict(**test, calibration=w.round(4).to_numpy().tolist(), scorers=s), record=past_predictions(d), matches=matches, first_goal=json.load(open(OUT / "first_goal_test.json")))
    json.dump(site, open(ROOT / "site/data/site.json", "w"), ensure_ascii=False, separators=(",", ":")); print(len(clubs), "clubs", len(site["next"]), "fixtures", (ROOT / "site/data/site.json").stat().st_size // 1024, "KB", [rows[i]["short"] for i in top])
    check = [[a, b, *map(float, r.expected(clubs[a], clubs[b]))] for a in range(20) for b in range(20) if a != b]; from evaluate import all_chances
    p, G = all_chances([c[2] for c in check], [c[3] for c in check], site["share"]); u, v = shown([c[2] for c in check], [c[3] for c in check], G); json.dump([dict(h=c[0], a=c[1], x=c[2:], call=[int(u[i]), int(v[i])], **{k: np.round(np.atleast_1d(v[i]), 6).tolist() for k, v in p.items()}) for i, c in enumerate(check)], open(OUT / "check.json", "w"))
