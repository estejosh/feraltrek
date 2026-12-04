"""Append one row per day to data/metrics_history.csv (plan step 2026-12-04: no channel without a counter).
Columns: date, tokens, sitemap_pages, events_7d, events_30d, nostr_posts_total, nostr_reactions_replies, payments, indexed_results.
Values we cannot measure are written as 'no data', never guessed. Re-running on the same day replaces that day's row."""
import csv
import datetime as dt
import re
from common import ROOT, PRIVATE, load

today = dt.datetime.now(dt.timezone.utc).date()
d7, d30 = today + dt.timedelta(days=7), today + dt.timedelta(days=30)

tokens = e7 = e30 = 0
for f in (ROOT / "data" / "unlocks").glob("*.json"):
    d = load(f, {})
    evs = d.get("events") or d.get("upcoming") or []
    if not isinstance(evs, list):
        continue
    n7 = n30 = 0
    future = False
    for ev in evs:
        raw = ev.get("date") or ev.get("timestamp") or ev.get("ts")
        try:
            day = dt.datetime.fromtimestamp(float(raw), dt.timezone.utc).date() if not isinstance(raw, str) or raw.isdigit() \
                else dt.date.fromisoformat(raw[:10])
        except Exception:
            continue
        if day >= today:
            future = True
        if today <= day <= d30:
            n30 += 1
            if day <= d7:
                n7 += 1
    if future:
        tokens += 1
    e7 += n7
    e30 += n30

sm = ROOT / "docs" / "sitemap.xml"
pages = len(re.findall(r"<loc>", sm.read_text(encoding="utf-8"))) if sm.exists() else "no data"

posted = load(PRIVATE / "nostr_posted.json", None)
if isinstance(posted, dict):
    nposts = len(posted.get("posted", posted)) if isinstance(posted.get("posted", posted), (dict, list)) else "no data"
elif isinstance(posted, list):
    nposts = len(posted)
else:
    nposts = "no data"

pay = load(PRIVATE / "payments.json", {"transfers": {}})
row = [today.isoformat(), tokens, pages, e7, e30, nposts, "no data", len(pay.get("transfers", {})), "no data"]

path = ROOT / "data" / "metrics_history.csv"
header = ["date", "tokens", "sitemap_pages", "events_7d", "events_30d", "nostr_posts_total", "nostr_reactions_replies", "payments", "indexed_results"]
rows = []
if path.exists():
    with open(path, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.reader(fh) if r and r[0] != "date" and r[0] != row[0]]
with open(path, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(header)
    w.writerows(rows)
    w.writerow(row)
print("metrics_history:", dict(zip(header, row)))
