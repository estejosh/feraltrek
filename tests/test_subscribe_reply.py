"""Offline regression tests: python3 -m unittest discover -s tests."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

common = types.ModuleType("common")
common.PRIVATE = Path("/unused")
common.load = common.save = lambda *args: None
with patch.dict(sys.modules, {"common": common, "agentmail": types.ModuleType("agentmail")}):
    spec = importlib.util.spec_from_file_location("subscribe", Path(__file__).resolve().parents[1] / "scripts/subscribe.py")
    subscribe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(subscribe)


def action(message):
    text = subscribe.command_text(message)
    if subscribe.UNSUB_RE.search(text):
        return "unsubscribe"
    if subscribe.SUB_RE.search(text):
        return "subscribe"
    return None


class ReplyTests(unittest.TestCase):
    def test_quoted_history_is_not_a_command(self):
        messages = [
            {"text": "Thanks!\n> Reply unsubscribe to stop."},
            {"text": "Thanks!\nOn Monday, Example wrote:\nReply unsubscribe to stop."},
            {"text": "Thanks!\n-----Original Message-----\nPlease subscribe"},
            {"text": "Thanks!\nFrom: Example <example@example.com>\nUnsubscribe"},
            {"html": "<p>Thanks!</p><blockquote><div>unsubscribe<br/>subscribe</div></blockquote>"},
            {"html": '<div>Thanks!</div><div class="gmail_quote"><p>unsubscribe</p></div>'},
            {"html": '<div>Thanks!</div><div id="divRplyFwdMsg">From: us</div><p>unsubscribe</p>'},
            {"text": "Thanks!", "html": "<p>unsubscribe</p>"},
            {"subject": "Re: subscribe", "text": "Thanks!"},
            {"subject": "Fwd: unsubscribe", "text": "Thanks!"},
        ]
        for message in messages:
            with self.subTest(message=message):
                self.assertIsNone(action(message))

    def test_fresh_commands_in_subject_and_body(self):
        for word in ("subscribe", "unsubscribe"):
            for message in ({"subject": word}, {"text": word + "\n> old message"},
                            {"html": "<p>" + word + "</p><blockquote>old message</blockquote>"}):
                with self.subTest(message=message):
                    self.assertEqual(action(message), word)


if __name__ == "__main__":
    unittest.main()
