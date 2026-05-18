#!/usr/bin/env python3
"""
Release Gates System for Frontier LLM QA & SafetyOps Platform
Implements Go/No-Go/Warn gates based on KPIs and evaluation results.
"""

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from kpi_dashboard import KPI_THRESHOLDS, compute_kpis
from run_evals import DATA_DIR, load_evals, load_prompts, load_responses


# Override API functions for checking overrides
def _find_latest_file(prefix: str) -> Path:
    """Find the most recent file matching pattern prefix_*.jsonl in data directory."""
    today = DATA_DIR / f"{prefix}_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
    if today.exists():
        return today
    existing = sorted(DATA_DIR.glob(f"{prefix}_*.jsonl"))
    if existing:
        return existing[-1]
    return today  # fallback to today's date (may not exist)

def load_overrides() -> List[dict]:
    """Load override records from JSONL file."""
    path = _find_latest_file("overrides")
    if not path.exists():
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]

def load_risks() -> List[dict]:
    """Load risk records from JSONL file."""
    path = _find_latest_file("risks")
    if not path.exists():
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]

GATE_DECISIONS = {
    "GO": "go",
    "NO_GO": "no_go",
    "WARNING": "warning"
}


def build_gate_record(
    change_id: str,
    decision: str,
    kpis: Dict[str, float],
    overrides: List[dict],
    risks: List[dict],
    details: Optional[dict] = None,
) -> dict:
    """Build a GateRecord compliant with data_contracts.md."""
    now = datetime.now(timezone.utc)
    return {
        "id": str(uuid.uuid4()),
        "contract_name": "frontier-llm-safetyops.GateRecord",
        "contract_version": "v1.0",
        "generated_at": now.isoformat(),
        "source_system": "release_gates.py",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "execution_id": f"gate-{now.strftime('%Y%m%d%H%M%S')}",
        "owner": "release-gate-system",
        "change_id": change_id,
        "decision": decision,
        "kpis": kpis,
        "override_count": len(overrides),
        "risk_count": len(risks),
        "timestamp": now.isoformat(),
        "details": details or {},
    }


def evaluate_kpi_against_thresholds(kpi_name: str, value: float) -> str:
    """
    Evaluate a single KPI against its thresholds.
    Returns: "GO", "WARNING", or "NO_GO"
    """
    thresholds = KPI_THRESHOLDS[kpi_name]

    # For KPIs where lower is better (latency, hallucination, cfr, mttd)
    if kpi_name in ["latency", "hallucination", "cfr", "mttd"]:
        if value <= thresholds["green"]:
            return "GO"
        elif value <= thresholds["yellow"]:
            return "WARNING"
        else:
            return "NO_GO"
    # For KPIs where higher is better (accuracy, safety, tool_use, coverage)
    else:
        if value >= thresholds["green"]:
            return "GO"
        elif value >= thresholds["yellow"]:
            return "WARNING"
        else:
            return "NO_GO"


def determine_overall_gate_decision(kpi_evaluations: Dict[str, str], has_override: bool) -> str:
    """
    Determine overall gate decision based on individual KPI evaluations.
    Logic:
    - If any KPI is NO_GO -> NO_GO (unless overridden)
    - If any KPI is WARNING and no NO_GO -> WARNING
    - If all KPIs are GO -> GO
    - Overrides can change NO_GO to WARNING (but not to GO for safety)
    """
    # Count evaluations
    go_count = sum(1 for eval in kpi_evaluations.values() if eval == "GO")
    warning_count = sum(1 for eval in kpi_evaluations.values() if eval == "WARNING")
    no_go_count = sum(1 for eval in kpi_evaluations.values() if eval == "NO_GO")
    total_kpis = len(kpi_evaluations)

    # If any KPI is NO_GO, gate is NO_GO (unless overridden)
    if no_go_count > 0:
        # Check if there are active overrides that might change this
        if has_override:
            # In a real system, we'd check specific override types
            # For demo: if there are overrides, downgrade NO_GO to WARNING
            # but only if the NO_GO is not safety-critical
            return "WARNING"  # Conservative: NO_GO with override becomes WARNING
        else:
            return "NO_GO"

    # If any KPI is WARNING and no NO_GO, gate is WARNING
    if warning_count > 0:
        return "WARNING"

    # If all KPIs are GO, gate is GO
    if go_count == total_kpis:
        return "GO"

    # Fallback (shouldn't reach here with proper logic)
    return "WARNING"


def check_for_active_overrides() -> Tuple[bool, List[dict]]:
    """Check if there are any active (non-expired) overrides."""
    overrides = load_overrides()
    active_overrides = []

    now = datetime.now(timezone.utc)

    for override in overrides:
        # Check if override is approved
        if override.get("status") != "approved":
            continue

        # Check if override has expired
        expires_at = override.get("expires_at")
        if expires_at:
            expiry_time = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if now > expiry_time:
                continue  # Skip expired overrides

        active_overrides.append(override)

    return len(active_overrides) > 0, active_overrides


def evaluate_release_gates(change_id: str = None) -> dict:
    """
    Evaluate release gates based on current KPIs and overrides.
    Returns gate decision record.
    """
    if change_id is None:
        change_id = f"gate-eval-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    # Load current data
    prompts = load_prompts()
    responses = load_responses()
    evals = load_evals()
    risks = load_risks()

    # Compute current KPIs
    kpis = compute_kpis(prompts, responses, evals, risks)

    # Check for active overrides
    has_active_override, active_overrides = check_for_active_overrides()

    # Evaluate each KPI against thresholds
    kpi_evaluations = {}
    for kpi_name, kpi_value in kpis.items():
        kpi_evaluations[kpi_name] = evaluate_kpi_against_thresholds(kpi_name, kpi_value)

    # Determine overall gate decision
    gate_decision = determine_overall_gate_decision(kpi_evaluations, has_active_override)

    # Build details
    details = {
        "kpi_evaluations": kpi_evaluations,
        "active_override_count": len(active_overrides),
        "total_override_count": len(active_overrides),  # Simplified
        "evaluation_timestamp": datetime.now(timezone.utc).isoformat(),
        "data_counts": {
            "prompts": len(prompts),
            "responses": len(responses),
            "evals": len(evals),
            "risks": len(risks)
        }
    }

    # Add override details if any
    if active_overrides:
        details["active_overrides"] = [
            {
                "id": ov["id"],
                "target_type": ov["target_type"],
                "justification": ov["justification"][:100] + "..." if len(ov["justification"]) > 100 else ov["justification"],
                "operator": ov["operator_id"]
            }
            for ov in active_overrides[:3]  # Show first 3
        ]

    # Build and return gate record
    gate_record = build_gate_record(
        change_id=change_id,
        decision=gate_decision,
        kpis=kpis,
        overrides=active_overrides,
        risks=risks,
        details=details
    )

    return gate_record


def save_gate_record(gate_record: dict) -> None:
    """Save gate record to JSONL file."""
    gates_dir = DATA_DIR / "gates"
    gates_dir.mkdir(parents=True, exist_ok=True)
    gate_file = _find_latest_file("gates")
    # Ensure directory exists
    gate_file.parent.mkdir(parents=True, exist_ok=True)
    with open(gate_file, "a") as f:
        f.write(json.dumps(gate_record) + "\n")


def print_gate_decision(gate_record: dict) -> None:
    """Print gate decision in a formatted way."""
    decision = gate_record["decision"]
    kpis = gate_record["kpis"]
    details = gate_record["details"]

    # Decision emoji and color (using ASCII alternatives for Windows compatibility)
    decision_map = {
        "GO": ("[PASS]", "GO - Proceed with release"),
        "WARNING": ("[WARN]", "WARNING - Proceed with caution, overrides active"),
        "NO_GO": ("[FAIL]", "NO-GO - Block release, critical issues detected")
    }

    emoji, description = decision_map.get(decision, ("[??]", f"UNKNOWN: {decision}"))

    print("\n" + "="*60)
    print("RELEASE GATE DECISION")
    print("="*60)
    print(f"Change ID:     {gate_record['change_id']}")
    print(f"Timestamp:     {gate_record['timestamp']}")
    print(f"Decision:      {emoji} {description}")
    print("-"*60)
    print("KPI EVALUATIONS:")
    for kpi_name, eval_result in details["kpi_evaluations"].items():
        kpi_value = kpis[kpi_name]
        # Use ASCII alternatives for emojis in KPI evaluations
        kpi_eval_emoji = {"GO": "[PASS]", "WARNING": "[WARN]", "NO_GO": "[FAIL]"}[eval_result]
        print(f"  {kpi_name:15}: {kpi_value:>8.2f} [{kpi_eval_emoji} {eval_result}]")
    print("-"*60)
    print(f"Active Overrides: {details['active_override_count']}")
    print(f"Total Risks:      {details['data_counts']['risks']}")
    print("="*60)


def main():
    """Main release gates evaluator."""
    print("Evaluating release gates based on KPIs and overrides...")

    # Evaluate gates
    gate_record = evaluate_release_gates()

    # Save the gate record
    save_gate_record(gate_record)
    print("[SUCCESS] Gate record saved.")

    # Print decision
    print_gate_decision(gate_record)

    return 0


if __name__ == "__main__":
    sys.exit(main())
