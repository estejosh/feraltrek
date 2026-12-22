"""Free weekly unlock email: subscribe/unsubscribe by sending an email with 'subscribe' or
'unsubscribe' in the subject or body to the inbox. No payment, unlike check_payments.py.
Maintains its own seen-message state (free_subscribe_state.json) so it never collides with
check_payments.py's state over the same inbox."""
import re, datetime as dt
from email.utils import parseaddr
from common import PRIVATE, load, save
import agentmail

STATE, SUBS = PRIVATE / "free_subscribe_state.json", PRIVATE / "free_subscribers.json"
UNSUB_RE = re.compile(r"\bunsubscribe\b", re.I)  # checked first: "unsubscribe" also matches \bsubscribe\b
SUB_RE = re.compile(r"\bsubscribe\b", re.I)

st = load(STATE, {"seen_msgs": []})
subs = load(SUBS, {})
now = dt.datetime.now(dt.timezone.utc).isoformat()

added = removed = 0
for m in agentmail.list_messages():
    mid = m["message_id"]
    if mid in st["seen_msgs"] or "received" not in (m.get("labels") or []):
        continue
    st["seen_msgs"].append(mid)
    full = agentmail.get_message(mid)
    text = " ".join(str(full.get(k) or "") for k in ("subject", "text", "html"))
    sender = parseaddr(full.get("from") or "")[1].lower()
    if not sender:
        continue
    if UNSUB_RE.search(text):
        if subs.pop(sender, None) is not None:
            removed += 1
            agentmail.reply(mid, "You're unsubscribed from the free weekly token unlock email. "
                            "Send 'subscribe' any time to rejoin.")
    elif SUB_RE.search(text):
        if sender not in subs:
            subs[sender] = {"subscribed_at": now}
            added += 1
            agentmail.reply(mid, "You're subscribed to the free weekly token unlock email: unlocks above $1M "
                            "in the next 7 days, every Monday. Send 'unsubscribe' any time to stop. "
                            "Facts only, not advice.")

save(STATE, st)
save(SUBS, subs)
print(f"free subscribe: +{added} -{removed}, {len(subs)} active")
