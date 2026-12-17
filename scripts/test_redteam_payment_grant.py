"""Red-team check 2026-12-15 (finding RT-1, high): check_payments.py grants access to whoever emails a
public USDC transfer hash. The transfer's sender is never compared with the email's sender.
Runs check_payments.py in a temp copy with a fake chain and a fake inbox. No network, no real accounts.
Fails today (the attacker is granted); passes once a grant needs proof from the paying wallet."""
import datetime as dt
import json, os, pathlib, runpy, shutil, sys, tempfile, types, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
PAYER = "0x" + "1" * 40  # the buyer's wallet (fake)
ADDR = json.loads((ROOT / "config" / "project.json").read_text(encoding="utf-8-sig"))["pay_address"]
TX = "0x" + "ab" * 32
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


class FakeResp:
    def __init__(self, result):
        self._j = {"jsonrpc": "2.0", "id": 1, "result": result}

    def json(self):
        return self._j


def run_check(sender):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="rt-pay-"))
    old = {k: sys.modules.get(k) for k in ("requests", "agentmail")}
    cwd, path = os.getcwd(), list(sys.path)
    try:
        shutil.copytree(HERE, tmp / "scripts", ignore=shutil.ignore_patterns("__pycache__", "test_*"))
        (tmp / "config").mkdir()
        shutil.copy(ROOT / "config" / "project.json", tmp / "config" / "project.json")
        now = dt.datetime.now(dt.timezone.utc)

        def pad(a):
            return "0x" + "0" * 24 + a[2:].lower()

        logs = [{"transactionHash": TX, "topics": [TRANSFER, pad(PAYER), pad(ADDR)],
                 "data": hex(10 * 10 ** 6), "blockNumber": "0x50"}]
        requests = types.ModuleType("requests")
        requests.post = lambda url, json=None, timeout=None: FakeResp(
            hex(256) if json["method"] == "eth_blockNumber" else logs)
        agentmail = types.ModuleType("agentmail")
        agentmail.list_messages = lambda limit=100: [
            {"message_id": "m1", "labels": ["received"], "timestamp": now.isoformat()}]
        agentmail.get_message = lambda mid: {"subject": "payment", "text": f"paid in {TX}", "html": "",
                                             "from": f"Someone <{sender}>"}
        agentmail.reply = lambda mid, text: None
        agentmail.send = lambda *a, **k: None
        sys.modules["requests"], sys.modules["agentmail"] = requests, agentmail
        os.chdir(tmp)
        sys.path.insert(0, str(tmp / "scripts"))
        runpy.run_path(str(tmp / "scripts" / "check_payments.py"), run_name="__main__")
        f = tmp / "data" / "private" / "subscribers.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    finally:
        os.chdir(cwd)
        sys.path[:] = path
        for k, v in old.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


class PaymentGrantTest(unittest.TestCase):
    def test_hash_from_someone_else_grants_nothing(self):
        # The transfer came from PAYER. A sender who only knows the public tx hash must get no access.
        subs = run_check("attacker@example.invalid")
        self.assertNotIn("attacker@example.invalid", subs)


if __name__ == "__main__":
    unittest.main()
