"""Downloads results and this season's Wikipedia pages into data/raw. Run: python src/fetch.py"""
import io, json, re, sys, tarfile, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data/raw"
SEASON = "2026-27"
AGENT = {"User-Agent": "premier-league-student-project"}

def get(url):
    for wait in (5, 30, 60, None):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60).read()
        except Exception:
            if wait is None: raise
            time.sleep(wait)

def openfootball():
    with tarfile.open(fileobj=io.BytesIO(get("https://codeload.github.com/openfootball/england/tar.gz/refs/heads/master"))) as tar:
        for f in tar:
            m = re.search(r"/(20\d\d-\d\d)/([12])-[a-z0-9]+\.txt$", f.name)
            if m and m[1] >= "2005-06":
                (RAW / "openfootball").mkdir(parents=True, exist_ok=True)
                (RAW / f"openfootball/{m[1]}_{m[2]}.txt").write_bytes(tar.extractfile(f).read())

def wikipedia(season=SEASON, folder="wikipedia", before=None):
    """This season's pages. With `before`, the pages as they stood on that day, which is how the scorer chances are tested."""
    def page(title):
        if not before: return get("https://en.wikipedia.org/w/index.php?" + urllib.parse.urlencode({"title": title, "action": "raw"})).decode()
        q = {"action": "query", "prop": "revisions", "titles": title, "rvlimit": 1, "rvstart": before + "T00:00:00Z", "rvprop": "content", "rvslots": "main", "redirects": 1, "format": "json", "formatversion": 2}
        time.sleep(2); return json.loads(get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q)))["query"]["pages"][0]["revisions"][0]["slots"]["main"]["content"]
    (RAW / folder).mkdir(parents=True, exist_ok=True)
    label = season.replace("-", "–")
    file = RAW / folder / "league.txt"; league = file.read_text() if before and file.exists() else page(f"{label} Premier League"); (RAW / folder / "league.txt").write_text(league)
    table = league[re.search(r"== ?League table ?==", league).start():re.search(r"== ?Season statistics ?==", league).start()]
    clubs = dict(re.findall(r"\|name_([A-Z]{3})\s*=\s*\[\[([^|\]]+)", table))
    assert len(clubs) == 20, clubs
    def save(club):
        file = RAW / folder / f"{club[0]}.txt"
        if not (before and file.exists()): file.write_text(page(f"{label} {club[1]} season"))   # an old version never changes
    with ThreadPoolExecutor(1 if before else 4) as pool: list(pool.map(save, clubs.items()))

if __name__ == "__main__":
    openfootball(); wikipedia()
    if "--test" in sys.argv: wikipedia(before="2026-11-08", folder="wikipedia_nov"); wikipedia("2025-26", "wikipedia_last", "2026-07-01")
    print(len(list(RAW.rglob("*.txt"))), "files")
