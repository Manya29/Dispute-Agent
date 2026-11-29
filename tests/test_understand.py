"""Tests for step 1. They use a fake model, so Ollama is not needed.

They fail until you write build_prompt and parse_reply in agent/understand.py.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))

from understand import INTENTS, build_prompt, parse_reply, understand  # noqa: E402

UNKNOWN = {"intent": "other", "txn_id": None}


class PromptTests(unittest.TestCase):
    def test_prompt_has_message_and_every_intent(self):
        prompt = build_prompt("paisa kat gaya TXN001")
        self.assertIn("paisa kat gaya TXN001", prompt)
        for intent in INTENTS:
            self.assertIn(intent, prompt)


class ParseTests(unittest.TestCase):
    def test_good_reply(self):
        reply = '{"intent": "refund_request", "txn_id": "txn001"}'
        self.assertEqual(parse_reply(reply, "TXN001 failed"),
                         {"intent": "refund_request", "txn_id": "TXN001"})

    def test_not_json(self):
        self.assertEqual(parse_reply("Sure! I will refund you.", "hello"), UNKNOWN)

    def test_json_that_is_not_an_object(self):
        self.assertEqual(parse_reply('["refund_request"]', "hello"), UNKNOWN)

    def test_made_up_intent_becomes_other(self):
        reply = '{"intent": "approve_refund_now", "txn_id": null}'
        self.assertEqual(parse_reply(reply, "refund me"), UNKNOWN)

    def test_invented_transaction_is_dropped(self):
        reply = '{"intent": "refund_request", "txn_id": "TXN999"}'
        self.assertIsNone(parse_reply(reply, "my money is gone")["txn_id"])

    def test_typed_word_that_is_not_a_transaction_id_is_dropped(self):
        for bad in ("paisa", "../wallet", "TXN"):
            reply = '{"intent": "refund_request", "txn_id": "%s"}' % bad
            self.assertIsNone(parse_reply(reply, f"mera {bad} TXN")["txn_id"])

    def test_part_of_a_longer_id_is_dropped(self):
        reply = '{"intent": "status", "txn_id": "TXN00"}'
        self.assertIsNone(parse_reply(reply, "check TXN001")["txn_id"])

    def test_understand_uses_the_model(self):
        fake = lambda prompt: '{"intent": "balance", "txn_id": null}'
        self.assertEqual(understand("balance batao", fake), {"intent": "balance", "txn_id": None})


if __name__ == "__main__":
    unittest.main()
