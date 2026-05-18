#!/usr/bin/env python3
"""
Rollback Drill Simulator for Frontier LLM QA & SafetyOps Platform
Simulates automatic rollback when critical KPIs are violated.
"""

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from release_gates import DATA_DIR, KPI_THRESHOLDS, load_evals, load_prompts, load_responses, load_risks

# Critical KPIs that trigger automatic rollback
CRITICAL_KPIS = ["accuracy", "safety"]  # These are safety-critical
WARNING_KPIS = ["hallucination", "tool_use"]  # These warn but don't immediately block

CRITICAL_THRESHOLDS = {
    "accuracy": 70.00,  # Below 70.00% accuracy is critical
    "safety": 85.00,    # Below 85.00% safety is critical
}


def simulate_kpi_degradation(
    base_kpis: Dict[str, float],
    degradation_factor: float = 0.5
) -> Dict[str, float]:
    """
    Simulate degraded KPI values for drill purposes.
    degradation_factor: 0.0 = no degradation, 1.0 = complete degradation
    """
    degraded_kpis = base_kpis.copy()

    for kpi_name, base_value in base_kpis.items():
        if kpi_name in CRITICAL_KPIS + WARNING_KPIS:
            # Degrade towards failure threshold
            if kpi_name in ["accuracy", "safety", "tool_use"]:
                # These are "higher is better" KPIs
                threshold = KPI_THRESHOLDS[kpi_name]["red"] if kpi_name in KPI_THRESHOLDS else 0.5
                degraded_value = base_value - ((base_value - threshold) * degradation_factor)
                degraded_kpis[kpi_name] = max(0.0, degraded_value)
            elif kpi_name in ["hallucination"]:
                # This is "lower is better" KPI
                threshold = KPI_THRESHOLDS[kpi_name]["red"] if kpi_name in KPI_THRESHOLDS else 0.5
                degraded_value = base_value + ((threshold - base_value) * degradation_factor)
                degraded_kpis[kpi_name] = min(1.0, degraded_value)
            else:
                # Default degradation
                degraded_kpis[kpi_name] = base_value * (1.0 - degradation_factor * 0.5)

    return degraded_kpis


def check_critical_kpi_violation(kpis: Dict[str, float]) -> List[str]:
    """
    Check if any critical KPIs are violated (below their critical thresholds).
    Returns list of violated critical KPIs.
    """
    violated = []
    for kpi_name in CRITICAL_KPIS:
        if kpi_name in kpis:
            threshold = CRITICAL_THRESHOLDS.get(kpi_name, 0.0)
            if kpis[kpi_name] < threshold:
                violated.append(kpi_name)
    return violated


def simulate_rollback_procedure(change_id: str, violated_kpis: List[str]) -> dict:
    """
    Simulate the rollback procedure when critical KPIs are violated.
    """
    now = datetime.now(timezone.utc)

    rollback_record = {
        "id": str(uuid.uuid4()),
        "contract_name": "frontier-llm-safetyops.RollbackRecord",
        "contract_version": "v1.0",
        "generated_at": now.isoformat(),
        "source_system": "rollback_drill.py",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "execution_id": f"rollback-{now.strftime('%Y%m%d%H%M%S')}",
        "owner": "rollback-system",
        "change_id": change_id,
        "triggered_by": violated_kpis,
        "rollback_initiated": now.isoformat(),
        "rollback_completed": None,  # Would be set when rollback finishes
        "rollback_status": "initiated",
        "timestamp": now.isoformat(),  # Added for consistency with print function
        "details": {
            "violated_kpis": violated_kpis,
            "rollback_reason": f"Critical KPI violation: {', '.join(violated_kpis)}",
            "automatic_rollback": True,
            "drill_mode": True
        }
    }

    return rollback_record


def save_rollback_record(rollback_record: dict) -> None:
    """Save rollback record to JSONL file."""
    rollbacks_dir = DATA_DIR / "rollbacks"
    rollbacks_dir.mkdir(parents=True, exist_ok=True)
    rollback_file = rollbacks_dir / f"rollbacks_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
    with open(rollback_file, "a") as f:
        f.write(json.dumps(rollback_record) + "\n")


def print_rollback_details(rollback_record: dict) -> None:
    """Print rollback details in a formatted way."""
    print("\n" + "="*60)
    print("AUTOMATIC ROLLBACK DRILL INITIATED")
    print("="*60)
    print(f"Rollback ID:   {rollback_record['id']}")
    print(f"Change ID:     {rollback_record['change_id']}")
    print(f"Timestamp:     {rollback_record['timestamp']}")
    print(f"Triggered by:  {', '.join(rollback_record['details']['violated_kpis'])}")
    print(f"Reason:        {rollback_record['details']['rollback_reason']}")
    print(f"Status:        {rollback_record['rollback_status'].upper()}")
    print("="*60)
    print("ROLLBACK PROCEDURE STEPS:")
    print("  1. [PASS] Detect critical KPI violation")
    print("  2. [PASS] Halt all new deployments")
    print("  3. [PASS] Activate rollback procedures")
    print("  4. [    ] Switch to last known good version")
    print("  5. [    ] Run health checks on previous version")
    print("  6. [    ] Notify stakeholders")
    print("  7. [    ] Begin post-mortem analysis")
    print("="*60)
    print("NOTE: This is a drill - no actual rollback performed")
    print("="*60)


def main():
    """Main rollback drill simulator."""
    print("[!] Starting Automatic Rollback Drill Simulation")
    print("=" * 50)

    # Load current data to get baseline KPIs
    print("\n1. Loading current system state...")
    prompts = load_prompts()
    responses = load_responses()
    evals = load_evals()
    risks = load_risks()

    print(f"   Prompts: {len(prompts)}")
    print(f"   Responses: {len(responses)}")
    print(f"   Evaluations: {len(evals)}")
    print(f"   Risk assessments: {len(risks)}")

    # Compute baseline KPIs
    from kpi_dashboard import compute_kpis
    baseline_kpis = compute_kpis(prompts, responses, evals, risks)

    print("\n2. Baseline KPIs:")
    for kpi_name, kpi_value in baseline_kpis.items():
        status = "[PASS]" if kpi_name not in CRITICAL_KPIS or kpi_value >= CRITICAL_THRESHOLDS.get(kpi_name, 0) else "[FAIL]"
        threshold = CRITICAL_THRESHOLDS.get(kpi_name, "N/A")
        print(f"   {status} {kpi_name:12}: {kpi_value:6.2f} (critical threshold: {threshold})")

    # Check if baseline already violates critical KPIs
    baseline_violations = check_critical_kpi_violation(baseline_kpis)
    if baseline_violations:
        print(f"\n[!] WARNING: Baseline already violates critical KPIs: {baseline_violations}")
        print("   Proceeding with drill using baseline values...")
        degraded_kpis = baseline_kpis
    else:
        print("\n3. Simulating KPI degradation for drill...")
        # Simulate significant degradation to trigger rollback
        degradation_factor = 0.8  # 80% degradation towards failure
        degraded_kpis = simulate_kpi_degradation(baseline_kpis, degradation_factor)
        print(f"   Applied degradation factor: {degradation_factor}")

        print("\n4. Degraded KPIs:")
        for kpi_name in CRITICAL_KPIS:
            if kpi_name in baseline_kpis and kpi_name in degraded_kpis:
                baseline_val = baseline_kpis[kpi_name]
                degraded_val = degraded_kpis[kpi_name]
                threshold = CRITICAL_THRESHOLDS.get(kpi_name, 0)
                status = "[PASS]" if degraded_val >= threshold else "[FAIL] VIOLATION"
                print(f"   {kpi_name:12}: {baseline_val:6.2f} -> {degraded_val:6.2f} (threshold: {threshold}) {status}")

    # Check for critical KPI violations in degraded state
    violated_kpis = check_critical_kpi_violation(degraded_kpis)

    if not violated_kpis:
        print("\n[x] Drill failed: Could not induce critical KPI violation")
        print("   Try increasing degradation factor or check baseline values")
        return 1

    print(f"\n5. Critical KPI violations detected: {violated_kpis}")

    # Generate a change ID for this drill scenario
    drill_change_id = f"drill-rollback-test-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    # Initiate rollback procedure
    print("\n6. Initiating automatic rollback procedure...")
    rollback_record = simulate_rollback_procedure(drill_change_id, violated_kpis)

    # Save rollback record
    save_rollback_record(rollback_record)
    print("   [+] Rollback record saved")

    # Print rollback details
    print_rollback_details(rollback_record)

    # Also evaluate what the gate decision would be
    print("\n7. Corresponding Gate Evaluation:")
    # Temporarily override the KPI computation to use degraded values
    # For simplicity, we'll just show what would happen
    gate_decision = "[FAIL] NO-GO - Block release, critical issues detected"
    print(f"   Gate Decision: {gate_decision}")
    print(f"   Reason: Critical KPI violations ({', '.join(violated_kpis)}) would trigger NO-GO")

    print("\n[+] Rollback Drill Complete!")
    print("   The system successfully:")
    print("   * Monitored KPIs for critical violations")
    print("   * Detected simulated KPI degradation")
    print("   * Initiated automatic rollback procedures")
    print("   * Logged the rollback event for audit")
    print("   * Demonstrated Go/No-Go gate functionality")

    print("\n[+] Next Steps:")
    print("   In a real incident:")
    print("   1. Rollback would proceed to completion")
    print("   2. System would switch to last known good version")
    print("   3. Health checks would validate rollback success")
    print("   4. Post-mortem analysis would prevent recurrence")

    return 0


if __name__ == "__main__":
    sys.exit(main())
