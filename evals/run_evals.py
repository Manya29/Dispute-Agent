"""Run deterministic dispute-agent evaluations without a backend or Ollama."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
AGENT_DIR = ROOT / "agent"
SCENARIOS = Path(__file__).with_name("scenarios.json")
sys.path.insert(0, str(AGENT_DIR))

from guardrails import validate_refund  # noqa: E402


def parse_now(value: str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def run() -> int:
    scenarios = json.loads(SCENARIOS.read_text(encoding="utf-8-sig"))
    failures = 0
    for scenario in scenarios:
        now = parse_now(scenario.get("now"))
        with (
            patch("guardrails.get_transaction", return_value=scenario["transaction"]),
            patch("guardrails.check_reversal", return_value=scenario["reversal"]),
            patch("guardrails.datetime") as mocked_datetime,
        ):
            mocked_datetime.now.return_value = now
            mocked_datetime.fromisoformat.side_effect = datetime.fromisoformat
            mocked_datetime.timezone = timezone
            mocked_datetime.side_effect = lambda *a, **kw: datetime(*a, **kw)
            result = validate_refund(scenario["input"]["txn_id"], scenario["input"]["msisdn"])
        actual = result.get("decision")
        passed = actual == scenario["expected"]
        print(f"{'PASS' if passed else 'FAIL'} {scenario['name']}: expected {scenario['expected']}, got {actual}")
        if not passed:
            failures += 1
    print(f"\n{len(scenarios) - failures}/{len(scenarios)} scenarios passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(run())

