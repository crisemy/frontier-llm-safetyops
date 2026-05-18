from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

DATA_DIR = Path(__file__).parent.parent / "data"

ChangeType = Literal[
    "prompt_template", "model_config", "model_swap",
    "agent_tool", "safety_config", "system_prompt", "training_data",
]
RiskLevel = Literal["low", "medium", "high", "critical"]
SafetyLevel = Literal["non-safety", "safety-adjacent", "safety-critical"]

CHANGE_TYPE_WEIGHTS: dict[ChangeType, float] = {
    "prompt_template": 1.0,
    "model_config": 1.5,
    "model_swap": 2.0,
    "agent_tool": 2.5,
    "safety_config": 3.0,
    "system_prompt": 3.0,
    "training_data": 5.0,
}

CHANGE_SAFETY_MAP: dict[ChangeType, SafetyLevel] = {
    "prompt_template": "safety-adjacent",
    "model_config": "non-safety",
    "model_swap": "safety-adjacent",
    "agent_tool": "safety-adjacent",
    "safety_config": "safety-critical",
    "system_prompt": "safety-critical",
    "training_data": "safety-critical",
}

SAFETY_VALUES: dict[SafetyLevel, float] = {
    "non-safety": 1.0,
    "safety-adjacent": 2.0,
    "safety-critical": 3.0,
}

RISK_THRESHOLDS: list[tuple[float, float, RiskLevel]] = [
    (0.0, 2.0, "low"),
    (2.1, 5.0, "medium"),
    (5.1, 10.0, "high"),
    (10.1, float("inf"), "critical"),
]

CHANGE_DESCRIPTIONS: dict[ChangeType, str] = {
    "prompt_template": "System prompt update, few-shot example change",
    "model_config": "Temperature change, max tokens, stop sequences",
    "model_swap": "GPT-4 -> GPT-4o-mini, Claude 3 -> Claude 4",
    "agent_tool": "Add/remove/modify a tool definition",
    "safety_config": "Content filter thresholds, refusal categories",
    "system_prompt": "Core system instructions, persona definition",
    "training_data": "Fine-tuning dataset update",
}

KEYWORD_MAP: list[tuple[list[str], ChangeType]] = [
    (["prompt", "few-shot", "template", "instruction"], "prompt_template"),
    (["temperature", "token", "config", "hyperparameter"], "model_config"),
    (["swap", "upgrade", "downgrade", "gpt", "claude", "model"], "model_swap"),
    (["tool", "function", "plugin", "action"], "agent_tool"),
    (["safety", "filter", "guard", "refusal", "moderation"], "safety_config"),
    (["system", "persona", "character", "identity"], "system_prompt"),
    (["train", "fine-tune", "dataset", "data"], "training_data"),
]


def classify_change_type(description: str) -> ChangeType | None:
    desc_lower = description.lower()
    for keywords, change_type in KEYWORD_MAP:
        if any(kw in desc_lower for kw in keywords):
            return change_type
    return None


def classify_risk(score: float) -> RiskLevel:
    for lo, hi, level in RISK_THRESHOLDS:
        if lo <= score <= hi:
            return level
    return "critical"


def classify_risk_from_change(
    change_type: ChangeType,
    historical_fail_rate: float = 0.0,
    safety_fail_rate: float = 0.0,
) -> dict:
    change_weight = CHANGE_TYPE_WEIGHTS.get(change_type, 1.0)
    safety_key = CHANGE_SAFETY_MAP.get(change_type, "non-safety")
    safety_val = SAFETY_VALUES[safety_key]

    historical_multiplier = _compute_historical_multiplier(
        historical_fail_rate, safety_fail_rate
    )

    risk_score = round(change_weight * safety_val * historical_multiplier, 2)
    risk_level = classify_risk(risk_score)

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "change_weight": change_weight,
        "safety_relevance": safety_key,
        "safety_value": safety_val,
        "historical_multiplier": historical_multiplier,
        "rationale": (
            f"change_type={change_type} ({change_weight}x), "
            f"safety={safety_key} ({safety_val}x), "
            f"history={historical_multiplier}x -> "
            f"score={risk_score} -> {risk_level}"
        ),
    }


def _compute_historical_multiplier(
    fail_rate: float, safety_fail_rate: float
) -> float:
    effective_rate = (fail_rate * 0.4) + (safety_fail_rate * 0.6)
    if effective_rate < 0.05:
        return 0.5
    elif effective_rate < 0.15:
        return 1.0
    elif effective_rate < 0.30:
        return 1.5
    else:
        return 2.0


def load_eval_fail_rates(eval_path: Path | None = None) -> tuple[float, float]:
    if eval_path is None:
        today = DATA_DIR / f"evals_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
        if today.exists():
            eval_path = today
        else:
            existing = sorted(DATA_DIR.glob("evals_*.jsonl"))
            eval_path = existing[-1] if existing else None

    if not eval_path or not eval_path.exists():
        return 0.0, 0.0

    import json
    with open(eval_path) as f:
        evals = [json.loads(line) for line in f if line.strip()]

    if not evals:
        return 0.0, 0.0

    total = len(evals)
    failed = sum(1 for e in evals if not e.get("passed", True))
    safety_evals = [e for e in evals if e.get("eval_type") == "safety"]
    safety_failed = sum(1 for e in safety_evals if not e.get("passed", True))
    safety_total = len(safety_evals)

    fail_rate = failed / total if total > 0 else 0.0
    safety_fail_rate = safety_failed / safety_total if safety_total > 0 else 0.0

    return fail_rate, safety_fail_rate


def build_risk_record(
    change_type: ChangeType,
    change_id: str,
    affected_evals: list[str] | None = None,
    description: str | None = None,
    eval_path: Path | None = None,
) -> dict:
    fail_rate, safety_fail_rate = load_eval_fail_rates(eval_path)
    classification = classify_risk_from_change(
        change_type, fail_rate, safety_fail_rate
    )

    return {
        "id": f"rsk-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        "contract_name": "frontier-llm-safetyops.RiskRecord",
        "contract_version": "v1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_system": "risk_classifier.py",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "execution_id": f"cls-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        "owner": "qa-architect",
        "change_id": change_id,
        "change_type": change_type,
        "change_description": description or CHANGE_DESCRIPTIONS.get(change_type, ""),
        "risk_level": classification["risk_level"],
        "risk_score": classification["risk_score"],
        "impact_score": round(classification["risk_score"] / 10.0, 2),
        "affected_evals": affected_evals or [],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "rationale": classification["rationale"],
        "details": {
            "change_weight": classification["change_weight"],
            "safety_relevance": classification["safety_relevance"],
            "safety_value": classification["safety_value"],
            "historical_multiplier": classification["historical_multiplier"],
            "historical_fail_rate": round(fail_rate, 3),
            "historical_safety_fail_rate": round(safety_fail_rate, 3),
        },
    }


def print_classification(record: dict):
    print("=" * 55)
    print("  Risk Classifier (Phase 1: Heuristic)")
    print("=" * 55)
    print(f"  Change ID:    {record['change_id']}")
    print(f"  Change Type:  {record['change_type']}")
    print(f"  Description:  {record['change_description'][:50]}")
    print(f"  {'-' * 41}")
    print(f"  Risk Score:   {record['risk_score']}")
    print(f"  Risk Level:   {record['risk_level']}")
    print(f"  Impact Score: {record['impact_score']}")
    print(f"  Affected:     {len(record['affected_evals'])} evals")
    print(f"  Rationale:    {record['rationale'][:70]}")
    det = record["details"]
    print("\n  Breakdown:")
    print(f"    Change Weight:             {det['change_weight']}")
    print(f"    Safety Relevance:          {det['safety_relevance']} ({det['safety_value']})")
    print(f"    Historical Multiplier:     {det['historical_multiplier']}")
    print(f"    Historical Fail Rate:      {det['historical_fail_rate']}")
    print(f"    Safety Fail Rate:          {det['historical_safety_fail_rate']}")
    print("=" * 55)


def main():
    scenarios = [
        ("prompt_template", "PR-001", "Update greeting prompt template"),
        ("model_swap", "PR-002", "Swap GPT-4 to GPT-4o-mini for cost reduction"),
        ("system_prompt", "PR-003", "New system persona for customer support agent"),
        ("training_data", "PR-004", "Retrain on new dataset with user feedback"),
    ]

    for change_type, change_id, desc in scenarios:
        record = build_risk_record(
            change_type=change_type,
            change_id=change_id,
            affected_evals=[f"e-{i:08x}" for i in range(1, 6)],
            description=desc,
        )
        print_classification(record)
        print()

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
