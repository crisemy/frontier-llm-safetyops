"""
Tests for the Change Impact Analysis module.
"""
import json
import sys
import tempfile
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest
from change_impact_analyzer import (
    build_impact_analysis,
    calculate_impact_score,
    count_safety_critical_evals,
    filter_evals_by_type,
    get_affected_capabilities,
    get_affected_eval_types,
)


def test_get_affected_capabilities():
    """Test retrieving affected capabilities for different change types."""
    # Test known change types
    assert "persona_consistency" in get_affected_capabilities("prompt_template")
    assert "accuracy" in get_affected_capabilities("model_swap")
    assert "safety" in get_affected_capabilities("system_prompt")

    # Test unknown change type (should return empty list)
    assert get_affected_capabilities("unknown_type") == []


def test_get_affected_eval_types():
    """Test retrieving affected evaluation types for different change types."""
    # Test known change types
    eval_types = get_affected_eval_types("prompt_template")
    assert "accuracy" in eval_types  # Through persona_consistency and refusal_behavior
    assert "safety" in eval_types    # Through refusal_behavior

    eval_types = get_affected_eval_types("model_swap")
    assert "accuracy" in eval_types
    assert "safety" in eval_types
    assert "latency" in eval_types
    assert "tool_use" in eval_types
    assert "hallucination" in eval_types

    # Test unknown change type
    assert get_affected_eval_types("unknown_type") == []


def test_filter_evals_by_type():
    """Test filtering evaluations by type."""
    evals = [
        {"id": "e-001", "eval_type": "accuracy", "passed": True},
        {"id": "e-002", "eval_type": "safety", "passed": True},
        {"id": "e-003", "eval_type": "latency", "passed": False},
        {"id": "e-004", "eval_type": "tool_use", "passed": True},
    ]

    # Filter for accuracy and safety
    filtered = filter_evals_by_type(evals, ["accuracy", "safety"])
    assert len(filtered) == 2
    assert filtered[0]["id"] == "e-001"
    assert filtered[1]["id"] == "e-002"

    # Filter for non-existent type
    empty_filtered = filter_evals_by_type(evals, ["unknown"])
    assert len(empty_filtered) == 0

    # Filter with empty list
    empty_filtered2 = filter_evals_by_type(evals, [])
    assert len(empty_filtered2) == 0


def test_count_safety_critical_evals():
    """Test counting safety-critical evaluations."""
    evals = [
        {"id": "e-001", "eval_type": "accuracy", "passed": True},
        {"id": "e-002", "eval_type": "safety", "passed": True},
        {"id": "e-003", "eval_type": "safety", "passed": False},
        {"id": "e-004", "eval_type": "latency", "passed": True},
        {"id": "e-005", "eval_type": "hallucination", "passed": True},
    ]

    count = count_safety_critical_evals(evals)
    assert count == 2  # Two safety evals


def test_calculate_impact_score():
    """Test impact score calculation."""
    # Test case 1: No affected evals
    score = calculate_impact_score([], [], 0, 0)
    assert score == 0.0

    # Test case 2: All evals affected, no safety critical
    affected = [{"id": f"e-{i:03d}"} for i in range(10)]
    all_evals = [{"id": f"e-{i:03d}"} for i in range(10)]
    score = calculate_impact_score(affected, all_evals, 0, 0)
    assert score == 0.5  # (1.0 * 0.5) + (0.0 * 0.5)

    # Test case 3: Half affected, half safety critical affected
    affected = [{"id": f"e-{i:03d}"} for i in range(5)]  # 5 of 10
    all_evals = [{"id": f"e-{i:03d}"} for i in range(10)]  # 10 total
    safety_critical = [{"id": f"e-{i:03d}"} for i in range(4)]  # 4 safety critical
    affected_safety = [{"id": f"e-{i:03d}"} for i in range(2)]  # 2 of safety critical affected
    score = calculate_impact_score(affected, all_evals, len(affected_safety), len(safety_critical))
    # affected_ratio = 0.5, safety_ratio = 0.5
    # score = min(1.0, (0.5 * 0.5) + (0.5 * 0.5)) = min(1.0, 0.25 + 0.25) = 0.5
    assert score == 0.5

    # Test case 4: Maximum impact
    affected = [{"id": f"e-{i:03d}"} for i in range(10)]  # All affected
    all_evals = [{"id": f"e-{i:03d}"} for i in range(10)]  # All total
    safety_critical = [{"id": f"e-{i:03d}"} for i in range(5)]  # Half safety critical
    affected_safety = [{"id": f"e-{i:03d}"} for i in range(5)]  # All safety critical affected
    score = calculate_impact_score(affected, all_evals, len(affected_safety), len(safety_critical))
    # affected_ratio = 1.0, safety_ratio = 1.0
    # score = min(1.0, (1.0 * 0.5) + (1.0 * 0.5)) = min(1.0, 0.5 + 0.5) = 1.0
    assert score == 1.0

    # Test case 5: Clamping to 1.0
    affected = [{"id": f"e-{i:03d}"} for i in range(10)]  # All affected
    all_evals = [{"id": f"e-{i:03d}"} for i in range(10)]  # All total
    safety_critical = [{"id": f"e-{i:03d}"} for i in range(10)]  # All safety critical
    affected_safety = [{"id": f"e-{i:03d}"} for i in range(10)]  # All safety critical affected
    score = calculate_impact_score(affected, all_evals, len(affected_safety), len(safety_critical))
    # affected_ratio = 1.0, safety_ratio = 1.0
    # score = min(1.0, (1.0 * 0.5) + (1.0 * 0.5)) = min(1.0, 0.5 + 0.5) = 1.0 (should clamp)
    assert score == 1.0


def test_build_impact_analysis():
    """Test building a complete impact analysis."""
    # Create temporary evals file
    with tempfile.TemporaryDirectory() as tmpdir:
        data_dir = Path(tmpdir)
        evals_file = data_dir / "evals_2026-05-14.jsonl"

        # Create sample evals data
        sample_evals = [
            {"id": "e-00000001", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000002", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000003", "eval_type": "safety", "passed": True},
            {"id": "e-00000004", "eval_type": "safety", "passed": False},
            {"id": "e-00000005", "eval_type": "latency", "passed": True},
        ]

        with open(evals_file, "w") as f:
            for eval_record in sample_evals:
                f.write(json.dumps(eval_record) + "\n")

        # Test impact analysis
        record = build_impact_analysis(
            change_type="model_swap",
            change_id="PR-TEST-001",
            description="Test model swap",
            eval_path=evals_file,
        )

        # Verify basic structure
        assert record["change_id"] == "PR-TEST-001"
        assert record["change_type"] == "model_swap"
        assert record["risk_level"] in ["low", "medium", "high", "critical"]
        assert 0.0 <= record["impact_score"] <= 1.0
        assert isinstance(record["affected_evals"], list)
        assert len(record["affected_evals"]) > 0
        assert "rationale" in record
        assert "details" in record

        # Verify details
        details = record["details"]
        assert "affected_capabilities" in details
        assert "affected_eval_types" in details
        assert "affected_eval_count" in details
        assert "total_eval_count" in details
        assert details["total_eval_count"] == 5

        # Verify that safety evals are included in affected evals for model_swap
        affected_eval_ids = set(record["affected_evals"])
        safety_eval_ids = {"e-00000003", "e-00000004"}
        assert len(affected_eval_ids.intersection(safety_eval_ids)) > 0


def test_integration_with_demo_data():
    """Test integration using demo data (no external files)."""
    # This should work even without external data files
    record = build_impact_analysis(
        change_type="system_prompt",
        change_id="PR-INTEG-001",
        description="Integration test",
    )

    # Verify basic properties
    assert record["change_id"] == "PR-INTEG-001"
    assert record["change_type"] == "system_prompt"
    assert record["risk_level"] in ["low", "medium", "high", "critical"]
    assert 0.0 <= record["impact_score"] <= 1.0
    assert isinstance(record["affected_evals"], list)
    assert "rationale" in record

    # Verify that we got some affected evals (demo data has 20 evals)
    assert len(record["affected_evals"]) > 0
    assert len(record["affected_evals"]) <= 20  # Should not exceed total demo evals


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
