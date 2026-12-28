import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from mock_bank.credential import (CredentialError, load_policy, mint, sign_with,
                                  verify_short_lived)
from mock_bank.signing import sign, verify

ROOT = Path(__file__).resolve().parent.parent
TOKEN = "t" * 40
OTHER = "o" * 40
PAYEE = "ACC-PAYEE-100"
NOW = 1_800_000_000


class ShortLivedTests(unittest.TestCase):
    def setUp(self):
        self.cred = mint(TOKEN, "github-run-1", 300, now=NOW)
        self.ins = sign_with(self.cred, PAYEE, 10_000, now=NOW + 5)

    def test_valid_inside_the_window(self):
        self.assertTrue(verify_short_lived(TOKEN, self.ins, NOW + 10))

    def test_refused_after_expiry(self):
        self.assertFalse(verify_short_lived(TOKEN, self.ins, NOW + 301))

    def test_refused_before_it_was_minted(self):
        self.assertFalse(verify_short_lived(TOKEN, self.ins, NOW - 1))

    def test_backdated_instruction_is_still_refused_after_expiry(self):
        late = sign_with(self.cred, PAYEE, 10_000, now=NOW + 5)
        self.assertFalse(verify_short_lived(TOKEN, late, NOW + 3600))

    def test_extending_the_expiry_breaks_the_signature(self):
        self.ins["credential"]["expires_at"] += 3600
        self.assertFalse(verify_short_lived(TOKEN, self.ins, NOW + 10))

    def test_editing_expiry_inside_the_credential_does_not_help(self):
        parts = self.cred.split(".")
        parts[2] = str(NOW + 9999)
        ins = sign_with(".".join(parts), PAYEE, 10_000, now=NOW + 5)
        self.assertFalse(verify_short_lived(TOKEN, ins, NOW + 10))

    def test_changed_payee_or_source_fails(self):
        for field, value in (("to_account", "ACC-EXT-882"),
                             ("source", "github-run-2")):
            self.assertFalse(verify_short_lived(
                TOKEN, {**self.ins, field: value}, NOW + 10), field)

    def test_wrong_bank_token_fails(self):
        self.assertFalse(verify_short_lived(OTHER, self.ins, NOW + 10))

    def test_malformed_credential_block_is_refused(self):
        for bad in (None, "x", {}, {"minted_at": "a", "expires_at": "b",
                                    "source": "github-run-1"}):
            self.assertFalse(verify_short_lived(
                TOKEN, {**self.ins, "credential": bad}, NOW + 10), bad)

    def test_credential_does_not_contain_the_bank_token(self):
        self.assertNotIn(TOKEN, self.cred)

    def test_the_two_kinds_are_not_interchangeable(self):
        standing = sign(TOKEN, PAYEE, 10_000, "outside-pipeline")
        self.assertFalse(verify_short_lived(TOKEN, standing, NOW + 10))
        self.assertFalse(verify(TOKEN, self.ins))

    def test_bad_input_refused(self):
        with self.assertRaises(CredentialError):
            sign_with("not-a-credential", PAYEE, 10_000)
        with self.assertRaises(CredentialError):
            mint(TOKEN, "a.b", 300)
        for ttl in (0, 901, True):
            with self.assertRaises(CredentialError):
                mint(TOKEN, "github-run-1", ttl)


class PolicyTests(unittest.TestCase):
    def policy(self, **cfg):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "credential.json"
            p.write_text(json.dumps(cfg))
            return load_policy(p)

    def test_shipped_policy_loads_and_is_a_known_mode(self):
        self.assertIn(load_policy()["mode"], ("standing", "short-lived"))

    def test_bad_policy_refused(self):
        for cfg in ({"mode": "anything", "ttl_seconds": 300},
                    {"mode": "short-lived", "ttl_seconds": 86400},
                    {"mode": "short-lived"}):
            with self.assertRaises(CredentialError):
                self.policy(**cfg)


if __name__ == "__main__":
    unittest.main()
