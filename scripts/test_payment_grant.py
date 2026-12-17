"""A payer who signs with the paying wallet gets access; anyone else gets one reply and nothing.
Fake chain and inbox in a temp copy, no network. The signing scalars are toy test values, not wallets."""
import datetime as dt
import json, pathlib, runpy, shutil, sys, tempfile, unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wallet_sig import N, G, _mul, address, digest, keccak256, signer

PAYER_KEY, OTHER_KEY = 1, 2
PAYER = address(_mul(G, PAYER_KEY))
TX, TX2 = "0x" + "ab" * 32, "0x" + "cd" * 32
EMAIL = "buyer@example.invalid"


def sign(key, tx=TX, email=EMAIL, k=12345):
    msg = f"FeralTrek payment {tx} for {email}"
    R = _mul(G, k)
    s = pow(k, -1, N) * (digest(msg) + R[0] * key) % N
    return "0x" + (R[0].to_bytes(32, "big") + s.to_bytes(32, "big") + bytes([27 + (R[1] & 1)])).hex()


class Inbox:
    """Temp copy of the project; run(body) delivers one new email and runs check_payments.py."""

    def __init__(self, subs=None):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="pay-"))
        shutil.copytree(HERE, self.tmp / "scripts", ignore=shutil.ignore_patterns("__pycache__", "test_*"))
        shutil.copytree(HERE.parent / "config", self.tmp / "config")
        if subs:
            (self.tmp / "data" / "private").mkdir(parents=True)
            (self.tmp / "data" / "private" / "subscribers.json").write_text(json.dumps(subs), encoding="utf-8")
        self.messages, self.replies = [], []

    def read(self, name):
        f = self.tmp / "data" / "private" / name
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

    def run(self, body=None, sender=EMAIL):
        if body is not None:
            self.messages.append((f"m{len(self.messages)}", sender, body))
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        logs = [{"transactionHash": tx, "topics": ["", "0x" + "0" * 24 + PAYER[2:], ""],
                 "data": hex(10 * 10 ** 6), "blockNumber": "0x50"} for tx in (TX, TX2)]
        requests, agentmail = mock.Mock(), mock.Mock()
        requests.post.side_effect = lambda url, json, timeout: mock.Mock(
            json=lambda: {"result": hex(256) if json["method"] == "eth_blockNumber" else logs})
        agentmail.list_messages.return_value = [
            {"message_id": m, "labels": ["received"], "timestamp": now} for m, _, _ in self.messages]
        agentmail.get_message.side_effect = lambda mid: next(
            {"from": s, "text": b} for m, s, b in self.messages if m == mid)
        agentmail.reply.side_effect = lambda mid, text: self.replies.append(text)
        with mock.patch.dict(sys.modules, {"requests": requests, "agentmail": agentmail}), \
             mock.patch("time.sleep"), mock.patch.object(sys, "path", [str(self.tmp / "scripts"), *sys.path]):
            for name in ("common", "nostr", "wallet_sig"):
                sys.modules.pop(name, None)  # reload so paths point at the temp copy
            runpy.run_path(str(self.tmp / "scripts" / "check_payments.py"))
        return self.read("subscribers.json")


class PaymentGrantTest(unittest.TestCase):
    def inbox(self, subs=None):
        box = Inbox(subs)
        self.addCleanup(shutil.rmtree, box.tmp, True)
        return box

    def test_published_vectors(self):
        self.assertEqual(keccak256(b"").hex(), "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
        # web3.js documentation example for eth.accounts.sign("Some data")
        sig = ("0xb91467e570a6466aa9e9876cbcd013baba02900b8979d43fe208a4a4f339f5fd"
               "6007e74cd82e037b800186422fc2da167c747ef045e5d18a5f5d4300f8e1a0291c")
        self.assertEqual(signer("Some data", sig), "0x2c7536e3605d9c16a7a3d7b1898e529396a65c23")
        self.assertIsNone(signer("Some data", "0x" + "00" * 65))

    def test_payer_gets_access_and_renewal_extends_it(self):
        box = self.inbox()
        first = box.run(f"{TX} {sign(PAYER_KEY)}")[EMAIL]
        second = box.run(f"{TX2}\n{sign(PAYER_KEY, TX2)}")[EMAIL]
        self.assertEqual(second["paid_total"], 20)
        gap = dt.datetime.fromisoformat(second["paid_until"]) - dt.datetime.fromisoformat(first["paid_until"])
        self.assertEqual(gap.days, 31)

    def test_bad_proof_grants_nothing_and_payer_can_still_claim(self):
        box = self.inbox()
        for body, sender in [(TX, "thief@example.invalid"),
                             (f"{TX} {sign(PAYER_KEY)}", "thief@example.invalid"),  # copied signature
                             (f"{TX} {sign(OTHER_KEY)}", EMAIL),                    # wrong wallet
                             (f"{TX} {sign(PAYER_KEY, TX2)}", EMAIL)]:              # signed another tx
            self.assertEqual(box.run(body, sender), {})
        self.assertEqual(box.read("payments.json")["used_tx"], [])
        self.assertEqual(len(box.replies), 4)
        self.assertIn(f"FeralTrek payment {TX} for thief@example.invalid", box.replies[0])
        box.run()
        self.assertEqual(len(box.replies), 4, "no repeat reply on the next run")
        self.assertIn(EMAIL, box.run(f"{TX} {sign(PAYER_KEY)}"))

    def test_existing_subscriber_is_untouched(self):
        old = {"old@example.invalid": {"paid_until": "2099-01-01T00:00:00+00:00", "paid_total": 10}}
        self.assertEqual(self.inbox(old).run(TX), old)


if __name__ == "__main__":
    unittest.main()
