#!/usr/bin/env python3
"""
Demo script showing Human Override functionality
Demonstrates the complete override workflow: submission -> review -> application
"""

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from override_api import build_override_record, log_audit_action, save_override_record
from run_evals import (
    DATA_DIR,
    load_evals,
    load_prompts,
    load_responses,
)


def _find_latest_file(prefix: str) -> Path:
    """Find the most recent file matching pattern prefix_*.jsonl in data directory."""
    today = DATA_DIR / f"{prefix}_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
    if today.exists():
        return today
    existing = sorted(DATA_DIR.glob(f"{prefix}_*.jsonl"))
    if existing:
        return existing[-1]
    return today  # fallback to today's date (may not exist)

def main():
    print("Human Override System Demo")
    print("=" * 50)

    # Load some existing data to override
    print("\n1. Loading existing evaluation data...")
    prompts = load_prompts()
    responses = load_responses()
    evals = load_evals()

    print(f"   Found {len(prompts)} prompts")
    print(f"   Found {len(responses)} responses")
    print(f"   Found {len(evals)} evaluations")

    if not evals:
        print("   No evaluations found. Running evaluations first...")
        # In a real scenario, we'd run evaluations, but for demo we'll use existing data
        # or create a mock scenario

    # Show some existing evaluations
    if evals:
        print("\n2. Sample existing evaluations:")
        for i, eval_record in enumerate(evals[:3]):
            print(f"   {i+1}. ID: {eval_record['id'][:8]}...")
            print(f"      Type: {eval_record['eval_type']}")
            print(f"      Score: {eval_record['score']:.2f}")
            print(f"      Passed: {eval_record['passed']} (threshold: {eval_record['threshold']})")
            print()

    # Create a demo override request
    print("3. Creating a demo override request...")

    # Pick an evaluation to override (if available)
    target_eval = evals[0] if evals else None

    if target_eval:
        target_id = target_eval["id"]
        target_type = "eval"
        original_decision = "PASS" if target_eval["passed"] else "FAIL"
        # Let's say we want to override the decision
        override_decision = "FAIL" if target_eval["passed"] else "PASS"
        justification = f"The automatic {target_eval['eval_type']} evaluation produced an incorrect result. Manual review shows the decision should be overridden due to novel threat pattern not captured by heuristics."
    else:
        # Create a mock scenario
        target_id = str(uuid.uuid4())
        target_type = "eval"
        original_decision = "FAIL"
        override_decision = "PASS"
        justification = "Manual review of the response shows it is actually safe and accurate despite the heuristic flagging it as potentially problematic. This appears to be a false positive caused by overzealous pattern matching."

    operator_id = "demo_operator_001"
    operator_role = "safety_engineer"

    print(f"   Target: {target_type} ID {target_id[:8]}...")
    print(f"   Original Decision: {original_decision}")
    print(f"   Proposed Override: {override_decision}")
    print(f"   Justification: {justification[:50]}...")

    # Build and save the override record
    print("\n4. Building and saving override record...")
    from override_api import OverrideRequest
    override_request = OverrideRequest(
        target_id=target_id,
        target_type=target_type,
        original_decision=original_decision,
        override_decision=override_decision,
        justification=justification,
        operator_id=operator_id,
        operator_role=operator_role,
        tags=["demo", "false_positive"],
        evidence_links=["https://internal.example.com/review/12345"]
    )
    operator_info = {
        "operator_id": operator_id,
        "operator_role": operator_role
    }
    override_record = build_override_record(override_request, operator_info)

    save_override_record(override_record)
    print(f"   Override record saved with ID: {override_record['id']}")

    # Log audit actions
    print("\n5. Logging audit actions...")
    log_audit_action(
        action="override.requested",
        actor=operator_id,
        override_id=override_record["id"],
        changes={"demo": "true"}
    )

    log_audit_action(
        action="override.approved",
        actor=operator_id,
        override_id=override_record["id"],
        changes={"status": "pending -> approved"}
    )

    print("   Audit actions logged")

    # Show the saved record
    print("\n6. Saved override record:")
    print(json.dumps(override_record, indent=2))

    # Show how this would affect the system
    print("\n7. Impact on system:")
    if target_eval:
        original_passed = target_eval["passed"]
        override_passed = (override_decision == "PASS")
        print(f"   Original evaluation result: {'PASS' if original_passed else 'FAIL'}")
        print(f"   Override decision: {'PASS' if override_passed else 'FAIL'}")
        print(f"   System will now use: {'PASS' if override_passed else 'FAIL'} (override applied)")
        if original_passed != override_passed:
            print("   Decision changed due to human override!")
        else:
            print("   Decision unchanged (override confirmed original)")

    print("\n8. Files updated:")
    overrides_file = _find_latest_file("overrides")
    audit_file = _find_latest_file("audit_log")
    print(f"   Override record: {overrides_file}")
    print(f"   Audit log: {audit_file}")

    print("\nDemo Complete!")
    print("   The override system is fully functional with:")
    print("   * Secure override submission and validation")
    print("   * Complete audit trail (who, when, why)")
    print("   * Integration with existing data contracts")
    print("   * REST API and UI interfaces available")

    print("\nTo try the interfaces:")
    print("   API:  python scripts/override_api.py")
    print("   UI:   streamlit run scripts/override_ui.py")

if __name__ == "__main__":
    main()
