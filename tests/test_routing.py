"""Check where run_agent sends each message. No backend or Ollama needed."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))

import agent  # noqa: E402


def run(message):
    return agent.run_agent("9876543210", message, "demo-token")


class RoutingTests(unittest.TestCase):
    def test_hinglish_refund_reaches_the_safety_checks(self):
        reply = '{"intent": "refund_request", "txn_id": "TXN001"}'
        with patch.object(agent, "ask_model", return_value=reply), \
             patch.object(agent, "investigate_refund", return_value="checked") as checks:
            self.assertEqual(run("TXN001 ka paisa kat gaya"), "checked")
        self.assertEqual(checks.call_args.args[2], "TXN001")

    def test_refund_without_id_asks_for_it(self):
        reply = '{"intent": "refund_request", "txn_id": null}'
        with patch.object(agent, "ask_model", return_value=reply), \
             patch.object(agent, "investigate_refund") as checks:
            result = json.loads(run("my money is gone"))
        self.assertEqual(result["decision"], "NEED_INFO")
        checks.assert_not_called()

    def test_keywords_are_used_when_the_model_is_down(self):
        with patch.object(agent, "ask_model", side_effect=requests.ConnectionError("down")), \
             patch.object(agent, "investigate_refund", return_value="checked") as checks:
            self.assertEqual(run("please refund txn001"), "checked")
        self.assertEqual(checks.call_args.args[2], "TXN001")


if __name__ == "__main__":
    unittest.main()
