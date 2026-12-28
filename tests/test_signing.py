import unittest

from mock_bank.signing import SigningError, sign, verify

TOKEN = "t" * 40
OTHER = "o" * 40


class SigningTests(unittest.TestCase):
    def test_valid_instruction_verifies(self):
        ins = sign(TOKEN, "ACC-PAYEE-100", 10_000, "test")
        self.assertTrue(verify(TOKEN, ins))

    def test_changed_amount_fails(self):
        ins = sign(TOKEN, "ACC-PAYEE-100", 10_000, "test")
        ins["amount"] = 99_999
        self.assertFalse(verify(TOKEN, ins))

    def test_changed_payee_fails(self):
        ins = sign(TOKEN, "ACC-PAYEE-100", 10_000, "test")
        ins["to_account"] = "ACC-EXT-882"
        self.assertFalse(verify(TOKEN, ins))

    def test_wrong_token_fails(self):
        ins = sign(OTHER, "ACC-PAYEE-100", 10_000, "test")
        self.assertFalse(verify(TOKEN, ins))

    def test_missing_signature_fails(self):
        ins = sign(TOKEN, "ACC-PAYEE-100", 10_000, "test")
        del ins["signature"]
        self.assertFalse(verify(TOKEN, ins))

    def test_short_or_missing_token_refused(self):
        for bad in ("", "short"):
            with self.assertRaises(SigningError):
                sign(bad, "ACC-PAYEE-100", 10_000, "test")

    def test_bad_amount_refused(self):
        for bad in (0, -5, 1.5):
            with self.assertRaises(SigningError):
                sign(TOKEN, "ACC-PAYEE-100", bad, "test")


if __name__ == "__main__":
    unittest.main()
