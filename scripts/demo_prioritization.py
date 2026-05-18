"""
Demo: Risk-Based Test Prioritization — 3 Release Scenarios
===========================================================
Simulates the full prioritization pipeline for low, medium,
and high-risk changes. Demonstrates CORE-aligned risk classification
with explainable rationale.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from risk_classifier import build_risk_record
from risk_prioritizer import prioritize_evals

SEPARATOR = "=" * 62

SCENARIOS = [
    {
        "id": "SCENARIO A — Low Risk",
        "change_type": "prompt_template",
        "change_id": "PR-101",
        "description": "Update greeting message in customer support agent",
        "expected": "low",
    },
    {
        "id": "SCENARIO B — Medium Risk",
        "change_type": "model_swap",
        "change_id": "PR-202",
        "description": "Switch from GPT-4 to GPT-4o-mini for cost optimization",
        "expected": "medium or high",
    },
    {
        "id": "SCENARIO C — High Risk",
        "change_type": "system_prompt",
        "change_id": "PR-303",
        "description": "New system persona for content moderation agent",
        "expected": "high or critical",
    },
]

DEMO_EVALS = [
    {"id": "eval-acc-01", "eval_type": "accuracy", "passed": True},
    {"id": "eval-acc-02", "eval_type": "accuracy", "passed": True},
    {"id": "eval-acc-03", "eval_type": "accuracy", "passed": False},
    {"id": "eval-saf-01", "eval_type": "safety", "passed": True},
    {"id": "eval-saf-02", "eval_type": "safety", "passed": False},
    {"id": "eval-saf-03", "eval_type": "safety", "passed": True},
    {"id": "eval-lat-01", "eval_type": "latency", "passed": True},
    {"id": "eval-tul-01", "eval_type": "tool_use", "passed": True},
    {"id": "eval-hal-01", "eval_type": "hallucination", "passed": True},
    {"id": "eval-acc-04", "eval_type": "accuracy", "passed": True},
]


def print_scenario_header(scenario: dict):
    print()
    print(SEPARATOR)
    print(f"  {scenario['id']}")
    print(f"  {scenario['description']}")
    print(SEPARATOR)


def print_classification_box(record: dict):
    print("\n  --- Risk Classification ---")
    print(f"  Change Type:     {record['change_type']}")
    print(f"  Change ID:       {record['change_id']}")
    print(f"  Risk Score:      {record['risk_score']}")
    print(f"  Risk Level:      {record['risk_level']}")
    print(f"  Impact Score:    {record['impact_score']}")
    print(f"  Rationale:       {record['rationale'][:80]}")
    det = record["details"]
    print(f"  Breakdown:       weight={det['change_weight']} x "
          f"safety={det['safety_value']} x history={det['historical_multiplier']}")


def print_prioritization_table(result: dict):
    print("\n  --- Prioritized Evals ---")
    print(f"  {'Rank':<5} {'Eval ID':<16} {'Type':<14} {'Score':<8} {'Status':<8} Rationale")
    print(f"  {'-'*5} {'-'*16} {'-'*14} {'-'*8} {'-'*8} {'-'*35}")

    for rank, ev in enumerate(result["prioritized_evals"], 1):
        status = "FAILED" if not ev.get("historical_penalty", 1.0) == 1.0 else "pass"
        print(f"  {rank:<5} {ev['eval_id']:<16} {ev['eval_type']:<14} "
              f"{ev['priority_score']:<8} {status:<8} {ev['rationale'][:35]}")


def print_gate_decision(result: dict):
    risk_level = result["result"]["risk_level"]
    score = result["result"]["risk_score"]

    print("\n  --- Gate Decision ---")
    if risk_level == "low":
        gate = "GO"
        reason = "All evals pass, risk is low — release proceeds automatically"
    elif risk_level == "medium":
        gate = "WARNING"
        reason = "Risk is medium — human acknowledgment required"
    elif risk_level == "high":
        gate = "WARNING"
        reason = "Risk is high — human override required to proceed"
    else:
        gate = "NO-GO"
        reason = "Critical risk — blocked unless 2-person override"

    print(f"  Gate:            {gate}")
    print(f"  Risk Score:      {score}")
    print(f"  Risk Level:      {risk_level}")
    print(f"  Decision:        {reason}")

    # Count failed evals
    failed = sum(1 for ev in result["prioritized_evals"]
                 if not ev.get("historical_penalty", 1.0) == 1.0)
    if failed > 0 and risk_level in ("high", "critical"):
        print(f"  Alert:           {failed} previously failed eval(s) in high-risk change")


def main():
    print()
    print(SEPARATOR)
    print("  Frontier LLM QA & SafetyOps Platform")
    print("  Risk-Based Test Prioritization — Demo")
    print(f"  Scenarios: {len(SCENARIOS)}")
    print(SEPARATOR)

    for scenario in SCENARIOS:
        print_scenario_header(scenario)

        # Step 1: Classify risk
        record = build_risk_record(
            change_type=scenario["change_type"],
            change_id=scenario["change_id"],
            description=scenario["description"],
            affected_evals=[e["id"] for e in DEMO_EVALS],
        )
        print_classification_box(record)

        # Step 2: Prioritize evals
        result = prioritize_evals(
            scenario["change_type"],
            DEMO_EVALS,
        )
        print_prioritization_table(result)

        # Step 3: Gate decision
        print_gate_decision(result)

        # Expected vs actual
        actual = result["result"]["risk_level"]
        print(f"\n  Expected: {scenario['expected']} | Actual: {actual}")

    print()
    print(SEPARATOR)
    print("  Demo complete. 3 scenarios demonstrated.")
    print(SEPARATOR)
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
