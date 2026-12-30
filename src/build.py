"""Raw files to clean tables, with checks. Run: python src/build.py"""
import datetime as dt, re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data/raw", ROOT / "data/processed"
SEASON = "2026-27"
MONTH = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
DAY = re.compile(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})[ /](\d+)(?:\s+(\d{4}))?\s*$")
TIME = r"^\s+(?:\d{1,2}[:.]\d\d\s+)?"
WITH_V = re.compile(TIME + r"(\S.*?)\s+v\s+(\S.*?)(?:\s{2,}(\d+)-(\d+).*)?\s*$")
NO_V = re.compile(TIME + r"(\S.*?)\s{2,}(\d+)-(\d+)\s*(?:\([^)]*\))?\s+(\S.*?)\s*$")
SAME = {"Bradford": "Bradford City", "Coventry": "Coventry City", "Derby": "Derby County", "Leeds": "Leeds United", "Leicester": "Leicester City", "Newcastle Utd": "Newcastle United", "Newcastle": "Newcastle United",
        "Sheffield Wed": "Sheffield Wednesday", "Tottenham": "Tottenham Hotspur", "West Ham": "West Ham United", "Ipswich": "Ipswich Town", "Hull": "Hull City", "Brighton": "Brighton & Hove Albion"}

def club(name):
    name = re.sub(r"^AFC | (A?\.?F\.?C\.?)$", "", name.strip()).strip()
    return SAME.get(name, name)

def half(line, match):
    """Goals at half-time. openfootball leaves it out when the match ended 0-0."""
    if m := re.search(r"\d-\d+ \((\d+)-(\d+)", line): return m[1], m[2]
    return ("0", "0") if match[5] == match[6] == "0" else (None, None)

def half_from_goals(rows, home):
    """The same, from goal minutes. '45+2' is the first half and '46' the second."""
    first = [r[3] for r in rows if int(re.match(r"\d+", r[-2])[0]) <= 45]
    return first.count(home), len(first) - first.count(home)

def openfootball():
    matches, goals = [], []
    for path in sorted((RAW / "openfootball").glob("*.txt")):
        season, tier = path.stem.split("_"); year, day, last, league = int(season[:4]), None, None, True
        lines = iter(path.read_text().splitlines())
        for line in lines:
            if re.match(r"^\s*[▪»]", line): league = not re.search(r"play-?off|final", line, re.I); last = None
            elif line.lstrip().startswith("(") and last and "'" in line:
                text = line.strip()
                while text.count("(") > text.count(")"): text += " " + next(lines).strip()
                goals += scorers(last, text[1:-1])
            elif m := DAY.match(line):
                month = MONTH[m[1]]; y = int(m[3]) if m[3] else year + (month < 7 or (season == "2019-20" and month == 7)); day = dt.date(y, month, int(m[2]))
            elif not league: last = None
            elif m := WITH_V.match(line): last = (season, int(tier), day, club(m[1]), club(m[2]), m[3], m[4]); matches.append(last + half(line, last))
            elif m := NO_V.match(line): last = (season, int(tier), day, club(m[1]), club(m[4]), m[2], m[3]); matches.append(last + half(line, last))
    d = pd.DataFrame(matches, columns=["season", "tier", "match_date", "home", "away", "home_goals", "away_goals", "home_half", "away_half"])
    return d, goals

def scorers(match, text):
    """'Mo SALAH 10', 90+4'(p); Cody GAKPO 5'' into one row per goal. The home side comes first."""
    season, _, _, home, away, hg, ag = match; rows = []
    halves = text.split(";") if ";" in text else ([text, ""] if int(hg) else ["", text])
    for side, half in zip((home, away), halves):
        name = None
        for part in half.split(","):
            m = re.match(r"\s*(.*?)\s*(\d+(?:\+\d+)?)'\s*(?:\((\w+)\))?\s*$", part)
            if not m: assert not part.strip(), (match, part); continue
            name = m[1] or name; rows.append((season, home, away, side, name, m[2], {"p": "penalty", "og": "own goal"}.get(m[3], "")))
    return rows

def plain(text):
    text = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", text, flags=re.S)
    return re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text).strip()

def when(text):
    if m := re.search(r"(\d{4})\|(\d+)\|(\d+)", text): return dt.date(*map(int, m.groups()))
    if m := re.search(r"(\d+) ([A-Z][a-z]{2})[a-z]* (\d{4})", text): return dt.date(int(m[3]), MONTH[m[2]], int(m[1]))
    m = re.search(r"([A-Z][a-z]{2})[a-z]* (\d+), (\d{4})", text); return dt.date(int(m[3]), MONTH[m[1]], int(m[2]))

def read_club(path, pages):
    found = []
    s = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", path.read_text(), flags=re.S); part = re.search(r"\n==+ *Premier League *==+\n(.*?)(?=\n===? *[^=\n]*(?:Cup|Champions League|Europa|Conference|tatistics)[^=\n]*===?\n)", s, re.S)[1]
    for box in re.split(r"\{\{\s*[Ff]ootball ?box", part)[1:]:
        f = {m[1].strip(): m[2] for m in re.finditer(r"\n?\s*\|\s*(date|team1|team2|score|goals1|goals2)\s*=(.*?)(?=\n\s*\|\s*\w+\s*=|\n\}\}|\Z)", box, re.S)}
        score = re.search(r"(\d+)\s*[–-]\s*(\d+)", plain(f.get("score", "")))
        if not score: continue
        home, away = club(plain(f["team1"])), club(plain(f["team2"])); day = when(plain(f["date"]))
        rows = []
        for side, key in ((home, "goals1"), (away, "goals2")):
            for line in f.get(key, "").split("*"):
                for kind, body in re.findall(r"\{\{\s*([Gg]oal|[Oo]g)\s*\|([^}]*)\}\}", line):
                    bits = [b.strip() for b in body.split("|")]
                    who = plain(re.search(r"\[\[([^|\]]*)", line)[1] if "[[" in line else line.split("{{")[0]); shown = plain(line.split("{{")[0])
                    for i, b in enumerate(bits):
                        if re.match(r"\d", b):
                            note = bits[i + 1].lower() if i + 1 < len(bits) else ""
                            rows.append((SEASON, home, away, side, who, shown, b, "own goal" if kind.lower() == "og" or note.startswith("o") else "penalty" if note.startswith("p") else ""))
        found.append(((home, away), (path.stem, day, int(score[1]), int(score[2]), rows)))
    for k, x in found: pages.setdefault(k, []).append(x)

def wikipedia():
    """Every league match this season is on two club pages. Reads both."""
    pages = {}
    for path in sorted((RAW / "wikipedia").glob("[A-Z][A-Z][A-Z].txt")):
        try: read_club(path, pages)
        except Exception as e: print("could not read the matches on", path.name, repr(e)[:80])   # the other club's page has them too
    return pages

def league_grid():
    s = (RAW / "wikipedia/league.txt").read_text(); names = {c: club(n) for c, n in re.findall(r"\|name_([A-Z]{3})\s*=\s*\[\[([^|\]]+)", s)}; grid = {}
    for h, a, v in re.findall(r"\|match_([A-Z]{3})_([A-Z]{3})\s*=(.*)", s):
        if m := re.search(r"(\d+)[–-](\d+)(?:\]\])?\s*(?:<|$)", v.strip()): grid[names[h], names[a]] = (int(m[1]), int(m[2]))
    return grid

def top_scorers():
    """Wikipedia's own top scorers list, used only to check my count."""
    s = (RAW / "wikipedia/league.txt").read_text(); part = s[s.index("===Top scorers==="):s.index("====Hat-tricks====")]; out, goals = {}, None
    for row in part.split("|-")[2:]:
        who = re.search(r"\}\}\s*\[\[([^|\]]*)", row); n = re.findall(r"^\|(?: rowspan=\"\d+\" \|)? ?(\d+)\s*(?:\|\}.*)?$", row, re.M)
        if n: goals = int(n[-1])
        if who: out[who[1]] = goals
    return out

def now_at(d, k): return d.index[(d.season == SEASON) & (d.tier == 1) & (d.home == k[0]) & (d.away == k[1])][0]

if __name__ == "__main__":
    d, goals = openfootball(); pages, grid = wikipedia(), league_grid()
    for c in ("home_goals", "away_goals", "home_half", "away_half"): d[c] = pd.to_numeric(d[c]).astype("Int64")

    # ---- past seasons: every match is there ----
    old = d[d.season < SEASON]; n = old.groupby(["season", "tier"]).agg(size=("home", "size"), clubs=("home", "nunique"), played=("home_goals", "count")).reset_index()
    assert ((n["size"] == n.tier.map({1: 380, 2: 552})) & (n.played == n["size"]) & (n.clubs == n.tier.map({1: 20, 2: 24}))).all(), n
    assert not d.duplicated(["season", "tier", "home", "away"]).any()

    halves = {}
    for g in goals: halves.setdefault(g[:3], []).append(g)
    for r in old[(old.season == "2025-26") & (old.tier == 1)].itertuples():
        assert (r.home_half, r.away_half) == half_from_goals(halves.get((r.season, r.home, r.away), []), r.home), r
    assert ((d.home_half <= d.home_goals) & (d.away_half <= d.away_goals)).dropna().all() and d[d.home_goals.notna() & (d.tier == 1)].home_half.isna().sum() <= 5

    # ---- this season: both sources and all club pages agree ----
    # A match counts once its sources give one score and every goal has a scorer. Until then it waits for the next run.
    # If a page breaks later, the match keeps what was saved before.
    now = d[(d.season == SEASON) & (d.tier == 1)].set_index(["home", "away"]); assert len(now) == 380
    saved, saved_goals = {}, {}
    if (OUT / "matches.csv").exists():
        x = pd.read_csv(OUT / "matches.csv"); x = x[(x.season == SEASON) & (x.tier == 1) & x.home_goals.notna()]; saved = {(r.home, r.away): [dt.date.fromisoformat(r.match_date[:10]), *(int(v) for v in (r.home_goals, r.away_goals, r.home_half, r.away_half))] for r in x.itertuples()}
        x = pd.read_csv(OUT / "goals.csv", keep_default_na=False)
        for r in x[x.season == SEASON].itertuples(index=False): saved_goals.setdefault((r.home, r.away), []).append(tuple(r))
    waiting, kept = [], []
    for k in sorted((set(pages) | set(grid) | set(saved)) & set(now.index)):
        v = pages.get(k, []); r = now.loc[k]; full = [x for x in v if len(x[4]) == x[2] + x[3]]; scores = [x[2:4] for x in v] + ([grid[k]] if k in grid else []) + ([] if pd.isna(r.home_goals) else [(int(r.home_goals), int(r.away_goals))]); row = None
        if full and len(scores) > 1 and len(set(scores)) == 1:
            days = [x[1] for x in v]; day = r.match_date if len(set(days)) > 1 and r.match_date in days else days[0]; at_half = half_from_goals(full[0][4], k[0])
            if len(set(days)) > 1: print("two dates given for", k, sorted(set(days)), "- used", day)
            if pd.isna(r.home_half) or (r.home_half, r.away_half) == at_half: row, mine = [day, *scores[0], *at_half], [(s, h, a, side, who, minute, kind) for s, h, a, side, who, _, minute, kind in full[0][4]]
        if row is None:
            if k not in saved: waiting.append(k); d.loc[now_at(d, k), ["home_goals", "away_goals", "home_half", "away_half"]] = pd.NA; continue
            row, mine = saved[k], saved_goals.get(k, []); kept.append(k)
        d.loc[now_at(d, k), ["match_date", "home_goals", "away_goals", "home_half", "away_half"]] = row; goals += mine
    if waiting: print("waiting for complete details:", waiting)
    if kept: print("sources disagree now, kept what was saved:", kept)
    assert len(waiting) <= 12 and len(kept) <= 40, "too many matches have a problem: look at the sources"
    g = pd.DataFrame(goals, columns=["season", "home", "away", "side", "player", "minute", "kind"])
    mine = g[(g.season == SEASON) & (g.kind != "own goal")].player.value_counts()
    wrong = {k: (n, int(mine.get(k, 0))) for k, n in top_scorers().items() if mine.get(k, 0) != n}
    if wrong: print("top scorers that differ (Wikipedia, mine):", wrong)
    assert len(wrong) <= len(top_scorers()) / 2, "my goal count is far from Wikipedia's"   # the list there can be a match behind

    OUT.mkdir(parents=True, exist_ok=True)
    d["match_date"] = pd.to_datetime(d.match_date); d = d.sort_values(["match_date", "tier", "home"], kind="stable")
    d.to_csv(OUT / "matches.csv", index=False); g.to_csv(OUT / "goals.csv", index=False)
    pl = d[(d.tier == 1) & d.home_goals.notna()]
    print(f"{len(d):,} matches, {d.home_goals.notna().sum():,} played. Premier League: {len(pl):,}, latest {pl.match_date.max():%d %B %Y}. {len(g):,} goals with a scorer")
