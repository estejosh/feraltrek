"""Free weekly unlock email: subscribe/unsubscribe by sending an email with 'subscribe' or
'unsubscribe' in the subject or body to the inbox. No payment, unlike check_payments.py.
Maintains its own seen-message state (free_subscribe_state.json) so it never collides with
check_payments.py's state over the same inbox."""
import re, datetime as dt
from email.utils import parseaddr
from html.parser import HTMLParser
from common import PRIVATE, load, save
import agentmail

STATE, SUBS = PRIVATE / "free_subscribe_state.json", PRIVATE / "free_subscribers.json"
UNSUB_RE = re.compile(r"\bunsubscribe\b", re.I)
SUB_RE = re.compile(r"\bsubscribe\b", re.I)


class _UnquotedHTML(HTMLParser):
    """Extract visible reply text, omitting common email-client quote containers."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.depth = 0
        self.history = False

    def handle_starttag(self, tag, attrs):
        if self.history:
            return
        attrs = dict(attrs)
        if (attrs.get("id") or "").lower() == "divrplyfwdmsg":
            self.history = True
            return
        classes = set((attrs.get("class") or "").lower().split())
        quoted = (tag == "blockquote" or bool(classes & {"gmail_quote", "yahoo_quoted", "protonmail_quote"})
                  or (attrs.get("id") or "").lower() == "divrplyfwdmsg")
        if self.depth:
            if tag not in {"br", "hr", "img", "meta", "link", "input"}:
                self.depth += 1
        elif quoted:
            self.depth = 1
        elif tag in {"br", "p", "div", "li", "hr"}:
            self.parts.append("\n")

    def handle_startendtag(self, tag, attrs):
        if not self.depth and not self.history and tag in {"br", "hr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.history:
            return
        if self.depth:
            self.depth -= 1
        elif tag in {"p", "div", "li"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.depth and not self.history:
            self.parts.append(data)


def _new_text(text):
    lines = []
    for line in text.splitlines():
        if (re.match(r"^\s*On .+wrote:\s*$", line, re.I)
                or re.match(r"^\s*-{2,}\s*(?:Original Message|Forwarded message)\s*-*\s*$", line, re.I)
                or re.match(r"^\s*From:\s+.+", line, re.I)):
            break
        if not re.match(r"^\s*>", line):
            lines.append(line)
    return "\n".join(lines)


def command_text(message):
    # Prefer plain text when supplied; HTML is a second representation, not extra input.
    body = message.get("text") or ""
    if not body and message.get("html"):
        parser = _UnquotedHTML()
        parser.feed(str(message["html"]))
        body = "".join(parser.parts)
    subject = str(message.get("subject") or "")
    if re.match(r"^\s*(?:re|fw|fwd)\s*:", subject, re.I):
        subject = ""
    return subject + "\n" + _new_text(str(body))


def main():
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
        text = command_text(full)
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


if __name__ == "__main__":
    main()
