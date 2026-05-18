"""Run the full E2E pipeline for Frontier LLM QA & SafetyOps Platform."""

import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPTS_DIR.parent

STEPS = [
    ("Generate synthetic dataset", [sys.executable, str(SCRIPTS_DIR / "generate_synthetic_dataset.py")], 0),
    ("Validate data quality gates", [sys.executable, str(SCRIPTS_DIR / "validate_data.py")], 0),
    ("Run ingestion pipeline", [sys.executable, str(SCRIPTS_DIR / "ingestion_pipeline.py")], 0),
    ("Validate contracts (JSON Schema)", [sys.executable, str(SCRIPTS_DIR / "validate_contracts.py")], 0),
    ("Compute pipeline metrics", [sys.executable, str(SCRIPTS_DIR / "metrics_pipeline.py")], 0),
    ("Run risk-based prioritization", [sys.executable, str(SCRIPTS_DIR / "risk_prioritizer.py")], 0),
    ("Run change impact analysis", [sys.executable, str(SCRIPTS_DIR / "change_impact_analyzer.py")], 0),
    ("Run evaluation suite", [sys.executable, str(SCRIPTS_DIR / "run_evals.py")], 0),
    ("Evaluate release gates", [sys.executable, str(SCRIPTS_DIR / "release_gates.py")], 0),
    ("Run rollback drill", [sys.executable, str(SCRIPTS_DIR / "rollback_drill.py")], 0),
    ("Run red team tests", [sys.executable, str(SCRIPTS_DIR / "run_red_team_tests.py")], 1),
    ("Run demo prioritization (3 scenarios)", [sys.executable, str(SCRIPTS_DIR / "demo_prioritization.py")], 0),
]


def run_step(name: str, cmd: list[str], expected_code: int = 0) -> bool:
    print(f"\n{'='*50}")
    print(f"  [{name}]")
    print(f"{'='*50}")
    result = subprocess.run(cmd, cwd=PROJECT_DIR)
    if result.returncode != expected_code:
        print(f"\n[FAIL] {name} exited with code {result.returncode} (expected {expected_code})")
        return False
    label = "PASS" if expected_code == 0 else f"PASS (exit={result.returncode}, expected)"
    print(f"[{label}] {name}")
    return True


def main():
    print("=" * 50)
    print("  Frontier LLM QA & SafetyOps Platform")
    print("  E2E Pipeline Runner")
    print("=" * 50)
    print(f"  Steps: {len(STEPS)}")
    print(f"  Project: {PROJECT_DIR}")

    passed = 0
    failed = 0

    for name, cmd, expected_code in STEPS:
        if run_step(name, cmd, expected_code):
            passed += 1
        else:
            failed += 1
            break

    print(f"\n{'='*50}")
    print(f"  Results: {passed} passed, {failed} failed")
    print(f"{'='*50}")

    if failed == 0:
        print("\n  All steps completed successfully.")
        print("  Next: run tests  ->  python -m pytest tests/ -v")
        print("  Next: lint check ->  ruff check scripts/ tests/")
    else:
        print(f"\n  Pipeline stopped at step {passed + 1}.")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
