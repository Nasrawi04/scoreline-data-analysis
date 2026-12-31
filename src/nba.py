"""The NBA side: new results, predictions saved before tip-off, a test on past seasons, and the website's data.
Data: balldontlie, with a free key in NBA_KEY (or data/raw/nba-key.txt). A saved prediction is never changed.
Run: python src/nba.py          the daily update
     python src/nba.py --past   past seasons, once (about 11 minutes, the free plan allows 5 requests a minute)
     python src/nba.py --test   how good is it, on games it hadn't seen
     python src/nba.py --site   only the website's data"""
import csv, datetime as dt, json, math, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "data/processed"; RAW = ROOT / "data/raw/nba"; SAVED = ROOT / "predictions/nba"
SEASON, PAST, TEAMS, TEST = OUT / "nba_season.json", OUT / "nba_past.csv", OUT / "nba_teams.csv", OUT / "nba_test.json"
# Chosen on 2023/24 and 2024/25: how fast ratings move, how much is kept over the summer, home advantage, and playing two nights in a row, in points
SPEED, KEEP, HOME, TIRED = .045, .5, 2., 2.
UTC = dt.timezone.utc

# ---- getting the games ----
def ask(path, **q):
    file = ROOT / "data/raw/nba-key.txt"; key = os.environ.get("NBA_KEY") or (file.read_text().strip() if file.exists() else "")
    if not key: raise RuntimeError("there is no NBA_KEY")
    for _ in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://api.balldontlie.io/v1/{path}?" + urllib.parse.urlencode(q), headers={"Authorization": key, "User-Agent": "Mozilla/5.0"}), timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429: raise RuntimeError(f"balldontlie answered {e.code}") from None
            time.sleep(25)
    raise RuntimeError("too many requests to balldontlie")

def games(**q):
    out, nxt = [], None
    while True:
        x = ask("games", per_page=100, **q, **({"cursor": nxt} if nxt else {})); out += [small(g) for g in x["data"]]; nxt = x["meta"].get("next_cursor")
        if not nxt: return out
        time.sleep(12.5)

def small(x):
    done = x["status_state"] == "final" and x["home_team_score"]
    return dict(id=x["id"], season=x["season"], date=x["date"], tip=x["datetime"], home=x["home_team"]["full_name"], away=x["visitor_team"]["full_name"], po=int(bool(x["postseason"])), cup=x.get("ist_stage"), score=[x["home_team_score"], x["visitor_team_score"]] if done else None)

def write(rows): SEASON.write_text("[\n" + ",\n".join(json.dumps(g, separators=(",", ":")) for g in sorted(rows, key=lambda g: (g["date"], g["tip"] or "", g["id"]))) + "\n]\n")

def refresh():
    """From the oldest game still without a score to a month ahead, so moved games and the playoffs are found too."""
    old = {g["id"]: g for g in json.loads(SEASON.read_text())}; today = dt.datetime.now(UTC).date(); season = max(g["season"] for g in old.values())
    if today.month in (10, 11) and season < today.year:
        new = games(**{"seasons[]": today.year})
        if len(new) > 1000 and any(g["score"] for g in new):   # the new season has started, so the old one joins the past
            add_past(list(old.values())); write(new); print("NBA: the new season is in"); return
    first = dt.date.fromisoformat(min([g["date"] for g in old.values() if not g["score"] and g["date"] <= str(today)], default=str(today))) - dt.timedelta(1)
    got = games(start_date=str(first), end_date=str(today + dt.timedelta(30))); fresh = sum(bool(g["score"]) and not (old.get(g["id"]) or {}).get("score") for g in got)
    old.update({g["id"]: g for g in got if g["season"] == season}); write(old.values()); print("NBA:", fresh, "new results")

def add_past(rows):
    names = {t["name"] for t in teams()}; have = [r for r in csv.reader(open(PAST))][1:] if PAST.exists() else []; done = {r[0] for r in have}
    new = [[g["season"], g["date"], g["home"], g["away"], *g["score"], g["po"]] for g in rows if g["score"] and g["home"] in names and g["away"] in names and str(g["season"]) not in done]
    with open(PAST, "w", newline="") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(["season", "date", "home", "away", "home_points", "away_points", "playoffs"]); w.writerows(sorted(have + [list(map(str, r)) for r in new], key=lambda r: (r[0], r[1])))

def teams(): return list(csv.DictReader(open(TEAMS)))

# ---- the model ----
def load():
    """Every game in order. An 'extra' game doesn't count in the table: the Cup final and the play-in."""
    out = [dict(season=int(r["season"]), date=dt.date.fromisoformat(r["date"]), home=r["home"], away=r["away"], score=[int(r["home_points"]), int(r["away_points"])], po=int(r["playoffs"])) for r in csv.DictReader(open(PAST))]; n = {}
    for g in json.loads(SEASON.read_text()):
        cup = (g["cup"] or "").lower(); extra = "champ" in cup or "final" in cup and "semi" not in cup and "quarter" not in cup
        if not g["po"] and not extra:
            extra = max(n.get(g["home"], 0), n.get(g["away"], 0)) >= 82
            for t in (g["home"], g["away"]): n[t] = n.get(t, 0) + 1
        out.append(g | dict(date=dt.date.fromisoformat(g["date"]), extra=int(extra)))
    return out

def rate(rows, speed=SPEED, keep=KEEP, home=HOME, tired=TIRED):
    """Points each team scores and allows against the average, moved a little after every game. Each game's 'x' uses only the games before it."""
    att, dfn, avg, year, last = {}, {}, 114., None, {}
    for g in rows:
        if g["season"] != year: year, last = g["season"], {}; att, dfn = ({t: v * keep for t, v in d.items()} for d in (att, dfn))
        h, a = g["home"], g["away"]; rest = [t in last and (g["date"] - last[t]).days == 1 for t in (h, a)]
        x = avg + home / 2 + att.get(h, 0) + dfn.get(a, 0) - tired * rest[0]; y = avg - home / 2 + att.get(a, 0) + dfn.get(h, 0) - tired * rest[1]
        g["x"], g["rest"] = [x, y], rest; last[h] = last[a] = g["date"]
        if not g["score"]: continue
        e, f = g["score"][0] - x, g["score"][1] - y
        for d, t, v in ((att, h, e), (dfn, a, e), (att, a, f), (dfn, h, f)): d[t] = d.get(t, 0) + speed * v
        avg += .005 * (e + f)
    return rows

def spread(rows):
    """How far real games land from the prediction: one team's points, the total, and the winning margin."""
    e = np.array([[g["score"][i] - g["x"][i] for i in (0, 1)] for g in rows]); return dict(team=round(float(e.std()), 2), total=round(float(e.sum(1).std()), 2), gap=round(float((e @ [1, -1]).std()), 2))

under = lambda z: .5 * (1 + math.erf(z / math.sqrt(2)))
chance = lambda x, sd: under((x[0] - x[1]) / sd["gap"])   # that the home team wins

def call(x):
    """The predicted score: expected points, rounded. Basketball has no draws."""
    s = [math.floor(v + .5) for v in x]
    if s[0] == s[1]: s[0 if x[0] >= x[1] else 1] += 1
    return s

# ---- saving, testing and the website ----
def tip(g): return dt.datetime.fromisoformat(g["tip"].replace("Z", "+00:00")) if g["tip"] else dt.datetime.combine(g["date"], dt.time(17), UTC)

def predict(rows, sd, now=None):
    """Saves the coming game day. It waits for the last results, unless the first game is less than nine hours away."""
    now = now or dt.datetime.now(UTC); cur = [g for g in rows if "id" in g]
    for day in sorted({g["date"] for g in cur if not g["score"] and now < tip(g) < now + dt.timedelta(hours=26)})[:1]:
        file = SAVED / f"{day}.json"; todo = [g for g in cur if g["date"] == day and not g["score"] and tip(g) > now]; wait = [g for g in cur if not g["score"] and g["date"] < day and tip(g) > now - dt.timedelta(days=2)]
        if file.exists(): print(day, "already saved, left alone"); continue
        if wait and min(map(tip, todo)) - now > dt.timedelta(hours=9): print(day, "waiting for", len(wait), "results first"); continue
        SAVED.mkdir(parents=True, exist_ok=True); last = max(g["date"] for g in cur if g["score"])
        out = [dict(id=g["id"], tip=g["tip"], home=g["home"], away=g["away"], home_win=round(chance(g["x"], sd), 3), expected_points=[round(v, 1) for v in g["x"]], predicted_score="-".join(map(str, call(g["x"])))) for g in todo]
        file.write_text(json.dumps(dict(made=now.isoformat(timespec="seconds"), data_to=str(last), games=out), indent=1)); print(day, len(out), "NBA predictions saved")

def test(rows):
    """Two seasons the settings never saw, 2022/23 left out while the ratings settle. Each game is predicted from earlier games only."""
    rate(rows); fit = spread([g for g in rows if g["season"] in (2023, 2024)]); new = [g for g in rows if g["season"] in (2025, 2026) and g["score"]]
    p = np.array([chance(g["x"], fit) for g in new]); won = np.array([g["score"][0] > g["score"][1] for g in new]); sure, ok = np.maximum(p, 1 - p), (p > .5) == won; bins = []
    for lo in (.5, .6, .7, .8):
        k = (sure >= lo) & (sure < lo + (.1 if lo < .8 else .3)); bins.append([round(float(sure[k].mean()), 4), round(float(ok[k].mean()), 4), int(k.sum())])
    share = won.mean(); loss = lambda q: float(-np.mean(np.where(won, np.log(q), np.log(1 - q))))
    r = dict(games=len(new), to=str(max(g["date"] for g in new)), right=round(float(ok.mean()), 4), home=round(float(share), 4), log_loss=round(loss(p), 4), base_loss=round(loss(np.full(len(p), np.mean([g["score"][0] > g["score"][1] for g in rows if g["season"] in (2023, 2024)]))), 4),
             off=round(float(np.mean([abs(g["score"][i] - g["x"][i]) for g in new for i in (0, 1)])), 2), total_off=round(float(np.mean([abs(sum(g["score"]) - sum(g["x"])) for g in new])), 2), bins=bins)
    TEST.write_text(json.dumps(r, indent=1)); print(r)

def site(rows, sd):
    T = teams(); at = {t["name"]: i for i, t in enumerate(T)}; cur = [g for g in rows if "id" in g]; saved = {}
    for f in sorted(SAVED.glob("*.json")):
        s = json.loads(f.read_text())
        for m in s["games"]: saved[m["id"], f.stem] = dict(made=s["made"], p=m["home_win"], x=m["expected_points"], c=[int(v) for v in m["predicted_score"].split("-")])
    G = [dict(id=g["id"], d=str(g["date"]), t=g["tip"], h=at[g["home"]], a=at[g["away"]], x=[round(v, 1) for v in g["x"]], p=round(chance(g["x"], sd), 3), **({"s": g["score"]} if g["score"] else {}), **({"b": [int(v) for v in g["rest"]]} if any(g["rest"]) else {}), **({"e": 1} if g["extra"] else {}), **({"po": 1} if g["po"] else {}), **({"saved": saved[g["id"], str(g["date"])]} if (g["id"], str(g["date"])) in saved else {})) for g in cur if g["home"] in at and g["away"] in at]
    y = max(g["season"] for g in cur); out = dict(season=f"{y}/{y - 1999}", data_to=max(g["d"] for g in G if "s" in g), spread=sd, teams=T, games=G, test=json.loads(TEST.read_text())); f = ROOT / "site/data/nba.json"
    f.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"))); print("nba.json", f.stat().st_size // 1024, "KB,", len(G), "games,", sum("s" in g for g in G), "played,", sum("saved" in g for g in G), "saved predictions")

if __name__ == "__main__":
    if "--past" in sys.argv:
        RAW.mkdir(parents=True, exist_ok=True); rows = []
        for y in range(2022, max(g["season"] for g in json.loads(SEASON.read_text()))):
            f = RAW / f"season-{y}.json"
            if not f.exists(): f.write_text(json.dumps(games(**{"seasons[]": y}))); time.sleep(12.5)
            rows += [g if "home" in g else small(g) for g in json.loads(f.read_text())]
        PAST.unlink(missing_ok=True); add_past(rows); sys.exit()
    if "--test" in sys.argv: test(load()); sys.exit()
    if "--site" not in sys.argv: refresh()
    rows = rate(load()); sd = spread([g for g in rows if g["season"] >= 2023 and "id" not in g])
    if "--site" not in sys.argv: predict(rows, sd)
    site(rows, sd)
