"""Reviewer queue rules, on a temporary database."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import backend.db  # noqa: E402
from backend.main import app  # noqa: E402

CUSTOMER = {"Authorization": "Bearer customer-token"}
REVIEWER = {"Authorization": "Bearer reviewer-token"}


class ReviewTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for patcher in (
            patch.object(backend.db, "DB_PATH", Path(folder.name) / "test.db"),
            patch.dict(os.environ, {"CUSTOMER_API_TOKENS": json.dumps({"111": "customer-token"}),
                                    "REVIEWER_API_TOKEN": "reviewer-token"}),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        backend.db.init_db()
        db = backend.db.get_connection()
        db.execute("INSERT INTO transactions VALUES ('TXN1','111',500,'FAILED',1,0,'2026-01-01T00:00:00+00:00')")
        db.commit()
        db.close()
        self.client = TestClient(app)

    def escalate(self):
        body = {"txn_id": "TXN1", "msisdn": "111", "reason": "needs a person"}
        return self.client.post("/escalations", json=body, headers=CUSTOMER).json()["escalation_id"]

    def decide(self, case_id, headers=REVIEWER, decision="APPROVED", note="checked"):
        return self.client.post(f"/reviewer/escalations/{case_id}/decision",
                                json={"decision": decision, "note": note}, headers=headers)

    def test_repeat_complaint_does_not_open_a_second_case(self):
        self.assertEqual(self.escalate(), self.escalate())
        self.assertEqual(len(self.client.get("/reviewer/escalations", headers=REVIEWER).json()), 1)

    def test_customer_token_cannot_see_or_decide_cases(self):
        case_id = self.escalate()
        self.assertEqual(self.client.get("/reviewer/escalations", headers=CUSTOMER).status_code, 401)
        self.assertEqual(self.decide(case_id, headers=CUSTOMER).status_code, 401)

    def test_a_case_is_decided_only_once_and_no_money_moves(self):
        case_id = self.escalate()
        self.assertEqual(self.decide(case_id).status_code, 200)
        self.assertEqual(self.decide(case_id, decision="REJECTED").status_code, 409)
        case = self.client.get("/reviewer/escalations", headers=REVIEWER).json()[0]
        self.assertEqual((case["status"], case["decision_note"]), ("APPROVED", "checked"))
        db = backend.db.get_connection()
        self.assertEqual(db.execute("SELECT COUNT(*) FROM reversals").fetchone()[0], 0)
        db.close()

    def test_bad_decision_missing_note_and_unknown_case(self):
        case_id = self.escalate()
        self.assertEqual(self.decide(case_id, decision="REFUND_NOW").status_code, 422)
        self.assertEqual(self.decide(case_id, note="").status_code, 422)
        self.assertEqual(self.decide(999).status_code, 404)


if __name__ == "__main__":
    unittest.main()
