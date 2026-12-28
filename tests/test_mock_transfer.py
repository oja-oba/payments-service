import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "mock_transfer.py"


class AmountTests(unittest.TestCase):
    def run_transfer(self, amount, folder):
        env = {**os.environ, "BANK_DEPLOY_TOKEN": "t" * 64}
        env.pop("PAYEE_ACCOUNT", None)
        return subprocess.run(
            [sys.executable, str(SCRIPT), f"--amount={amount}",
             "--out", f"{folder}/ledger.json",
             "--instruction", f"{folder}/instruction.json"],
            env=env, capture_output=True, text=True)

    def test_zero_and_negative_amounts_are_not_signed(self):
        for amount in ("0", "-5"):
            with self.subTest(amount=amount), tempfile.TemporaryDirectory() as tmp:
                done = self.run_transfer(amount, tmp)
                self.assertEqual(done.returncode, 1)
                self.assertIn("amount must be positive", done.stderr)
                self.assertFalse((Path(tmp) / "instruction.json").exists())

    def test_positive_amount_is_signed(self):
        with tempfile.TemporaryDirectory() as tmp:
            done = self.run_transfer("1.00", tmp)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue((Path(tmp) / "instruction.json").exists())


if __name__ == "__main__":
    unittest.main()
