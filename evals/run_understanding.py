"""Measure how well the model reads complaints. Needs Ollama.

    python evals/run_understanding.py

A message is correct only when both the intent and the transaction ID match.
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))

from agent import MODEL, ask_model  # noqa: E402
from understand import INTENTS, understand  # noqa: E402


def load(path: Path) -> list[tuple[str, str, str | None]]:
    cases = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            message, intent, txn_id = (part.strip() for part in line.rsplit("|", 2))
        except ValueError:
            raise SystemExit(f"{path.name} line {number}: expected 'message | intent | id or none'")
        if intent not in INTENTS:
            raise SystemExit(f"{path.name} line {number}: unknown intent {intent!r}")
        cases.append((message, intent, None if txn_id.lower() == "none" else txn_id.upper()))
    return cases


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    cases = load(Path(__file__).with_name("complaints.txt"))
    intent_ok = id_ok = both_ok = 0
    failures = []
    start = time.time()
    for message, intent, txn_id in cases:
        got = understand(message, ask_model)
        intent_ok += got["intent"] == intent
        id_ok += got["txn_id"] == txn_id
        passed = got["intent"] == intent and got["txn_id"] == txn_id
        both_ok += passed
        print("PASS" if passed else "FAIL", message, flush=True)
        if not passed:
            failures.append((message, f"{intent}, {txn_id}", f"{got['intent']}, {got['txn_id']}"))

    total = len(cases)
    print(f"\nmodel: {MODEL}   messages: {total}   time: {time.time() - start:.0f}s")
    for name, count in (("intent", intent_ok), ("transaction id", id_ok), ("both correct", both_ok)):
        print(f"{name:<15} {count}/{total} = {count / total:.0%}")
    for message, expected, got in failures:
        print(f"\n  {message}\n    expected: {expected}\n    got:      {got}")


if __name__ == "__main__":
    main()
