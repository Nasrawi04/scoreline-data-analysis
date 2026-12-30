"""Who started each club's latest league match. Wikipedia counts starts, so when a club plays, the eleven whose count goes up by one are the ones who started.
The daily update compares today's table with yesterday's. Run on its own (python src/lineups.py), it fills gaps from the pages' history."""
import json, re, tempfile, time, urllib.parse
from pathlib import Path
import pandas as pd
from build import OUT, RAW, SEASON, club

FILE = OUT / "lineups.json"

def started(old, new):
    """The eleven, or None unless the two tables are exactly one match apart and add up."""
    if new.starts.sum() % 11 or new.starts.sum() - old.starts.sum() != 11 or new.subs.sum() == 0: return None   # Manchester City give one total for starts and substitutes
    up = new.key.map(new.drop_duplicates("key").set_index("key").starts) - new.key.map(old.drop_duplicates("key").set_index("key").starts).fillna(0); x = new[up == 1]
    return dict(gk=x[x.position == "GK"].player.iloc[0], ten=x[x.position != "GK"].player.tolist()) if up.isin([0, 1]).all() and len(x) == 11 and (x.position == "GK").sum() == 1 else None

def remember(new):
    """Called by the daily update. A table that doesn't add up is half edited, so it waits for the next one. `starts` is the last table that did."""
    have = json.load(open(FILE)) if FILE.exists() else {}
    for c, x in new.groupby("club"):
        n = round(x.starts.sum() / 11); was = have.get(c, {})
        if x.starts.sum() % 11 or was.get("n") == n and "starts" in was: continue
        e = started(pd.DataFrame(was["starts"].items(), columns=["key", "starts"]), x) if "starts" in was else None
        if not e and was.get("n") == n and "ten" in was: e = dict(gk=was["gk"], ten=was["ten"])
        have[c] = dict(n=n, **(e or {}), starts=x.drop_duplicates("key").set_index("key").starts.astype(int).to_dict())   # no eleven: more than one match has passed
    json.dump(have, open(FILE, "w"), ensure_ascii=False, separators=(",", ":")); return have

if __name__ == "__main__":
    from fetch import get
    from squads import key, read
    q = pd.read_csv(OUT / "squads.csv"); have = json.load(open(FILE)) if FILE.exists() else {}; league = (RAW / "wikipedia/league.txt").read_text()
    for code, name in dict(re.findall(r"\|name_([A-Z]{3})\s*=\s*\[\[([^|\]]+)", league)).items():
        c = club(name); now = q[q.club == c]; n = round(now.starts.sum() / 11)
        if have.get(c, {}).get("n") == n and "ten" in have[c] or now.subs.sum() == 0: continue
        title = f"{SEASON.replace('-', '–')} {name} season"; time.sleep(1); why = "no older table one match behind"
        a = dict(action="query", prop="revisions", titles=title, rvprop="content|timestamp", rvslots="main", rvlimit=40, format="json", formatversion=2, redirects=1)
        for r in json.loads(get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(a)))["query"]["pages"][0].get("revisions", []):
            f = Path(tempfile.gettempdir()) / "scoreline-page.txt"; f.write_text(r["slots"]["main"]["content"])
            try: o = read(f)
            except Exception: continue
            o["key"] = o.player.map(key)
            if o.starts.sum() == 11 * (n - 1):
                e = started(o, now)
                if e: have[c] = dict(n=n, **e); why = "found, from " + r["timestamp"][:10]; break
                why = "tables don't compare cleanly"
        print(f"{c:26} match {n}: {why}", flush=True)
    json.dump(have, open(FILE, "w"), ensure_ascii=False, separators=(",", ":")); remember(q)
