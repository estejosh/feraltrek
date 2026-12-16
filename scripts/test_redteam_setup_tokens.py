"""Red-team check 2026-12-15 (finding RT-3, medium): setup-tokens.ps1 (committed in this repo, for another
project's repo) writes a full-write GitHub token into plaintext git config and into the git credential
store ('credential.helper store'). Reads the file only; no token is read or printed.
Passes while the script is absent, or present without storing tokens on disk."""
import pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class SetupTokensTest(unittest.TestCase):
    def test_script_does_not_store_tokens_on_disk(self):
        script = ROOT / "setup-tokens.ps1"  # removed 2026-12-16; absent is a pass
        text = script.read_text(encoding="utf-8") if script.exists() else ""
        self.assertNotIn("credential.helper store", text)
        self.assertNotIn("insteadOf", text)


if __name__ == "__main__":
    unittest.main()
