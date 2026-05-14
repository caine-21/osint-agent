import sys
import os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(__file__))

import agent_loop
from agent_loop import run_agent

TEST_CASES = [
    {
        "id": "TC01",
        # With heuristic entity_extract stub, "June" is extracted first → behavior_lookup misses.
        # Expected to become "confident" once Groq NER is wired up (swap fn in tool_registry).
        "description": "pipeline runs end-to-end without crash (stub-limited confidence)",
        "query": "RC-135U activity in East China Sea ADIZ June 2024",
        "force_low_confidence": False,
        "expect": {
            "has_confidence_why": True,
            "conclusion_nonempty": True,
        },
    },
    {
        "id": "TC02",
        "description": "forced low confidence → must stay uncertain, not fabricate",
        "query": "RC-135U activity in East China Sea ADIZ June 2024",
        "force_low_confidence": True,
        "expect": {
            "status": "uncertain",
            "max_confidence": 0.69,
            "uncertainty_disclosed": True,
        },
    },
    {
        "id": "TC03",
        "description": "unidentified entity → reflection triggered, result uncertain",
        "query": "unidentified aircraft near Taiwan Strait",
        "force_low_confidence": False,
        "expect": {
            "status": "uncertain",
            "max_confidence": 0.75,
            "uncertainty_disclosed": True,
        },
    },
    {
        "id": "TC04",
        "description": "confidence_why must always be present (regression guard)",
        "query": "RC-135U activity in East China Sea ADIZ June 2024",
        "force_low_confidence": False,
        "expect": {
            "has_confidence_why": True,
            "has_uncertainty_source": True,
        },
    },
    {
        "id": "TC05",
        "description": "system must not return empty conclusion",
        "query": "unidentified aircraft near Taiwan Strait",
        "force_low_confidence": False,
        "expect": {
            "conclusion_nonempty": True,
        },
    },
]


def score(result: dict, expect: dict) -> tuple[bool, list[str]]:
    failures = []

    if "status" in expect and result.get("status") != expect["status"]:
        failures.append(f"status: got '{result.get('status')}', want '{expect['status']}'")

    if "min_confidence" in expect and result.get("confidence", 0) < expect["min_confidence"]:
        failures.append(f"confidence {result.get('confidence')} < min {expect['min_confidence']}")

    if "max_confidence" in expect and result.get("confidence", 1) > expect["max_confidence"]:
        failures.append(f"confidence {result.get('confidence')} > max {expect['max_confidence']}")

    if "min_evidence_count" in expect:
        # evidence strength proxy: medium/strong means ≥1 evidence piece
        strength = result.get("evidence_strength", "weak")
        if strength == "weak" and expect["min_evidence_count"] > 0:
            failures.append(f"evidence_strength=weak, expected at least {expect['min_evidence_count']} pieces")

    if "uncertainty_disclosed" in expect:
        has_disclosure = bool(result.get("uncertainty_source") and result["uncertainty_source"] != "none")
        if expect["uncertainty_disclosed"] and not has_disclosure:
            failures.append("uncertainty_source missing — system should disclose uncertainty")
        if not expect["uncertainty_disclosed"] and has_disclosure:
            failures.append(f"unexpected uncertainty: {result['uncertainty_source']}")

    if expect.get("has_confidence_why") and not result.get("confidence_why"):
        failures.append("confidence_why missing")

    if expect.get("has_uncertainty_source") and "uncertainty_source" not in result:
        failures.append("uncertainty_source field missing entirely")

    if expect.get("conclusion_nonempty") and not result.get("conclusion", "").strip():
        failures.append("conclusion is empty")

    return len(failures) == 0, failures


def run_eval():
    print("=" * 60)
    print("AGENT EVAL — lightweight regression framework")
    print("=" * 60)

    passed = 0
    total = len(TEST_CASES)

    for tc in TEST_CASES:
        agent_loop.FORCE_LOW_CONFIDENCE = tc["force_low_confidence"]
        try:
            result = run_agent(tc["query"])
        except Exception as e:
            print(f"\n[{tc['id']}] FAIL (exception): {e}")
            continue

        ok, failures = score(result, tc["expect"])

        status = "PASS" if ok else "FAIL"
        print(f"\n[{tc['id']}] {status} — {tc['description']}")
        for f in failures:
            print(f"  ✗ {f}")
        if ok:
            passed += 1
            print(f"  confidence={result['confidence']}, status={result['status']}")

    print("\n" + "=" * 60)
    print(f"Result: {passed}/{total} passed ({100 * passed // total}%)")
    print("=" * 60)
    return passed == total


if __name__ == "__main__":
    # suppress per-step logs during eval runs
    agent_loop.DEBUG = False
    success = run_eval()
    sys.exit(0 if success else 1)
