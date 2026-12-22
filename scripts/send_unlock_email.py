"""Email the free weekly unlock list: token unlocks above $1M in the next 7 days only, no
governance content (that stays in the paid digest, send_digest.py). Runs on CFG['email_day']
or with --force; --dry sends nothing. Each subscriber gets their own email."""
import sys, html, datetime as dt
from common import CFG, PRIVATE, load, save
import agentmail
import build_unlocks as BU

E = html.escape
now = dt.datetime.now(dt.timezone.utc)
force, dry = "--force" in sys.argv, "--dry" in sys.argv
st = load(PRIVATE / "free_unlock_email.json", {"last_sent": None})
if not force and now.strftime("%A") != CFG["email_day"]:
    print("not digest day"); sys.exit(0)
if st["last_sent"] == now.date().isoformat() and not force:
    print("already sent today"); sys.exit(0)

try:
    big = BU.upcoming(7, now, 1_000_000)
except Exception as ex:  # never let unlock data trouble stop the run
    print(f"unlock data unavailable: {ex}"); big = []
if not big:
    print("nothing this week"); sys.exit(0)


def usd(x):
    return "$" + f"{x:,.0f}" if isinstance(x, (int, float)) else "n/a"


lines = [f"Token unlocks above $1M, next 7 days ({now.date().isoformat()})\n"]
rows = []
for _, tok, e in big:
    line = f"{e['date']}: {tok['name']} - {e['tokens']:,.0f} tokens ({usd(e.get('usd'))})"
    lines.append(f"- {line}")
    rows.append(f"<li><b>{E(e['date'])}</b>: {E(tok['name'])} - {e['tokens']:,.0f} tokens ({E(usd(e.get('usd')))})</li>")
lines.append("\nFacts only, not advice. Reply 'unsubscribe' to stop. The paid digest adds governance votes "
             "closing soon and full write-ups of the week's DAO proposals.")
text = "\n".join(lines)
page = (f"<div style='font-family:Georgia,serif;max-width:640px'><h1>Token unlocks above $1M, next 7 days</h1>"
        f"<ul>{''.join(rows)}</ul><p><small>Facts only, not advice. Reply 'unsubscribe' to stop.</small></p></div>")

subs = load(PRIVATE / "free_subscribers.json", {})
subject = f"{len(big)} token unlocks above $1M in the next 7 days"
for e in subs:
    if not dry:
        agentmail.send(e, subject, text, page)
if not dry:
    st["last_sent"] = now.date().isoformat()
    save(PRIVATE / "free_unlock_email.json", st)
print(f"free unlock email: {len(big)} unlocks, {len(subs)} recipients{' (dry run)' if dry else ''}")
