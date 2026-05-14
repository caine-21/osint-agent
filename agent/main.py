import sys
import os
sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.dirname(__file__))

import agent_loop
from agent_loop import run_agent

SCENARIOS = {
    "1": ("normal",           "RC-135U activity in East China Sea ADIZ June 2024"),
    "2": ("low_confidence",   "RC-135U activity in East China Sea ADIZ June 2024"),
    "3": ("missing_entities", "unidentified aircraft near Taiwan Strait"),
}


def run_scenario(name: str, query: str, force_low: bool = False):
    print("\n" + "=" * 60)
    print(f"SCENARIO: {name.upper()}")
    print("=" * 60)
    agent_loop.FORCE_LOW_CONFIDENCE = force_low
    result = run_agent(query)
    print("\n--- FINAL RESULT ---")
    for k, v in result.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    scenario = sys.argv[1] if len(sys.argv) > 1 else "1"

    if scenario not in SCENARIOS:
        print(f"Usage: python main.py [1|2|3]")
        print("  1 = normal path")
        print("  2 = force low confidence → triggers reflection")
        print("  3 = missing entities → triggers reflection")
        sys.exit(1)

    name, query = SCENARIOS[scenario]
    force_low = (scenario == "2")
    run_scenario(name, query, force_low=force_low)
