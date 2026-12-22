"""Append one row per day to data/metrics_history.csv (plan step 2026-12-04: no channel without a counter).
Columns: date, tokens, sitemap_pages, events_7d, events_30d, nostr_posts_total, nostr_reactions_replies, payments, indexed_results, signups, signal, inbound_email, cost_30d, free_subscribers.
signal = yes if any of impressions, inbound email, signups, replies or payments is above 0; no data if any of them is unmeasured and none is above 0; otherwise no.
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

pay = load(PRIVATE / "payments.json", None)  # a missing file is "no data", not 0 payments
npay = len(pay.get("transfers", {})) if isinstance(pay, dict) else "no data"
subs = load(PRIVATE / "subscribers.json", None)  # same rule: missing file is "no data"
nsubs = len(subs) if isinstance(subs, dict) else "no data"
free_subs = load(PRIVATE / "free_subscribers.json", None)
nfree = len(free_subs) if isinstance(free_subs, dict) else "no data"

# Unmeasured today: impressions (Search Console not wired in).
def signal(vals):
    nums = [v for v in vals if isinstance(v, (int, float))]
    if any(v > 0 for v in nums):
        return "yes"
    return "no data" if len(nums) < len(vals) else "no"

def count_replies():
    try:
        import nostr
        pub = load(nostr.PUBLIC, None)
        found = nostr.mentions(pub["pk_hex"]) if pub else None
        return len(found) if found is not None else "no data"
    except Exception:
        return "no data"


def count_inbound():
    # Received mail since the unlock calendar launched (11-26), not from agentmail.to (our own send tests).
    # ponytail: last 100 messages only, spam counts too; filter senders if spam shows up.
    try:
        import agentmail
        return sum("received" in (m.get("labels") or []) and (m.get("timestamp") or "") >= "2026-11-26"
                   and "agentmail.to" not in (m.get("from") or "") for m in agentmail.list_messages())
    except Exception:
        return "no data"


replies, inbound = count_replies(), count_inbound()
signal_v = signal([None, inbound, nsubs, replies, npay])  # impressions, email, signups, replies, payments
row = [today.isoformat(), tokens, pages, e7, e30, nposts, replies, npay, "no data", nsubs, signal_v, inbound, COST_30D, nfree]

path = ROOT / "data" / "metrics_history.csv"
header = ["date", "tokens", "sitemap_pages", "events_7d", "events_30d", "nostr_posts_total", "nostr_reactions_replies", "payments", "indexed_results", "signups", "signal", "inbound_email", "cost_30d", "free_subscribers"]
rows = []
if path.exists():
    with open(path, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.reader(fh) if r and r[0] != "date" and r[0] != row[0]]
for r in rows:  # rows from before a column existed: pad by name, cost_30d backfills to the baseline, everything else is unmeasured
    while len(r) < len(header):
        col = header[len(r)]
        r.append(COST_30D if col == "cost_30d" else "no data")
with open(path, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(header)
    w.writerows(rows)
    w.writerow(row)
print("metrics_history:", dict(zip(header, row)))

assert signal([None, None, 0, None, 0]) == "no data" and signal([0, 0, 0, 0, 0]) == "no" and signal([None, None, 1, None, "no data"]) == "yes"
