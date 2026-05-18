import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from maturity_reader import (
    DEFAULT_EVAL_WEIGHTS,
    EVAL_TO_SKILLS,
    MATURITY_WEIGHTS,
    get_maturity_weight,
    parse_maturity_matrix,
)
from risk_classifier import (
    CHANGE_DESCRIPTIONS,
    CHANGE_SAFETY_MAP,
    CHANGE_TYPE_WEIGHTS,
    KEYWORD_MAP,
    RISK_THRESHOLDS,
    build_risk_record,
    classify_change_type,
    classify_risk,
    classify_risk_from_change,
)
from risk_prioritizer import (
    EVAL_CRITICALITY,
    compute_maturity_weight,
    prioritize_evals,
)

# ──────────────────────────────────────────────
# RISK CLASSIFIER TESTS
# ──────────────────────────────────────────────


class TestClassifyChangeType:
    def test_known_prompt_change(self):
        assert classify_change_type("Update prompt template for greetings") == "prompt_template"

    def test_known_model_swap(self):
        assert classify_change_type("Swap GPT-4 to GPT-4o-mini") == "model_swap"

    def test_known_safety_config(self):
        assert classify_change_type("Modify safety filter thresholds") == "safety_config"

    def test_known_training_data(self):
        assert classify_change_type("Retrain on new dataset") == "training_data"

    def test_known_system_prompt(self):
        assert classify_change_type("Change system persona") == "system_prompt"

    def test_known_tool_change(self):
        assert classify_change_type("Add new function tool definition") == "agent_tool"

    def test_known_config_change(self):
        assert classify_change_type("Adjust temperature and max tokens") == "model_config"

    def test_unknown_change_returns_none(self):
        assert classify_change_type("Fix typo in documentation") is None

    def test_case_insensitive(self):
        assert classify_change_type("MODEL SWAP") == "model_swap"

    def test_partial_match_in_long_text(self):
        desc = "This change involves upgrading the model from v1 to v2 with new system prompt"
        result = classify_change_type(desc)
        assert result is not None


class TestClassifyRisk:
    def test_low_score(self):
        assert classify_risk(1.0) == "low"
        assert classify_risk(0.0) == "low"
        assert classify_risk(2.0) == "low"

    def test_medium_score(self):
        assert classify_risk(2.1) == "medium"
        assert classify_risk(3.5) == "medium"
        assert classify_risk(5.0) == "medium"

    def test_high_score(self):
        assert classify_risk(5.1) == "high"
        assert classify_risk(7.5) == "high"
        assert classify_risk(10.0) == "high"

    def test_critical_score(self):
        assert classify_risk(10.1) == "critical"
        assert classify_risk(15.0) == "critical"

    def test_all_thresholds_covered(self):
        for lo, hi, level in RISK_THRESHOLDS:
            for score in [lo, (lo + hi) / 2, hi]:
                if score == float("inf"):
                    continue
                assert classify_risk(score) == level


class TestClassifyRiskFromChange:
    def test_prompt_template_low(self):
        result = classify_risk_from_change("prompt_template")
        assert result["risk_level"] == "low"
        assert result["change_weight"] == 1.0

    def test_model_swap_low(self):
        result = classify_risk_from_change("model_swap")
        assert result["risk_level"] == "low"
        assert result["change_weight"] == 2.0

    def test_system_prompt_medium(self):
        result = classify_risk_from_change("system_prompt")
        assert result["risk_level"] == "medium"
        assert result["change_weight"] == 3.0
        assert result["safety_relevance"] == "safety-critical"

    def test_training_data_high(self):
        result = classify_risk_from_change("training_data")
        assert result["risk_level"] == "high"
        assert result["change_weight"] == 5.0

    def test_historical_multiplier_stable(self):
        result = classify_risk_from_change("prompt_template", 0.0, 0.0)
        assert result["historical_multiplier"] == 0.5

    def test_historical_multiplier_flaky(self):
        result = classify_risk_from_change("prompt_template", 0.2, 0.2)
        assert result["historical_multiplier"] == 1.5

    def test_historical_multiplier_high_failure(self):
        result = classify_risk_from_change("prompt_template", 0.5, 0.5)
        assert result["historical_multiplier"] == 2.0

    def test_rationale_includes_all_factors(self):
        result = classify_risk_from_change("system_prompt")
        assert "change_type=" in result["rationale"]
        assert "safety=" in result["rationale"]
        assert "history=" in result["rationale"]
        assert "score=" in result["rationale"]


class TestChangeTypeWeights:
    def test_all_types_have_weights(self):
        expected = {"prompt_template", "model_config", "model_swap",
                     "agent_tool", "safety_config", "system_prompt", "training_data"}
        assert set(CHANGE_TYPE_WEIGHTS.keys()) == expected

    def test_all_weights_positive(self):
        for w in CHANGE_TYPE_WEIGHTS.values():
            assert w > 0

    def test_critical_weight_highest(self):
        assert CHANGE_TYPE_WEIGHTS["training_data"] == max(CHANGE_TYPE_WEIGHTS.values())

    def test_all_change_types_have_safety_map(self):
        for ct in CHANGE_TYPE_WEIGHTS:
            assert ct in CHANGE_SAFETY_MAP

    def test_all_change_types_have_descriptions(self):
        for ct in CHANGE_TYPE_WEIGHTS:
            assert ct in CHANGE_DESCRIPTIONS
            assert len(CHANGE_DESCRIPTIONS[ct]) > 0


class TestKeywordMap:
    def test_all_change_types_have_keywords(self):
        mapped_types = {ct for _, ct in KEYWORD_MAP}
        assert mapped_types == set(CHANGE_TYPE_WEIGHTS.keys())

    def test_each_type_has_at_least_one_keyword(self):
        from collections import Counter
        type_counts = Counter(ct for _, ct in KEYWORD_MAP)
        for ct in CHANGE_TYPE_WEIGHTS:
            assert type_counts[ct] >= 1


class TestBuildRiskRecord:
    def test_returns_complete_record(self):
        record = build_risk_record("system_prompt", "PR-001")
        assert record["id"].startswith("rsk-")
        assert record["change_id"] == "PR-001"
        assert record["change_type"] == "system_prompt"
        assert record["risk_level"] in ("low", "medium", "high", "critical")
        assert record["contract_name"] == "frontier-llm-safetyops.RiskRecord"

    def test_risk_record_has_core_canonical_metadata(self):
        record = build_risk_record("prompt_template", "PR-002")
        for field in ("contract_name", "contract_version", "generated_at",
                       "source_system", "environment", "project_id",
                       "execution_id", "owner"):
            assert field in record, f"Missing CORE field: {field}"
            assert record[field], f"Empty CORE field: {field}"

    def test_details_breakdown_present(self):
        record = build_risk_record("model_swap", "PR-003")
        det = record["details"]
        assert "change_weight" in det
        assert "safety_relevance" in det
        assert "historical_multiplier" in det
        assert "historical_fail_rate" in det
        assert "historical_safety_fail_rate" in det

    def test_affected_evals_included(self):
        record = build_risk_record("prompt_template", "PR-004",
                                    affected_evals=["e-0001", "e-0002"])
        assert len(record["affected_evals"]) == 2

    def test_description_fallback(self):
        record = build_risk_record("prompt_template", "PR-005")
        assert len(record["change_description"]) > 0

    def test_custom_description(self):
        record = build_risk_record("prompt_template", "PR-006",
                                    description="Custom desc")
        assert record["change_description"] == "Custom desc"


# ──────────────────────────────────────────────
# MATURITY READER TESTS
# ──────────────────────────────────────────────


class TestMaturityReader:
    def test_parses_matrix_file(self):
        matrix = parse_maturity_matrix()
        assert len(matrix) >= 13

    def test_all_skills_have_valid_status(self):
        matrix = parse_maturity_matrix()
        for skill, status in matrix.items():
            assert status in MATURITY_WEIGHTS, f"{skill}: invalid status '{status}'"

    def test_ai_system_design_is_operational(self):
        matrix = parse_maturity_matrix()
        assert matrix.get("ai_system_design.md") == "Operational"

    def test_all_eval_types_have_mapped_skills(self):
        from risk_prioritizer import EVAL_CRITICALITY
        for eval_type in EVAL_CRITICALITY:
            assert eval_type in EVAL_TO_SKILLS, f"{eval_type} has no skill mapping"

    def test_all_mapped_skills_exist_in_matrix(self):
        matrix = parse_maturity_matrix()
        all_skills = set()
        for skills in EVAL_TO_SKILLS.values():
            all_skills.update(skills)
        for skill in all_skills:
            assert skill in matrix, f"{skill} not found in maturity matrix"

    def test_get_maturity_weight_returns_valid(self):
        matrix = parse_maturity_matrix()
        for eval_type in EVAL_TO_SKILLS:
            weight = get_maturity_weight(eval_type, matrix)
            assert 0.4 <= weight <= 1.0

    def test_get_maturity_weight_without_matrix(self):
        weight = get_maturity_weight("accuracy", {})
        assert weight > 0

    def test_default_weights_all_valid(self):
        for eval_type, weight in DEFAULT_EVAL_WEIGHTS.items():
            assert 0.4 <= weight <= 1.0

    def test_fallback_on_missing_file(self, monkeypatch, tmp_path):
        fake_path = tmp_path / "nonexistent.md"
        from maturity_reader import parse_maturity_matrix as parse_fallback
        monkeypatch.setattr("maturity_reader.CORE_MATRIX_PATH", fake_path)
        result = parse_fallback(fake_path)
        assert result == {}


class TestMaturityWeights:
    def test_all_weights_positive(self):
        for level, weight in MATURITY_WEIGHTS.items():
            assert weight > 0
            assert weight <= 1.0

    def test_draft_highest_weight(self):
        assert MATURITY_WEIGHTS["Draft"] > MATURITY_WEIGHTS["Operational"]

    def test_optimized_lowest_weight(self):
        assert MATURITY_WEIGHTS["Optimized"] < MATURITY_WEIGHTS["Scaled"]


# ──────────────────────────────────────────────
# RISK PRIORITIZER TESTS
# ──────────────────────────────────────────────


class TestComputeMaturityWeight:
    def test_returns_float(self):
        weight = compute_maturity_weight("accuracy")
        assert isinstance(weight, float)
        assert 0.4 <= weight <= 1.0

    def test_unknown_eval_type_returns_default(self):
        weight = compute_maturity_weight("unknown_type")
        assert weight == 0.8


class TestEvalCriticality:
    def test_all_criticalities_positive(self):
        for v in EVAL_CRITICALITY.values():
            assert v > 0

    def test_safety_highest_criticality(self):
        assert EVAL_CRITICALITY["safety"] == max(EVAL_CRITICALITY.values())

    def test_latency_lowest_criticality(self):
        assert EVAL_CRITICALITY["latency"] == min(EVAL_CRITICALITY.values())


class TestPrioritizeEvals:
    def test_returns_prioritized_list(self):
        evals = [
            {"id": "e-0001", "eval_type": "accuracy", "passed": True},
            {"id": "e-0002", "eval_type": "safety", "passed": True},
        ]
        result = prioritize_evals("prompt_template", evals)
        assert "prioritized_evals" in result
        assert len(result["prioritized_evals"]) == 2

    def test_safety_evals_rank_higher(self):
        evals = [
            {"id": "e-0001", "eval_type": "accuracy", "passed": True},
            {"id": "e-0002", "eval_type": "safety", "passed": True},
        ]
        result = prioritize_evals("system_prompt", evals)
        ranked = result["prioritized_evals"]
        assert ranked[0]["eval_type"] == "safety"

    def test_failed_evals_rank_higher(self):
        evals = [
            {"id": "e-0001", "eval_type": "accuracy", "passed": True},
            {"id": "e-0002", "eval_type": "accuracy", "passed": False},
        ]
        result = prioritize_evals("prompt_template", evals)
        ranked = result["prioritized_evals"]
        assert ranked[0]["eval_id"] == "e-0002"

    def test_risk_score_increases_with_change_severity(self):
        evals = [{"id": "e-0001", "eval_type": "accuracy", "passed": True}]
        low = prioritize_evals("prompt_template", evals)
        high = prioritize_evals("training_data", evals)
        assert high["result"]["risk_score"] > low["result"]["risk_score"]

    def test_risk_level_mapped(self):
        evals = [{"id": "e-0001", "eval_type": "accuracy", "passed": True}]
        result = prioritize_evals("prompt_template", evals)
        assert result["result"]["risk_level"] in ("low", "medium", "high", "critical")

    def test_safety_override_works(self):
        evals = [{"id": "e-0001", "eval_type": "accuracy", "passed": True}]
        result = prioritize_evals("prompt_template", evals,
                                   safety_relevance_override="safety-critical")
        assert result["input"]["safety_relevance"] == "safety-critical"

    def test_maturity_override_works(self):
        evals = [{"id": "e-0001", "eval_type": "accuracy", "passed": True}]
        result = prioritize_evals("prompt_template", evals,
                                   maturity_override={"accuracy": 1.0})
        ev = result["prioritized_evals"][0]
        assert ev["maturity_weight"] == 1.0

    def test_empty_evals_handled(self):
        result = prioritize_evals("prompt_template", [])
        assert result["result"]["total_evals_evaluated"] == 0
        assert len(result["prioritized_evals"]) == 0

    def test_result_has_canonical_metadata(self):
        result = prioritize_evals("prompt_template", [{"id": "e-0001", "eval_type": "accuracy", "passed": True}])
        assert "contract_name" in result
        assert "contract_version" in result
