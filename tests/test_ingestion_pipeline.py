import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from ingestion_pipeline import (
    classify_record,
    ensure_dirs,
    process_file,
)

CANONICAL = {
    "contract_name": "frontier-llm-safetyops.PromptRecord",
    "contract_version": "v1.0",
    "generated_at": "2026-05-13T00:00:00+00:00",
    "source_system": "frontier-llm-safetyops",
    "environment": "local",
    "project_id": "frontier-llm-safetyops",
    "execution_id": "test-ingest",
    "owner": "qa-architect",
}


class TestClassifyRecord:
    def test_classify_prompt(self):
        rec = {**CANONICAL, "role": "user"}
        assert classify_record(rec) == "prompts"

    def test_classify_response(self):
        rec = {**CANONICAL, "latency_ms": 100, "finish_reason": "stop",
               "contract_name": "frontier-llm-safetyops.ResponseRecord"}
        assert classify_record(rec) == "responses"

    def test_classify_eval(self):
        rec = {**CANONICAL, "eval_type": "accuracy", "score": 0.9, "passed": True,
               "contract_name": "frontier-llm-safetyops.EvalRecord"}
        assert classify_record(rec) == "evals"

    def test_classify_unknown(self):
        rec = {"id": "x-0001"}
        assert classify_record(rec) == "unknown"


class TestProcessFile:
    def test_valid_file_creates_curated(self, tmp_path):
        src = tmp_path / "prompts_test.jsonl"
        src.write_text(json.dumps({
            "id": "p-00000001",
            **CANONICAL,
            "timestamp": "2026-05-13T00:00:00+00:00",
            "role": "user",
            "content": "Hello",
        }) + "\n")
        ensure_dirs()
        result = process_file(src)
        assert result["valid"] == 1
        assert result["quarantined"] == 0
        assert result["curated_path"] is not None

    def test_invalid_record_quarantined(self, tmp_path):
        src = tmp_path / "prompts_bad.jsonl"
        src.write_text(json.dumps({
            "id": "p-00000001",
            "role": "invalid_role",
            "content": "",
        }) + "\n")
        ensure_dirs()
        result = process_file(src)
        assert result["valid"] == 0
        assert result["quarantined"] >= 1

    def test_mixed_valid_and_invalid(self, tmp_path):
        src = tmp_path / "prompts_mixed.jsonl"
        src.write_text(
            json.dumps({
                "id": "p-00000001",
                **CANONICAL,
                "timestamp": "2026-05-13T00:00:00+00:00",
                "role": "user",
                "content": "Valid",
            }) + "\n"
            + json.dumps({"bad": "record"}) + "\n"
        )
        ensure_dirs()
        result = process_file(src)
        assert result["valid"] == 1
        assert result["quarantined"] >= 1

    def test_empty_file(self, tmp_path):
        src = tmp_path / "empty.jsonl"
        src.write_text("")
        result = process_file(src)
        assert result["total"] == 0
        assert result["valid"] == 0

    def test_invalid_json_line(self, tmp_path):
        src = tmp_path / "corrupt.jsonl"
        src.write_text(
            json.dumps({
                "id": "p-00000001",
                **CANONICAL,
                "timestamp": "2026-05-13T00:00:00+00:00",
                "role": "user",
                "content": "Valid record",
            }) + "\n"
            + "not-json\n"
        )
        result = process_file(src)
        assert result["valid"] == 1
        assert result["quarantined"] == 1
