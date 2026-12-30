"""The daily update: new results, predictions for today and tomorrow, then the website's data. Run: python src/update.py"""
import datetime as dt, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; today = dt.datetime.now(dt.timezone.utc).date()
for step in (["fetch.py"], ["build.py"], ["predict.py", str(today), str(today + dt.timedelta(1))], ["export_site.py"]):
    print("\n==", *step, flush=True); subprocess.run([sys.executable, ROOT / "src" / step[0], *step[1:]], check=True, cwd=ROOT)
subprocess.run(["node", "src/check_engine.js"], check=True, cwd=ROOT)
