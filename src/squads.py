"""Starts and substitute appearances in the league for every player, from the 20 club pages. Each club writes its table differently."""
import re, unicodedata
import pandas as pd
from build import OUT, RAW, SEASON, club

POS = {"goalkeeper": "GK", "defender": "DF", "midfielder": "MF", "forward": "FW", "GK": "GK", "DF": "DF", "MF": "MF", "FW": "FW"}
APPS = re.compile(r"^'*(\d+)\s*(?:\+\s*(\d+)|\((\d+)\))?'*$")
GONE = re.compile(r"depart|left|out on loan|transferred|sold", re.I)

def person(text):
    if m := re.search(r"\{\{sort ?name\|([^|}]*)\|([^|}]*)", text, re.I): return f"{m[1].strip()} {m[2].strip()}".strip()
    if m := re.search(r"\[\[(?!File|Image)([^|\]]+)(?:\|([^\]]*))?\]\]", text): return (m[2] or m[1]).strip()

def key(name):
    """The same player is spelled differently in different places."""
    for a, b in (("ø", "o"), ("Ø", "O"), ("ß", "ss"), ("đ", "d"), ("Đ", "D"), ("ı", "i"), ("ł", "l"), ("æ", "ae")): name = name.replace(a, b)
    name = re.sub(r"\(.*?\)", "", name); k = re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()); return {"estevaowillian": "estevao"}.get(k, k)

def read(path):
    s = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", path.read_text().replace("sortname||", "sortname| |"), flags=re.S)
    blank = "{{emoji|1F455}}" in s   # Manchester City leave a cell empty for 0, and give one total for starts and substitutes
    part = s[re.search(r"\n==+ *(?:Squad )?(?:Statistics|Appearances)", s, re.I).start():]; rows, gone = [], False
    for row in re.split(r"\n\|-[^\n]*|(?=\{\{ *(?:efs|extended football squad) player)|(?=\n!|\n\| *colspan)", part, flags=re.I):
        if rows and re.search(r"\n==", row): stop = row.index("\n=="); row = row[:stop]; last = True
        else: last = False
        if m := re.match(r"\{\{ *(?:efs|extended football squad) player(.*)", row, re.S | re.I):
            body = m[1]; pos = re.search(r"\|\s*pos\s*=\s*(\w+)", body); name = person(body) or re.search(r"name\s*=\s*'*([^|\n']+)", body)[1].strip()
            cells = [c.strip().strip("}") for c in re.sub(r"\[\[.*?\]\]", "", body).split("|") if "=" not in c]; apps = next((APPS.match(c) for c in cells if APPS.match(c)), None); pos = POS.get(pos[1]) if pos else None
        else:
            if "colspan" in row or row.startswith("\n!"):
                if rows and GONE.search(row): gone = True
            pos = name = apps = None
            for i, c in enumerate(re.split(r"\n?\|\||\n\|", row)):
                p = re.search(r"\b(GK|DF|MF|FW)\b", re.sub(r"\[\[File.*?\]\]", "", c)) or re.search(r"\((?:association football)\).*|\b(Goalkeeper|Defender|Midfielder|Forward)\b", c)
                bare = re.sub(r"^\s*(?:[\w-]+\s*=\s*(?:\"[^\"]*\"|\w+)\s*;?\s*)+\|", "", c).strip()
                if not pos and p: pos = POS.get(re.search(r"GK|DF|MF|FW", c)[0] if re.search(r"GK|DF|MF|FW", c) else re.search(r"goalkeeper|defender|midfielder|forward", c, re.I)[0].lower()); continue
                if not name and person(c): name = person(c); continue
                if pos and name and (blank or APPS.match(bare)): apps = APPS.match(bare or "0"); break
        if pos and name and apps: rows.append((name, pos, int(apps[1]), int(apps[2] or apps[3] or 0), gone))
        if last: break
    return pd.DataFrame(rows, columns=["player", "position", "starts", "subs", "gone"]).drop_duplicates(["player"])

def all_squads(folder=RAW / "wikipedia"):
    league = (folder / "league.txt").read_text(); out = []
    for code, name in dict(re.findall(r"\|name_([A-Z]{3})\s*=\s*\[\[([^|\]]+)", league)).items(): 
        try: out.append(read(folder / f"{code}.txt").assign(club=club(name), code=code))
        except Exception as e: print("could not read the squad of", name, repr(e)[:80])
    q = pd.concat(out, ignore_index=True); q["key"] = q.player.map(key); return q

if __name__ == "__main__":
    q = all_squads(); g = pd.read_csv(OUT / "goals.csv"); g = g[(g.season == SEASON) & (g.kind != "own goal")]
    m = pd.read_csv(OUT / "matches.csv"); m = m[(m.season == SEASON) & (m.tier == 1) & m.home_goals.notna()]; played = pd.concat([m.home, m.away]).value_counts()
    for c, x in q.groupby("club"):
        n = g[g.side == c].player.map(key).value_counts(); lost = set(n.index) - set(x.key)
        print(f"{c:26} players {len(x):3} matches covered {x.starts.sum() / 11:6.2f} of {played[c]}  gone {x.gone.sum()}  goals matched {n.sum() - n[list(lost)].sum()}/{n.sum()}", lost or "")
