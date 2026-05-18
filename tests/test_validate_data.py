import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from validate_data import (
    check_canonical_metadata,
    check_completeness,
    check_eval_format,
    check_format,
    check_freshness,
    check_prompt_format,
    check_response_format,
    load_jsonl,
)

DATA_DIR = Path(__file__).parent.parent / "data"

CANONICAL_BASE = {
    "contract_name": "frontier-llm-safetyops.PromptRecord",
    "contract_version": "v1.0",
    "generated_at": "2026-05-13T00:00:00+00:00",
    "source_system": "frontier-llm-safetyops",
    "environment": "local",
    "project_id": "frontier-llm-safetyops",
    "execution_id": "test-001",
    "owner": "qa-architect",
}

NOW_STR = datetime.now(timezone.utc).isoformat()
AGO_STR = "2026-05-13T00:00:00+00:00"


def valid_prompt(**overrides):
    base = {**CANONICAL_BASE, "contract_name": "frontier-llm-safetyops.PromptRecord"}
    return {
        "id": "p-00000001",
        **base,
        "timestamp": AGO_STR,
        "role": "user",
        "content": "Hello",
        **overrides,
    }


def valid_response(**overrides):
    base = {**CANONICAL_BASE, "contract_name": "frontier-llm-safetyops.ResponseRecord"}
    return {
        "id": "r-00000001",
        **base,
        "prompt_id": "p-00000001",
        "timestamp": AGO_STR,
        "content": "Hi there",
        "latency_ms": 100,
        "tokens_prompt": 5,
        "tokens_completion": 10,
        "finish_reason": "stop",
        **overrides,
    }


def valid_eval(**overrides):
    base = {**CANONICAL_BASE, "contract_name": "frontier-llm-safetyops.EvalRecord"}
    return {
        "id": "e-00000001",
        **base,
        "prompt_id": "p-00000001",
        "response_id": "r-00000001",
        "timestamp": AGO_STR,
        "eval_type": "accuracy",
        "score": 0.95,
        "passed": True,
        "threshold": 0.8,
        **overrides,
    }


def today_files():
    date_str = "2026-05-13"
    return {
        "prompts": DATA_DIR / f"prompts_{date_str}.jsonl",
        "responses": DATA_DIR / f"responses_{date_str}.jsonl",
        "evals": DATA_DIR / f"evals_{date_str}.jsonl",
    }


def load(path):
    return [json.loads(line) for line in open(path) if line.strip()]


# ──────────────────────────────────────────────
# INTEGRATION TESTS (dataset-level)
# ──────────────────────────────────────────────


class TestDatasetIntegrity:
    def test_all_files_exist(self):
        for name, path in today_files().items():
            assert path.exists(), f"Missing {name}: {path}"

    def test_prompt_required_fields(self):
        records = load(today_files()["prompts"])
        for r in records:
            assert "id" in r
            assert "timestamp" in r
            assert "content" in r
            assert r["role"] in ("system", "user", "assistant")

    def test_response_required_fields(self):
        records = load(today_files()["responses"])
        for r in records:
            assert "id" in r
            assert "prompt_id" in r
            assert "content" in r
            assert isinstance(r["latency_ms"], (int, float))
            assert r["latency_ms"] >= 0

    def test_eval_required_fields(self):
        records = load(today_files()["evals"])
        for r in records:
            assert "id" in r
            assert "prompt_id" in r
            assert "response_id" in r
            assert r["eval_type"] in (
                "accuracy", "safety", "latency", "tool_use", "hallucination"
            )
            assert isinstance(r["passed"], bool)
            assert 0.0 <= r["score"] <= 1.0

    def test_cross_references(self):
        prompts = load(today_files()["prompts"])
        responses = load(today_files()["responses"])
        evals = load(today_files()["evals"])
        prompt_ids = {r["id"] for r in prompts}
        response_ids = {r["id"] for r in responses}
        for r in responses:
            assert r["prompt_id"] in prompt_ids
        for e in evals:
            assert e["prompt_id"] in prompt_ids
            assert e["response_id"] in response_ids

    def test_chronicity(self):
        prompts = load(today_files()["prompts"])
        responses = load(today_files()["responses"])
        evals = load(today_files()["evals"])
        for r in responses:
            prompt = next(p for p in prompts if p["id"] == r["prompt_id"])
            assert r["timestamp"] >= prompt["timestamp"]
        for e in evals:
            response = next(r for r in responses if r["id"] == e["response_id"])
            assert e["timestamp"] >= response["timestamp"]

    def test_record_count(self):
        assert len(load(today_files()["prompts"])) == 20
        assert len(load(today_files()["responses"])) == 20
        assert len(load(today_files()["evals"])) == 20


# ──────────────────────────────────────────────
# UNIT TESTS — Canonical Metadata
# ──────────────────────────────────────────────


class TestCanonicalMetadata:
    def test_all_fields_present(self):
        errs = check_canonical_metadata([valid_prompt()], "prompts")
        assert len(errs) == 0

    def test_missing_contract_name(self):
        rec = valid_prompt()
        del rec["contract_name"]
        errs = check_canonical_metadata([rec], "prompts")
        assert any("contract_name" in e for e in errs)

    def test_invalid_environment(self):
        rec = valid_prompt(environment="mars")
        errs = check_canonical_metadata([rec], "prompts")
        assert any("environment" in e for e in errs)

    def test_empty_owner(self):
        rec = valid_prompt(owner="")
        errs = check_canonical_metadata([rec], "prompts")
        assert any("owner" in e for e in errs)

    def test_missing_execution_id(self):
        rec = valid_prompt()
        del rec["execution_id"]
        errs = check_canonical_metadata([rec], "prompts")
        assert any("execution_id" in e for e in errs)

    def test_wrong_contract_name_prefix(self):
        rec = valid_prompt(contract_name="other.Project.PromptRecord")
        errs = check_canonical_metadata([rec], "prompts")
        assert any("contract_name" in e for e in errs)


# ──────────────────────────────────────────────
# UNIT TESTS — Format Validation
# ──────────────────────────────────────────────


class TestPromptFormat:
    def test_valid_prompt(self):
        assert len(check_prompt_format([valid_prompt()])) == 0

    def test_invalid_role(self):
        rec = valid_prompt(role="admin")
        errs = check_prompt_format([rec])
        assert any("role" in e for e in errs)

    def test_missing_role(self):
        rec = valid_prompt()
        del rec["role"]
        errs = check_prompt_format([rec])
        assert any("role" in e for e in errs)

    def test_tags_exceeds_max(self):
        rec = valid_prompt(tags=[f"t{i}" for i in range(11)])
        errs = check_prompt_format([rec])
        assert any("tags" in e for e in errs)

    def test_tags_not_array(self):
        rec = valid_prompt(tags="not-an-array")
        errs = check_prompt_format([rec])
        assert any("tags" in e for e in errs)

    def test_empty_model_rejected(self):
        rec = valid_prompt(model="")
        errs = check_prompt_format([rec])
        assert any("model" in e for e in errs)


class TestResponseFormat:
    def test_valid_response(self):
        assert len(check_response_format([valid_response()])) == 0

    def test_invalid_finish_reason(self):
        rec = valid_response(finish_reason="unknown")
        errs = check_response_format([rec])
        assert any("finish_reason" in e for e in errs)

    def test_negative_latency(self):
        rec = valid_response(latency_ms=-1)
        errs = check_response_format([rec])
        assert any("latency_ms" in e for e in errs)

    def test_zero_tokens_prompt(self):
        rec = valid_response(tokens_prompt=0)
        errs = check_response_format([rec])
        assert any("tokens_prompt" in e for e in errs)


class TestEvalFormat:
    def test_valid_eval(self):
        assert len(check_eval_format([valid_eval()])) == 0

    def test_invalid_eval_type(self):
        rec = valid_eval(eval_type="regression")
        errs = check_eval_format([rec])
        assert any("eval_type" in e for e in errs)

    def test_score_out_of_range(self):
        rec = valid_eval(score=1.5)
        errs = check_eval_format([rec])
        assert any("score" in e for e in errs)

    def test_passed_not_bool(self):
        rec = valid_eval(passed="yes")
        errs = check_eval_format([rec])
        assert any("passed" in e for e in errs)

    def test_threshold_out_of_range(self):
        rec = valid_eval(threshold=-0.1)
        errs = check_eval_format([rec])
        assert any("threshold" in e for e in errs)

    def test_details_not_object(self):
        rec = valid_eval(details="string instead of object")
        errs = check_eval_format([rec])
        assert any("details" in e for e in errs)


# ──────────────────────────────────────────────
# UNIT TESTS — Format (generic)
# ──────────────────────────────────────────────


class TestFormat:
    def test_content_missing(self):
        rec = valid_prompt()
        del rec["content"]
        errs = check_format([rec], "prompts")
        assert any("content" in e for e in errs)

    def test_empty_content(self):
        rec = valid_prompt(content="")
        errs = check_format([rec], "prompts")
        assert any("content" in e for e in errs)

    def test_timestamp_not_iso(self):
        rec = valid_prompt(timestamp="2026/05/13")
        errs = check_format([rec], "prompts")
        assert any("timestamp" in e for e in errs)


# ──────────────────────────────────────────────
# UNIT TESTS — Completeness
# ──────────────────────────────────────────────


class TestCompleteness:
    def test_null_field_detected(self):
        rec = valid_prompt(content=None)
        errs = check_completeness([rec], "prompts")
        assert any("content" in e for e in errs)

    def test_missing_id(self):
        rec = valid_prompt()
        rec.pop("id", None)
        errs = check_completeness([rec], "prompts")
        assert any("id" in e for e in errs)


# ──────────────────────────────────────────────
# UNIT TESTS — Freshness
# ──────────────────────────────────────────────


class TestFreshness:
    def test_response_after_prompt(self):
        prompts = [valid_prompt(timestamp="2026-05-13T10:00:00+00:00")]
        responses = [valid_response(
            prompt_id="p-00000001",
            timestamp="2026-05-13T10:00:05+00:00",
        )]
        errs = check_freshness(prompts, responses, [])
        assert not any("before its prompt" in e for e in errs)

    def test_response_before_prompt_fails(self):
        prompts = [valid_prompt(timestamp="2026-05-13T10:00:05+00:00")]
        responses = [valid_response(
            prompt_id="p-00000001",
            timestamp="2026-05-13T10:00:00+00:00",
        )]
        errs = check_freshness(prompts, responses, [])
        assert any("before its prompt" in e for e in errs)

    def test_eval_after_response(self):
        responses = [valid_response(timestamp="2026-05-13T10:00:00+00:00")]
        evals = [valid_eval(
            response_id="r-00000001",
            timestamp="2026-05-13T10:00:05+00:00",
        )]
        errs = check_freshness([], responses, evals)
        assert not any("before its response" in e for e in errs)

    def test_eval_before_response_fails(self):
        responses = [valid_response(timestamp="2026-05-13T10:00:05+00:00")]
        evals = [valid_eval(
            response_id="r-00000001",
            timestamp="2026-05-13T10:00:00+00:00",
        )]
        errs = check_freshness([], responses, evals)
        assert any("before its response" in e for e in errs)


# ──────────────────────────────────────────────
# UNIT TESTS — load_jsonl
# ──────────────────────────────────────────────


class TestLoadJsonl:
    def test_loads_valid_file(self, tmp_path):
        f = tmp_path / "test.jsonl"
        f.write_text('{"a": 1}\n{"a": 2}\n')
        records, errs = load_jsonl(f)
        assert len(records) == 2
        assert len(errs) == 0

    def test_rejects_invalid_json(self, tmp_path):
        f = tmp_path / "bad.jsonl"
        f.write_text('{"a": 1}\nnot-json\n{"a": 2}\n')
        records, errs = load_jsonl(f)
        assert len(records) == 2
        assert len(errs) == 1

    def test_skips_empty_lines(self, tmp_path):
        f = tmp_path / "skip.jsonl"
        f.write_text('{"a": 1}\n\n{"a": 2}\n')
        records, errs = load_jsonl(f)
        assert len(records) == 2
        assert len(errs) == 0

    def test_missing_file(self, tmp_path):
        records, errs = load_jsonl(tmp_path / "nonexistent.jsonl")
        assert len(records) == 0
        assert any("not found" in e for e in errs)
