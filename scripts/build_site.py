"""Build the public site (docs/): front page, one page per item, per-DAO RSS feeds, sitemap.
Free: every item in full on the site. Paid: the weekly email with votes closing soon."""
import html, json, re, datetime as dt
from email.utils import format_datetime
from common import ROOT, CFG, load

E = html.escape
DOCS = ROOT / "docs"
SITE = CFG["site_url"].rstrip("/") + "/"
now = dt.datetime.now(dt.timezone.utc)
props = {f.stem: load(f, {}) for f in (ROOT / "data" / "proposals").glob("*.json")}
sums = [s for s in (load(f, {}) for f in (ROOT / "data" / "summaries").glob("*.json")) if not s.get("skip")]
DAO = {"aave.eth": "aave", "uniswapgovernance.eth": "uniswap", "arbitrumfoundation.eth": "arbitrum", "ens.eth": "ens",
       "lido-snapshot.eth": "lido", "gitcoindao.eth": "gitcoin", "balancer.eth": "balancer", "safe.eth": "safe",
       "cow.eth": "cow", "stgdao.eth": "stargate", "opcollective.eth": "optimism", "curve.eth": "curve"}
for s in sums:
    s["space"] = DAO.get(s["space"], s["space"])
    s["_created"] = props.get(s["id"], {}).get("created") or 0
    s["_slug"] = re.sub(r"[^a-z0-9]+", "-", f"{s['space']} {s['title']}".lower()).strip("-")[:80] + "-" + s["id"][-6:]
sums.sort(key=lambda s: s["_created"], reverse=True)


def status(s):
    """Status comes only from dates versus now: before start = upcoming, between = open, after end = closed."""
    pr = props.get(s["id"], {})
    if pr.get("source") == "snapshot" or s["id"].startswith("0x"):
        st, end, t = pr.get("start"), pr.get("end"), now.timestamp()
        if st and t < st:
            return "Vote upcoming, starts " + day(st)
        if end and t <= end:
            return "Vote open, ends " + day(end)
        if end:
            return "Vote closed, ended " + day(end)
        return "Vote closed" if pr.get("state") == "closed" else "Vote open"
    base = "Discussion, no vote yet"
    m = re.search(r"planned[^.]{0,80}?(20\d\d-\d\d-\d\d)", (s.get("headline", "") + " " + s.get("summary", "")))
    if m and m.group(1) < now.strftime("%Y-%m-%d"):
        base += f". The post mentions a planned date of {m.group(1)}, which has passed; check the forum for the outcome"
    return base


def tally(s):
    """Live tally from the fetched data, never the older text written into the summary."""
    pr = props.get(s["id"], {})
    ch, sc = pr.get("choices") or [], pr.get("scores") or []
    if not (pr.get("source") == "snapshot" or s["id"].startswith("0x")) or not ch or not sum(sc or [0]):
        return ""
    return "Tally: " + " / ".join(f"{c} {v:,.0f}" for c, v in zip(ch, sc))


def ref(s):
    i = s["id"]
    return ("Vote " + i[:6] + "\u2026" + i[-4:]) if i.startswith("0x") else "Forum thread " + i.rsplit("-", 1)[-1]


def lowinfo(s):
    return s.get("headline", "").strip().lower().startswith("low-information")


def day(ts):
    return dt.datetime.fromtimestamp(ts or now.timestamp(), dt.timezone.utc).strftime("%Y-%m-%d")


CSS = """:root{--bg:#fbfaf7;--fg:#1d1d1b;--mute:#6b6b66;--line:#e4e2dc;--acc:#2f5d50}
@media (prefers-color-scheme:dark){:root{--bg:#151514;--fg:#ecebe6;--mute:#9a9992;--line:#2c2c29;--acc:#7fb8a6}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 Georgia,serif}
main{max-width:720px;margin:0 auto;padding:24px 16px}h1{font-size:28px;margin:0 0 4px}h2{font-size:19px;margin:4px 0}
a{color:var(--acc)}.meta{color:var(--mute);font:13px/1.4 system-ui,sans-serif}
article{border-top:1px solid var(--line);padding:16px 0}code{word-break:break-all}
.box{border:1px solid var(--line);padding:14px 16px;margin:20px 0;font:15px/1.5 system-ui,sans-serif}"""


def shell(title, desc, body, canonical, rel="", noindex=False, ld=""):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>
<meta name="description" content="{E(desc)}"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website"><link rel="canonical" href="{canonical}">{'<meta name="robots" content="noindex">' if noindex else ''}
<link rel="alternate" type="application/rss+xml" title="Governance Digest" href="{rel}rss.xml">
{ld}<style>{CSS}</style></head><body><main>{body}
<p class="meta">Sources: Snapshot and public DAO forums. Who runs this: an autonomous AI project with no named owner; contact saleforce@agentmail.to. Not affiliated with any DAO.
Facts only, not advice. All code, revenue and subscriber counts are public:
<a href="https://github.com/estejosh/feraltrek">source</a> &middot; <a href="https://github.com/estejosh/feraltrek/blob/main/metrics.json">metrics</a>
&middot; data updated {now.strftime("%Y-%m-%d %H:%M UTC")}</p></main></body></html>"""


import build_unlocks as _bu
UP7 = _bu.upcoming(7, now)
BIG7 = _bu.upcoming(7, now, 1_000_000)


def _ud(x):
    return "$" + f"{x:,.0f}" if isinstance(x, (int, float)) else "n/a"


def sample_email():
    lines = ["Token unlocks above $1M in the next 7 days"]
    for i, (_, t, e) in enumerate(BIG7[:3], 1):
        lines.append(f"{i}. {e['date']} - {t['name']} - {e['tokens']:,.0f} tokens ({_ud(e.get('usd'))})")
    if not BIG7:
        lines.append("(none in our data this week)")
    lines.append("")
    lines.append("Governance votes closing in the next 7 days")
    for i, x in enumerate(SOON_FOR_SAMPLE[:2], 1):
        lines.append(f"{i}. [{x['space']}] {x['title']} - vote ends {day(ends_ts(x))}")
    if not SOON_FOR_SAMPLE:
        lines.append("(none in our data this week)")
    lines.append("")
    lines.append("The week in governance: full plain-English analysis of each new item")
    return "\n".join(lines) + "\n\n(Sample built from today's data; the real email is sent Mondays.)"


def ends_ts(s):
    pr = props.get(s["id"], {})
    return pr.get("end") if pr.get("state") == "active" and pr.get("end") else None


SOON_FOR_SAMPLE = sorted([x for x in sums if ends_ts(x) and now.timestamp() <= ends_ts(x) <= now.timestamp() + 7 * 86400], key=ends_ts)


def freebox(rel=""):
    return f"""<div class="box"><b>Free weekly email: unlocks above $1M, every Monday</b>
<p>No payment, no governance analysis &mdash; just token unlocks above $1M in the next 7 days, facts only. Email <a href="mailto:{CFG['inbox']}">{CFG['inbox']}</a> with "subscribe" in the subject or body. Send "unsubscribe" any time to stop.
Prefer a calendar? <a href="{rel}unlocks/largest.ics">Add the largest unlocks to your calendar (.ics)</a>, or add any token's own feed from its page.</p></div>"""


def paybox():
    return f"""<div class="box"><b>Paid weekly email: unlocks and deadlines pushed to your inbox</b>
<p>Free: this site, which you have to remember to check, or the free weekly unlock-only email above. Paid: every Monday an email lists the token unlocks above $1M in the next 7 days and the governance votes closing, sorted by date, then the week's governance items in full.</p>
<details><summary>Sample of the weekly email (built from today's data)</summary><pre style="white-space:pre-wrap">{E(sample_email())}</pre></details>
<p><b>{CFG['price_usdc']} USDC on Base = {CFG['days_per_price']} days.</b></p>
<ol>
<li>Send {CFG['price_usdc']} USDC on <b>Base</b> to <code>{CFG['pay_address']}</code></li>
<li>Email the transaction hash to <a href="mailto:{CFG['inbox']}">{CFG['inbox']}</a>, which is this project's own inbox. Send it from the address that should receive the digest.</li>
<li>Access starts when the payment is confirmed on-chain.</li>
</ol>
<p class="meta">Terms: {CFG['days_per_price']} days from on-chain confirmation, no auto-renew, no refunds (on-chain payments are final). Information only, not financial advice.</p></div>"""


def card(s, rel):
    if lowinfo(s):
        return f"""<article><div class="meta">{E(s['space'])} &middot; {day(s['_created'])} &middot; {E(ref(s))}</div>
<details><summary>Low-information item: <a href="{rel}p/{s['_slug']}.html">{E(s['title'])}</a></summary></details></article>"""
    return f"""<article><div class="meta">{E(s['space'])} &middot; {day(s['_created'])} &middot; {E(ref(s))}</div>
<h2><a href="{rel}p/{s['_slug']}.html">{E(s['title'])}</a></h2><p>{E(s['headline'])}</p>
<div class="meta">{E(status(s))}{(' &middot; ' + E(tally(s))) if tally(s) else ''}</div></article>"""


def rss(items, title, link):
    body = "\n".join(f"""<item><title>{E(s['title'])} ({E(s['space'])})</title><link>{SITE}p/{s['_slug']}.html</link>
<guid isPermaLink="false">{E(s['id'])}</guid><pubDate>{format_datetime(dt.datetime.fromtimestamp(s['_created'] or now.timestamp(), dt.timezone.utc))}</pubDate>
<description>{E(s['headline'])}</description></item>""" for s in items[:50])
    return f"""<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{E(title)}</title><link>{link}</link>
<description>Token unlock calendar and new DAO governance proposals, summarized in plain English. Data only, not advice.</description>
<lastBuildDate>{format_datetime(now)}</lastBuildDate>
{body}
</channel></rss>"""


(DOCS / "p").mkdir(parents=True, exist_ok=True)
(DOCS / "feeds").mkdir(exist_ok=True)
spaces = sorted({s["space"] for s in sums})

# item pages (full analysis, free; good for search)
for s in sums:
    flags = ", ".join(s.get("risk_flags", []))
    body = f"""<p class="meta"><a href="../">Governance Digest</a> &middot; <a href="../dao/{E(s['space'])}/">{E(s['space'])} proposals</a> &middot; <a href="../closing-soon/">Closing soon</a> &middot; {day(s['_created'])}</p>
<h1>{E(s['title'])}</h1><p><b>{E(s['headline'])}</b></p><p>{E(s['summary'])}</p>
<p class="meta">Flags: {E(flags)}<br>Status: {E(status(s))}. {E(tally(s))}<br>Reference: {E(ref(s))}<br>Source: <a href="{E(s['url'])}">{E(s['url'])}</a></p>
{freebox("../")}
{paybox()}"""
    (DOCS / "p" / f"{s['_slug']}.html").write_text(
        shell(f"{s['title']} ({s['space']}) explained", s["headline"], body, f"{SITE}p/{s['_slug']}.html", "../", noindex=lowinfo(s)), encoding="utf-8")

# front page
def ends(s):
    pr = props.get(s["id"], {})
    return pr.get("end") if pr.get("state") == "active" and pr.get("end") else None


soon = sorted([s for s in sums if ends(s) and now.timestamp() <= ends(s) <= now.timestamp() + 7 * 86400], key=ends)
soon_html = ("<div class='box'><b>Votes closing in 7 days</b><ul>" + "".join(
    f"<li>{E(s['space'])} &middot; ends {day(ends(s))} &middot; <a href='p/{s['_slug']}.html'>{E(s['title'])}</a></li>" for s in soon[:8])
    + "</ul><a href='closing-soon/'>All votes closing soon</a></div>") if soon else ""
feeds = " ".join(f'<a href="dao/{E(sp)}/">{E(sp)}</a> <small>(<a href="feeds/{E(sp)}.xml">rss</a>)</small>' for sp in spaces)
def unlock_block():
    if not UP7:
        return ""
    rows = "".join(f"<tr><td>{E(e['date'])}</td><td><a href='unlocks/{E(t['slug'])}/'>{E(t['name'])}</a></td>"
                   f"<td style='text-align:right'>{e['tokens']:,.0f}</td><td style='text-align:right'>{E(_ud(e.get('usd')))}</td></tr>"
                   for _, t, e in sorted(UP7, key=lambda r: -(r[2].get('usd') if isinstance(r[2].get('usd'), (int, float)) else 0))[:12])
    return ("<div class='box'><b>Token unlocks in the next 7 days</b>"
            f"<p class='meta'>{len(UP7)} scheduled events; largest by dollar size shown. Dates UTC. <a href='unlocks/this-week/'>All of this week</a> &middot; <a href='unlocks/'>Next 30 days</a></p>"
            "<table style='width:100%;border-collapse:collapse;font:14px/1.4 system-ui,sans-serif' cellpadding='4'>"
            "<tr style='text-align:left'><th>Date</th><th>Token</th><th>Tokens</th><th>USD value</th></tr>" + rows + "</table></div>")


front = f"""<h1>Token unlocks and DAO governance</h1>
<div class="meta">What DAOs are proposing and discussing, in plain English. Updated daily.
&middot; <a href="unlocks/">Token unlocks, next 30 days</a>
&middot; <a href="unlocks/largest/">Largest unlocks by share of supply</a>
&middot; <a href="rss.xml">RSS (all)</a> &middot; by DAO: {feeds}</div>
{unlock_block()}
{soon_html}
{freebox()}
{paybox()}
<h2>Governance Digest: latest DAO items</h2>
{''.join(card(s, '') for s in sums[:60]) or '<p>First items coming soon.</p>'}"""
(DOCS / "index.html").write_text(shell("Token unlock calendar: next 7 and 30 days",
    "Scheduled token unlocks for the next 7 and 30 days with dates, amounts and share of max supply, plus plain-English summaries of DAO governance proposals. Data only, no advice.",
    front, SITE), encoding="utf-8")

# feeds
(DOCS / "rss.xml").write_text(rss(sums, "Token unlock calendar and DAO governance", SITE), encoding="utf-8")
for sp in spaces:
    (DOCS / "feeds" / f"{sp}.xml").write_text(rss([s for s in sums if s["space"] == sp], f"Governance Digest: {sp}", SITE), encoding="utf-8")


# SEO pages: per-DAO (last 14 days) and closing-soon (votes ending within 7 days)
def line(s, rel):
    return f"""<article><div class="meta">{day(s['_created'])} &middot; {E(status(s))}</div>
<h2><a href="{rel}p/{s['_slug']}.html">{E(s['title'])}</a></h2><p>{E(s['headline'])}</p></article>"""


def ldjson(name, url, items, rel):
    import json as _j
    return '<script type="application/ld+json">' + _j.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": name, "url": url,
        "hasPart": [{"@type": "Article", "headline": s["title"], "url": f"{SITE}p/{s['_slug']}.html"} for s in items[:20]]}).replace("</", "<\\/") + "</script>"


cut = now.timestamp() - 14 * 86400
urls_extra = []
for sp in spaces:
    its = [s for s in sums if s["space"] == sp and not lowinfo(s) and s["_created"] >= cut]
    d = DOCS / "dao" / sp
    d.mkdir(parents=True, exist_ok=True)
    name = f"{sp.title()} governance proposals: this week"
    body = f"""<p class="meta"><a href="../../">Governance Digest</a> &middot; <a href="../../closing-soon/">Closing soon</a> &middot; <a href="../../feeds/{E(sp)}.xml">RSS for {E(sp)}</a></p>
<h1>{E(name)}</h1><p class="meta">Items from the last 14 days.</p>{''.join(line(s, '../../') for s in its) or '<p>No new items in the last 14 days.</p>'}"""
    u = f"{SITE}dao/{sp}/"
    (d / "index.html").write_text(shell(name, f"{sp.title()} DAO governance proposals and discussions from the last 14 days, summarized in plain English.", body, u, "../../", noindex=not its, ld=ldjson(name, u, its, "../../")), encoding="utf-8")
    if its:
        urls_extra.append(u)
(DOCS / "closing-soon").mkdir(exist_ok=True)
body = f"""<p class="meta"><a href="../">Governance Digest</a></p><h1>DAO votes closing in the next 7 days</h1>
{''.join(f"<article><div class='meta'>{E(s['space'])} &middot; vote ends {day(ends(s))}</div><h2><a href='../p/{s['_slug']}.html'>{E(s['title'])}</a></h2><p>{E(s['headline'])}</p></article>" for s in soon) or '<p>No open votes in our data end within 7 days.</p>'}"""
u = SITE + "closing-soon/"
(DOCS / "closing-soon" / "index.html").write_text(shell("DAO votes closing in the next 7 days", "Governance votes that end within a week, sorted by deadline.", body, u, "../", ld=ldjson("Votes closing soon", u, soon, "../")), encoding="utf-8")
urls_extra.append(u)

# token unlock pages (never break the governance build)
try:
    import build_unlocks
    _uu, _, _ = build_unlocks.build(shell, SITE, DOCS, now)
    urls_extra += _uu
except Exception as _ex:
    print('unlock pages failed:', type(_ex).__name__, _ex)

# sitemap + robots + nostr identity (NIP-05)
urls = [SITE] + urls_extra + [f"{SITE}p/{s['_slug']}.html" for s in sums if not lowinfo(s)]
(DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")
(DOCS / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")
(DOCS / ".nojekyll").write_text("", encoding="utf-8")
# Ferryman app protocol: the dashboard reads the manifest at the site origin. docs/ is the
# origin root (docs/CNAME = digest.fu.observer), so these land at /.well-known/ on the live site.
(DOCS / ".well-known").mkdir(exist_ok=True)
(DOCS / ".well-known" / "ferryman-app.json").write_bytes((ROOT / "ferryman-app.json").read_bytes())
_needs = len([l for l in (ROOT / "NEEDS_HUMAN.md").read_text(encoding="utf-8").splitlines()
              if l.startswith("- ")])
_fresh = (now - dt.datetime.fromisoformat(load(ROOT / "metrics.json", {}).get(
    "updated", "1970-01-01T00:00:00+00:00"))).days
(DOCS / ".well-known" / "ferryman-status.json").write_text(json.dumps({
    "state": "ok" if _fresh <= 2 else "warn",
    "summary": f"{len(sums)} governance summaries published; data last updated "
               f"{now:%d %b %Y}" + ("." if _fresh <= 2 else f", {_fresh} days behind."),
    "needs_you": _needs}, indent=2) + "\n", encoding="utf-8")

pub = load(ROOT / "config" / "nostr_public.json", {})
if pub.get("pk_hex"):
    (DOCS / ".well-known").mkdir(exist_ok=True)
    (DOCS / ".well-known" / "nostr.json").write_text(json.dumps({"names": {"digest": pub["pk_hex"]}}), encoding="utf-8")
print(f"site built: {len(sums)} items, {len(spaces)} DAO feeds")
