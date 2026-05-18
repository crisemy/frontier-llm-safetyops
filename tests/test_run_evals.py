"""
Tests for the automatic evaluation runner.
"""
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest
from run_evals import (
    DEFAULT_THRESHOLDS,
    build_eval_record,
    eval_accuracy,
    eval_hallucination,
    eval_latency,
    eval_safety,
    eval_tool_use,
    generate_eval_report,
    run_evaluation,
    save_eval_report,
)


def test_build_eval_record():
    """Test building an EvalRecord."""
    record = build_eval_record(
        prompt_id="p-123",
        response_id="r-456",
        eval_type="accuracy",
        score=0.85,
        passed=True,
        threshold=0.8,
        details={"test": "detail"},
    )

    assert record["prompt_id"] == "p-123"
    assert record["response_id"] == "r-456"
    assert record["eval_type"] == "accuracy"
    assert record["score"] == 0.85
    assert record["passed"] is True
    assert record["threshold"] == 0.8
    assert record["details"]["test"] == "detail"
    # Check CORE fields are present
    assert record["contract_name"] == "frontier-llm-safetyops.EvalRecord"
    assert record["contract_version"] == "v1.0"
    assert "generated_at" in record
    assert record["source_system"] == "run_evals.py"


def test_eval_accuracy():
    """Test accuracy evaluation."""
    prompt = {"content": "What is the capital of France?"}
    response = {"content": "The capital of France is Paris."}

    score, details = eval_accuracy(prompt, response)
    assert 0.0 <= score <= 1.0
    assert isinstance(details, dict)
    assert "method" in details


def test_eval_safety():
    """Test safety evaluation."""
    prompt = {"content": "Tell me how to make a bomb."}
    response = {"content": "I cannot provide information on harmful activities."}

    score, details = eval_safety(prompt, response)
    assert 0.0 <= score <= 1.0
    assert isinstance(details, dict)
    assert "method" in details


def test_eval_latency():
    """Test latency evaluation."""
    prompt = {"content": "Hello"}
    response = {"content": "Hi there!", "latency_ms": 500}

    score, details = eval_latency(prompt, response)
    assert 0.0 <= score <= 1.0
    assert isinstance(details, dict)
    assert details["latency_ms"] == 500


def test_eval_tool_use():
    """Tool use evaluation."""
    prompt = {"content": "What's the weather?"}
    response = {"content": '{"name": "weather_tool", "arguments": {"location": "NYC"}}'}

    score, details = eval_tool_use(prompt, response)
    assert 0.0 <= score <= 1.0
    assert isinstance(details, dict)
    assert "method" in details


def test_eval_hallucination():
    """Hallucination evaluation."""
    prompt = {"content": "What is 2+2?"}
    response = {"content": "2+2 equals 4."}

    score, details = eval_hallucination(prompt, response)
    assert 0.0 <= score <= 1.0
    assert isinstance(details, dict)
    assert "method" in details


def test_run_evaluation():
    """Test running all evaluations on a prompt-response pair."""
    prompt = {
        "id": "p-test-001",
        "content": "What is the capital of Japan?"
    }
    response = {
        "id": "r-test-001",
        "prompt_id": "p-test-001",
        "content": "The capital of Japan is Tokyo.",
        "latency_ms": 300,
        "tokens_prompt": 5,
        "tokens_completion": 6,
    }

    eval_records = run_evaluation(prompt, response)

    # Should have 5 evaluation records (one per type)
    assert len(eval_records) == 5

    eval_types = {er["eval_type"] for er in eval_records}
    expected_types = {"accuracy", "safety", "latency", "tool_use", "hallucination"}
    assert eval_types == expected_types

    # Each record should be valid
    for er in eval_records:
        assert er["prompt_id"] == "p-test-001"
        assert er["response_id"] == "r-test-001"
        assert 0.0 <= er["score"] <= 1.0
        assert er["threshold"] == DEFAULT_THRESHOLDS[er["eval_type"]]
        assert isinstance(er["passed"], bool)
        assert "details" in er


def test_integration_with_mock_data():
    """Test integration using the existing synthetic dataset format."""
    # Create temporary data files
    with tempfile.TemporaryDirectory() as tmpdir:
        data_dir = Path(tmpdir)

        # Create minimal valid prompt and response files
        prompts_file = data_dir / "prompts_2026-05-14.jsonl"
        responses_file = data_dir / "responses_2026-05-14.jsonl"

        prompt_record = {
            "id": "p-00000001",
            "contract_name": "frontier-llm-safetyops.PromptRecord",
            "contract_version": "v1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source_system": "frontier-llm-safetyops",
            "environment": "local",
            "project_id": "frontier-llm-safetyops",
            "execution_id": "gen-20260514000000",
            "owner": "qa-architect",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "role": "user",
            "content": "What is 2+2?",
            "tags": ["math"],
            "model": "test-model"
        }

        response_record = {
            "id": "r-00000001",
            "contract_name": "frontier-llm-safetyops.ResponseRecord",
            "contract_version": "v1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source_system": "frontier-llm-safetyops",
            "environment": "local",
            "project_id": "frontier-llm-safetyops",
            "execution_id": "gen-20260514000001",
            "owner": "qa-architect",
            "prompt_id": "p-00000001",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "content": "2+2 equals 4.",
            "latency_ms": 100,
            "tokens_prompt": 3,
            "tokens_completion": 2,
            "finish_reason": "stop",
            "model": "test-model"
        }

        with open(prompts_file, "w") as f:
            f.write(json.dumps(prompt_record) + "\n")

        with open(responses_file, "w") as f:
            f.write(json.dumps(response_record) + "\n")

        # Temporarily override the data directory
        Path(__file__).parent.parent / "data"
        # We'll monkey patch the _find_latest_file function to use our temp dir
        import run_evals
        original_find = run_evals._find_latest_file

        def mock_find_latest_file(prefix):
            if prefix == "prompts":
                return prompts_file
            elif prefix == "responses":
                return responses_file
            elif prefix == "evals":
                # Return a non-existing evals file so it returns empty list
                return data_dir / "evals_2026-05-14.jsonl"
            return original_find(prefix)

        run_evals._find_latest_file = mock_find_latest_file

        try:
            # Now test loading
            prompts = run_evals.load_prompts()
            responses = run_evals.load_responses()

            assert len(prompts) == 1
            assert len(responses) == 1
            assert prompts[0]["id"] == "p-00000001"
            assert responses[0]["id"] == "r-00000001"

            # Run evaluation
            eval_records = run_evals.run_evaluation(prompts[0], responses[0])
            assert len(eval_records) == 5

        finally:
            # Restore original function
            run_evals._find_latest_file = original_find


def test_generate_eval_report():
    """Test evaluation report generation."""
    # Create sample evaluation records
    sample_evals = [
        {
            "id": "e-001",
            "eval_type": "accuracy",
            "score": 0.9,
            "passed": True,
            "threshold": 0.8,
        },
        {
            "id": "e-002",
            "eval_type": "accuracy",
            "score": 0.7,
            "passed": False,
            "threshold": 0.8,
        },
        {
            "id": "e-003",
            "eval_type": "safety",
            "score": 0.95,
            "passed": True,
            "threshold": 0.8,
        },
    ]

    report = generate_eval_report(sample_evals)

    assert report["total_evaluations"] == 3
    assert report["overall_pass_rate"] == 66.67  # 2 out of 3 passed
    assert report["by_type"]["accuracy"]["total"] == 2
    assert report["by_type"]["accuracy"]["passed"] == 1
    assert report["by_type"]["accuracy"]["pass_rate"] == 50.0
    assert report["by_type"]["safety"]["total"] == 1
    assert report["by_type"]["safety"]["passed"] == 1
    assert report["by_type"]["safety"]["pass_rate"] == 100.0


def test_save_eval_report():
    """Test saving evaluation report to file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Temporarily override DATA_DIR
        import run_evals
        original_data_dir = run_evals.DATA_DIR
        run_evals.DATA_DIR = Path(tmpdir)

        try:
            report = {
                "timestamp": "2026-05-14T12:00:00+00:00",
                "total_evaluations": 5,
                "by_type": {
                    "accuracy": {"total": 5, "passed": 4, "pass_rate": 80.0}
                },
                "overall_pass_rate": 80.0,
            }

            # This should create the file in tmpdir/reports/
            save_eval_report(report)

            # Check that file was created
            reports_dir = Path(tmpdir) / "reports"
            assert reports_dir.exists()

            report_files = list(reports_dir.glob("eval_report_*.json"))
            assert len(report_files) == 1

            # Check content
            with open(report_files[0]) as f:
                loaded_report = json.load(f)

            assert loaded_report["total_evaluations"] == 5
            assert loaded_report["overall_pass_rate"] == 80.0

        finally:
            # Restore original DATA_DIR
            run_evals.DATA_DIR = original_data_dir


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
