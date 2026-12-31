"""Predicts every match on the days given and saves them before kick-off, with the time. A saved prediction is never changed.
Run: python src/predict.py 2027-01-01 2027-01-03 (first and last day)"""
import datetime as dt, json, sys
from evaluate import RHO, all_chances
from model import *
from scorers import squads_now

def first_half_share(d):
    old = d[(d.tier == 1) & (d.season < d.season.max()) & (d.season >= "2019-20") & d.home_half.notna()]; return float((old.home_half + old.away_half).sum() / (old.home_goals + old.away_goals).sum())

def usual_goals(r, d):
    """What each club would be expected to score on average against this season's other 19."""
    clubs = sorted(set(d.home[(d.season == d.season.max()) & (d.tier == 1)])); return {c: float(np.mean([r.expected(c, o)[0] for o in clubs if o != c] + [r.expected(o, c)[1] for o in clubs if o != c])) for c in clubs}

def main(first, last):
    d = load(); q = squads_now(); share = first_half_share(d); now = dt.datetime.now(dt.timezone.utc)
    for day in pd.date_range(first, last):
        t = d[(d.tier == 1) & (d.match_date == day) & d.home_goals.isna()]; file = ROOT / f"predictions/{day:%Y-%m-%d}.json"
        if t.empty or file.exists(): print(day.date(), "no matches left to predict" if t.empty else "already saved, left alone"); continue
        if now >= dt.datetime(day.year, day.month, day.day, 11, tzinfo=dt.timezone.utc): print(day.date(), "too late: the first match could have started"); continue
        r = Ratings(d, (day - pd.Timestamp("2000-01-01")).days, **SETTINGS); usual = usual_goals(r, d); out = []
        for m in t.itertuples():
            xh, xa = r.expected(m.home, m.away); p, g = all_chances([xh], [xa], share); order = np.argsort(-g[0].ravel())[:6]; f = lambda v: [round(float(x), 3) for x in np.atleast_1d(v[0])]
            men = {c: [[x.player, round(1 - float(np.exp(-x.rate * .9 * e / usual[c])), 3)] for x in q[(q.club == c) & ~q.gone & (q.starts >= q.covered * .3)].sort_values("rate", ascending=False).head(8).itertuples()] for c, e in ((m.home, xh), (m.away, xa))}
            out.append(dict(home=m.home, away=m.away, expected_goals=[round(float(xh), 2), round(float(xa), 2)], predicted_score="-".join(str(int(v[0])) for v in shown(xh, xa, g)), likely_scores=[[f"{i // 11}-{i % 11}", round(float(g[0].ravel()[i]), 3)] for i in order], **{k: f(v) for k, v in p.items()}, scorers_if_they_start=men))
        file.parent.mkdir(exist_ok=True); file.write_text(json.dumps(dict(made=now.isoformat(timespec="seconds"), data_to=str(d[(d.tier == 1) & d.home_goals.notna()].match_date.max().date()), first_half_share=round(share, 3), matches=out), indent=1, ensure_ascii=False))
        for x in out: print(day.date(), x["home"], x["away"], x["expected_goals"], x["result"], x["likely_scores"][:2])

if __name__ == "__main__": main(sys.argv[1], sys.argv[-1])
