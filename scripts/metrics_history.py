"""Append one row per day to data/metrics_history.csv (plan step 2026-12-04: no channel without a counter).
Columns: date, tokens, sitemap_pages, events_7d, events_30d, nostr_posts_total, nostr_reactions_replies, payments, indexed_results, cost_30d.
Values we cannot measure are written as 'no data', never guessed. Re-running on the same day replaces that day's row.
cost_30d is the running-cost baseline from PATH.md ("USD per 30 days", roadmap step 6, 2026-12-08); it is
the same every day until the baseline is re-priced."""
import csv
import datetime as dt
import re
from common import ROOT, PRIVATE, load

COST_30D = 249  # PATH.md, "Cost: what it costs to run (2026-12-08)", list prices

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
row = [today.isoformat(), tokens, pages, e7, e30, nposts, "no data", len(pay.get("transfers", {})), "no data", COST_30D]

path = ROOT / "data" / "metrics_history.csv"
header = ["date", "tokens", "sitemap_pages", "events_7d", "events_30d", "nostr_posts_total", "nostr_reactions_replies", "payments", "indexed_results", "cost_30d"]
rows = []
if path.exists():
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.reader(fh):
            if not r or r[0] == "date" or r[0] == row[0]:
                continue
            r = (r + [""] * len(header))[:len(header)]
            cost_at = header.index("cost_30d")
            if not r[cost_at]:
                r[cost_at] = COST_30D
            rows.append(r)
with open(path, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(header)
    w.writerows(rows)
    w.writerow(row)
print("metrics_history:", dict(zip(header, row)))
