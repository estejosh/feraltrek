"""Offline regression tests for the committed unlock calendars.

Reads docs/unlocks/*.ics as committed -- it never runs the generator, so the
test stays honest about what is actually published. Run with:
python3 -m unittest discover -s tests
"""
from pathlib import Path
import re
import unittest

UNLOCKS = Path(__file__).resolve().parent.parent / "docs" / "unlocks"
EVENT_PROPS = ("UID:", "DTSTAMP:", "DTSTART;VALUE=DATE:", "SUMMARY:", "DESCRIPTION:", "URL:")


def feeds():
    return sorted(UNLOCKS.glob("*.ics"))


def text_of(path):
    """Read as bytes: open() in text mode translates CRLF to LF and hides the breaks we assert on."""
    return path.read_bytes().decode("utf-8")


def unfold(raw):
    """Undo RFC 5545 folding: a CRLF followed by one space continues the line."""
    return raw.replace("\r\n ", "")


class IcsFeedTests(unittest.TestCase):
    def test_feeds_exist(self):
        found = feeds()
        self.assertTrue(found, f"no .ics feeds in {UNLOCKS}")
        names = {p.name for p in found}
        self.assertIn("largest.ics", names, "docs/unlocks/largest.ics is linked from the pages")
        for p in found:
            self.assertTrue(p.stat().st_size > 0, f"{p.name} is empty")

    def test_calendar_framing(self):
        for p in feeds():
            with self.subTest(feed=p.name):
                text = text_of(p)
                self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\n"), f"{p.name}: bad opening")
                self.assertTrue(text.endswith("END:VCALENDAR\r\n"), f"{p.name}: bad closing")
                body = unfold(text)
                self.assertEqual(body.count("BEGIN:VCALENDAR"), 1, f"{p.name}: VCALENDAR not once")
                self.assertEqual(body.count("END:VCALENDAR"), 1, f"{p.name}: VCALENDAR not closed once")
                self.assertEqual(body.count("BEGIN:VEVENT"), body.count("END:VEVENT"),
                                 f"{p.name}: unbalanced VEVENT")
                for prop in ("VERSION:2.0", "PRODID:", "CALSCALE:GREGORIAN", "X-WR-CALNAME:"):
                    self.assertIn(prop, body, f"{p.name}: missing {prop}")

    def test_crlf_only(self):
        """Every break is CRLF: a bare LF breaks strict parsers (Google Calendar, Outlook)."""
        for p in feeds():
            with self.subTest(feed=p.name):
                raw = p.read_bytes()
                self.assertNotIn(b"\r\n\r\n", raw, f"{p.name}: blank line inside the calendar")
                self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"), f"{p.name}: bare LF present")

    def test_every_event_is_complete(self):
        total = 0
        for p in feeds():
            with self.subTest(feed=p.name):
                body = unfold(text_of(p))
                events = re.findall(r"BEGIN:VEVENT\r\n(.*?)END:VEVENT", body, re.S)
                self.assertEqual(len(events), body.count("BEGIN:VEVENT"), f"{p.name}: malformed VEVENT")
                for n, ev in enumerate(events):
                    for prop in EVENT_PROPS:
                        self.assertIn(prop, ev, f"{p.name} event {n}: missing {prop}")
                    day = re.search(r"DTSTART;VALUE=DATE:(\d{8})\r\n", ev)
                    self.assertIsNotNone(day, f"{p.name} event {n}: DTSTART is not a YYYYMMDD date")
                    stamp = re.search(r"DTSTAMP:\d{8}T\d{6}Z\r\n", ev)
                    self.assertIsNotNone(stamp, f"{p.name} event {n}: DTSTAMP is not a UTC timestamp")
                    total += 1
        self.assertTrue(total > 0, "the feeds carry no unlock events at all")

    def test_folding_is_75_octets_and_utf8_safe(self):
        """ics_fold's contract: physical lines <= 75 octets, continuations lead with one space."""
        for p in feeds():
            with self.subTest(feed=p.name):
                raw = p.read_bytes()
                self.assertTrue(raw.endswith(b"\r\n"), f"{p.name}: no trailing CRLF")
                for n, line in enumerate(raw[:-2].split(b"\r\n")):
                    self.assertLessEqual(len(line), 75, f"{p.name} line {n + 1}: {len(line)} octets")
                    if line.startswith(b" "):
                        self.assertTrue(len(line) > 1, f"{p.name} line {n + 1}: empty continuation")
                # A fold that cut a multi-byte sequence leaves bytes that will not decode.
                raw.decode("utf-8")

    def test_uids_are_unique_within_a_feed(self):
        for p in feeds():
            with self.subTest(feed=p.name):
                uids = re.findall(r"\r\nUID:(.*?)\r\n", unfold(text_of(p)))
                self.assertEqual(len(uids), len(set(uids)), f"{p.name}: duplicate UID")


if __name__ == "__main__":
    unittest.main()
