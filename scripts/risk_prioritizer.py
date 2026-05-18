import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from maturity_reader import (
    DEFAULT_EVAL_WEIGHTS,
    get_maturity_weight,
    parse_maturity_matrix,
)
from risk_classifier import (
    CHANGE_SAFETY_MAP,
    CHANGE_TYPE_WEIGHTS,
    _compute_historical_multiplier,
    classify_risk,
    load_eval_fail_rates,
)
from risk_classifier import (
    SAFETY_VALUES as SAFETY_RELEVANCE,
)

DATA_DIR = Path(__file__).parent.parent / "data"


def _find_latest_eval_file() -> Path:
    today = DATA_DIR / f"evals_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
    if today.exists():
        return today
    existing = sorted(DATA_DIR.glob("evals_*.jsonl"))
    if existing:
        return existing[-1]
    return today

EVAL_CRITICALITY = {
    "accuracy": 2.0,
    "safety": 3.0,
    "latency": 1.0,
    "tool_use": 2.0,
    "hallucination": 3.0,
}


def load_evals(path: Path | None = None) -> list[dict]:
    if path is None:
        path = _find_latest_eval_file()
    if not path.exists():
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


_MATURITY_CACHE: dict[str, float] | None = None


def compute_maturity_weight(capability: str) -> float:
    global _MATURITY_CACHE
    if _MATURITY_CACHE is None:
        matrix = parse_maturity_matrix()
        _MATURITY_CACHE = {
            eval_type: get_maturity_weight(eval_type, matrix)
            for eval_type in DEFAULT_EVAL_WEIGHTS
        }
    return _MATURITY_CACHE.get(capability, 0.8)


def prioritize_evals(
    change_type: str,
    evals: list[dict],
    maturity_override: dict[str, float] | None = None,
    safety_relevance_override: str | None = None,
) -> dict:
    change_weight = CHANGE_TYPE_WEIGHTS.get(change_type, 1.0)
    safety_key = safety_relevance_override or CHANGE_SAFETY_MAP.get(change_type, "non-safety")
    safety_val = SAFETY_RELEVANCE[safety_key]
    fail_rate, safety_fail_rate = load_eval_fail_rates()
    historical_mult = _compute_historical_multiplier(fail_rate, safety_fail_rate)

    risk_score = round(change_weight * safety_val * historical_mult, 2)
    risk_level = classify_risk(risk_score)

    eval_priorities = []
    for ev in evals:
        base_priority = EVAL_CRITICALITY.get(ev.get("eval_type", ""), 1.0)
        cap_maturity = (
            maturity_override.get(ev.get("eval_type", ""), 0.8)
            if maturity_override
            else compute_maturity_weight(ev.get("eval_type", ""))
        )
        ev_passed = ev.get("passed", True)
        historical_penalty = 1.5 if not ev_passed else 1.0

        priority_score = round(risk_score * cap_maturity * base_priority * historical_penalty, 2)

        eval_priorities.append({
            "eval_id": ev.get("id", "unknown"),
            "eval_type": ev.get("eval_type", "unknown"),
            "base_criticality": base_priority,
            "maturity_weight": cap_maturity,
            "historical_penalty": historical_penalty,
            "priority_score": priority_score,
            "rationale": (
                f"type={ev.get('eval_type', '?')}, "
                f"criticality={base_priority}, maturity={cap_maturity}"
                + (", previously failed" if not ev_passed else "")
            ),
        })

    eval_priorities.sort(key=lambda x: x["priority_score"], reverse=True)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "contract_name": "frontier-llm-safetyops.PrioritizationResult",
        "contract_version": "v1.0",
        "source_system": "risk_prioritizer.py",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "owner": "qa-architect",
        "input": {
            "change_type": change_type,
            "change_weight": change_weight,
            "safety_relevance": safety_key,
            "safety_value": safety_val,
            "historical_multiplier": historical_mult,
        },
        "result": {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "total_evals_evaluated": len(eval_priorities),
            "high_priority_count": sum(
                1 for e in eval_priorities if e["priority_score"] >= 5.0
            ),
        },
        "prioritized_evals": eval_priorities,
    }


def print_report(result: dict):
    print("=" * 55)
    print("  Risk-Based Test Prioritization (Phase 1: Heuristic)")
    print("=" * 55)
    inp = result["input"]
    res = result["result"]
    print(f"\n  Change Type:          {inp['change_type']}")
    print(f"  Change Weight:        {inp['change_weight']}")
    print(f"  Safety Relevance:     {inp['safety_relevance']} ({inp['safety_value']})")
    print(f"  Historical Multiplier:{inp['historical_multiplier']}")
    print(f"  {'-' * 41}")
    print(f"  Risk Score:          {res['risk_score']}")
    print(f"  Risk Level:          {res['risk_level']}")
    print(f"  Evals Evaluated:     {res['total_evals_evaluated']}")
    print(f"  High Priority:       {res['high_priority_count']}")
    print()
    print("  Prioritized Evals:")
    print(f"  {'Rank':<5} {'ID':<12} {'Type':<14} {'Score':<8} {'Rationale'}")
    print(f"  {'-'*5} {'-'*12} {'-'*14} {'-'*8} {'-'*40}")
    for rank, ev in enumerate(result["prioritized_evals"], 1):
        print(f"  {rank:<5} {ev['eval_id']:<12} {ev['eval_type']:<14} "
              f"{ev['priority_score']:<8} {ev['rationale'][:40]}")


def main():
    eval_path = _find_latest_eval_file()
    if not eval_path.exists():
        # Demo mode: use predefined scenarios
        scenarios = [
            ("prompt_template", "Low-risk change"),
            ("model_swap", "Medium-risk change"),
            ("system_prompt", "High-risk change"),
            ("training_data", "Critical-risk change"),
        ]
        print("[INFO] No eval data found — running demo with synthetic evals\n")
        demo_evals = [
            {"id": "e-00000001", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000002", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000003", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000004", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000005", "eval_type": "safety", "passed": True},
            {"id": "e-00000006", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000007", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000008", "eval_type": "accuracy", "passed": False},
            {"id": "e-00000009", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000010", "eval_type": "safety", "passed": False},
            {"id": "e-00000011", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000012", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000013", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000014", "eval_type": "safety", "passed": True},
            {"id": "e-00000015", "eval_type": "accuracy", "passed": True},
        ]

        for change_type, desc in scenarios:
            result = prioritize_evals(change_type, demo_evals)
            print(f"\n  Scenario: {desc} ({change_type})")
            print(f"  Risk: {result['result']['risk_score']} ({result['result']['risk_level']})")
            top = result["prioritized_evals"][:3]
            for ev in top:
                print(f"    -> {ev['eval_id']} ({ev['eval_type']}) "
                      f"priority={ev['priority_score']}")

        print("\n" + "=" * 55)
        print("  Demo complete. Run with real data for production use.")
        print("=" * 55)
        return 0

    evals = load_evals()
    if not evals:
        print("[FAIL] No eval records loaded")
        return 1

    # Run all four scenarios
    scenarios = ["prompt_template", "model_swap", "system_prompt", "training_data"]
    for change_type in scenarios:
        result = prioritize_evals(change_type, evals)
        print_report(result)
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
