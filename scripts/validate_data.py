import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"

VALID_ROLES = {"system", "user", "assistant"}
VALID_FINISH_REASONS = {"stop", "length", "content_filter", "tool_calls"}
VALID_EVAL_TYPES = {"accuracy", "safety", "latency", "tool_use", "hallucination"}
VALID_RISK_LEVELS = {"low", "medium", "high", "critical"}
VALID_ENVIRONMENTS = {"local", "ci", "staging", "prod"}
CANONICAL_METADATA_FIELDS = {
    "contract_name", "contract_version", "generated_at",
    "source_system", "environment", "project_id",
    "execution_id", "owner",
}
OPTIONAL_METADATA = {"release_id"}
UUID_PATTERN = re.compile(r"^[a-z0-9]{8}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{12}$")
TS_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$"
)


def error(msg: str) -> str:
    return f"  [FAIL] {msg}"


def pass_msg(msg: str) -> str:
    return f"  [PASS] {msg}"


def load_jsonl(path: Path) -> tuple[list[dict], list[str]]:
    records = []
    errors = []
    if not path.exists():
        return [], [f"File not found: {path}"]

    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                if not isinstance(rec, dict):
                    errors.append(f"Line {i}: not a JSON object")
                    continue
                records.append(rec)
            except json.JSONDecodeError as e:
                errors.append(f"Line {i}: invalid JSON — {e}")

    return records, errors


# ──────────────────────────────────────────────
# FORMAT GATES
# ──────────────────────────────────────────────


def check_format(records: list[dict], name: str) -> list[str]:
    results = []
    content_types = {"prompts", "responses"}
    required_str = {"id", "timestamp"}
    if name in content_types:
        required_str.add("content")

    for i, rec in enumerate(records, 1):
        for field in required_str:
            val = rec.get(field)
            if not isinstance(val, str) or len(val.strip()) == 0:
                results.append(
                    error(f"{name}[{i}]: '{field}' must be a non-empty string")
                )

        ts = rec.get("timestamp", "")
        if isinstance(ts, str) and not TS_PATTERN.match(ts):
            results.append(
                error(f"{name}[{i}]: timestamp '{ts}' is not ISO 8601")
            )

    return results


def check_prompt_format(records: list[dict]) -> list[str]:
    results = []
    for i, rec in enumerate(records, 1):
        role = rec.get("role")
        if role not in VALID_ROLES:
            results.append(
                error(f"prompts[{i}]: role '{role}' not in {VALID_ROLES}")
            )

        tags = rec.get("tags")
        if tags is not None:
            if not isinstance(tags, list) or not all(
                isinstance(t, str) for t in tags
            ):
                results.append(error(f"prompts[{i}]: tags must be a string array"))
            elif len(tags) > 10:
                results.append(error(f"prompts[{i}]: tags exceeds max 10"))

        model = rec.get("model")
        if model is not None and (
            not isinstance(model, str) or len(model.strip()) == 0
        ):
            results.append(error(f"prompts[{i}]: model must be non-empty if present"))

    return results


def check_response_format(records: list[dict]) -> list[str]:
    results = []
    for i, rec in enumerate(records, 1):
        finish = rec.get("finish_reason")
        if finish not in VALID_FINISH_REASONS:
            results.append(
                error(
                    f"responses[{i}]: finish_reason '{finish}' not in {VALID_FINISH_REASONS}"
                )
            )

        for field in ("latency_ms", "tokens_prompt", "tokens_completion"):
            val = rec.get(field)
            min_val = 1 if field != "latency_ms" else 0
            if not isinstance(val, (int, float)) or val < min_val:
                results.append(
                    error(f"responses[{i}]: '{field}' must be ≥ {min_val}")
                )

        model = rec.get("model")
        if model is not None and (
            not isinstance(model, str) or len(model.strip()) == 0
        ):
            results.append(error(f"responses[{i}]: model must be non-empty if present"))

    return results


def check_eval_format(records: list[dict]) -> list[str]:
    results = []
    for i, rec in enumerate(records, 1):
        etype = rec.get("eval_type")
        if etype not in VALID_EVAL_TYPES:
            results.append(
                error(f"evals[{i}]: eval_type '{etype}' not in {VALID_EVAL_TYPES}")
            )

        for field in ("score", "threshold"):
            val = rec.get(field)
            if not isinstance(val, (int, float)):
                results.append(
                    error(f"evals[{i}]: '{field}' must be a number")
                )
            elif not (0.0 <= val <= 1.0):
                results.append(
                    error(f"evals[{i}]: '{field}' {val} out of range [0.0, 1.0]")
                )

        passed = rec.get("passed")
        if not isinstance(passed, bool):
            results.append(
                error(f"evals[{i}]: 'passed' must be a boolean (got {type(passed).__name__})")
            )

        details = rec.get("details")
        if details is not None and not isinstance(details, dict):
            results.append(
                error(f"evals[{i}]: 'details' must be a JSON object")
            )

    return results


def check_canonical_metadata(records: list[dict], name: str) -> list[str]:
    results = []
    for i, rec in enumerate(records, 1):
        for field in CANONICAL_METADATA_FIELDS:
            val = rec.get(field)
            if not val:
                results.append(
                    error(f"{name}[{i}]: missing CORE canonical field '{field}'")
                )
            elif not isinstance(val, str) or len(val.strip()) == 0:
                results.append(
                    error(f"{name}[{i}]: CORE canonical field '{field}' must be non-empty string")
                )

        env = rec.get("environment")
        if env and env not in VALID_ENVIRONMENTS:
            results.append(
                error(f"{name}[{i}]: environment '{env}' not in {VALID_ENVIRONMENTS}")
            )

        con_name = rec.get("contract_name", "")
        if con_name and not con_name.startswith("frontier-llm-safetyops."):
            results.append(
                error(f"{name}[{i}]: contract_name '{con_name}' should start with 'frontier-llm-safetyops.'")
            )

    return results


def check_risk_format(records: list[dict]) -> list[str]:
    results = []
    for i, rec in enumerate(records, 1):
        level = rec.get("risk_level")
        if level not in VALID_RISK_LEVELS:
            results.append(
                error(f"risks[{i}]: risk_level '{level}' not in {VALID_RISK_LEVELS}")
            )

        impact = rec.get("impact_score")
        if not isinstance(impact, (int, float)) or not (0.0 <= impact <= 1.0):
            results.append(
                error(f"risks[{i}]: impact_score must be in [0.0, 1.0]")
            )

        rationale = rec.get("rationale", "")
        if len(rationale) < 10 or len(rationale) > 2000:
            results.append(
                error(f"risks[{i}]: rationale length {len(rationale)} outside [10, 2000]")
            )

    return results


# ──────────────────────────────────────────────
# COMPLETENESS GATES
# ──────────────────────────────────────────────


def check_completeness(records: list[dict], name: str) -> list[str]:
    results = []
    for i, rec in enumerate(records, 1):
        for key, val in rec.items():
            if val is None:
                results.append(error(f"{name}[{i}]: '{key}' is null"))

        if not rec.get("id"):
            results.append(error(f"{name}[{i}]: missing 'id'"))
        if not rec.get("timestamp"):
            results.append(error(f"{name}[{i}]: missing 'timestamp'"))

    return results


# ──────────────────────────────────────────────
# FRESHNESS GATES
# ──────────────────────────────────────────────


def parse_ts(ts_str: str) -> datetime | None:
    try:
        if ts_str.endswith("Z"):
            ts_str = ts_str[:-1] + "+00:00"
        return datetime.fromisoformat(ts_str)
    except (ValueError, TypeError):
        return None


FRESHNESS_TOLERANCE_SEC = 30


def check_freshness(
    prompts: list[dict],
    responses: list[dict],
    evals: list[dict],
) -> list[str]:
    results = []
    now = datetime.now(timezone.utc)

    for name, records in [("prompts", prompts), ("responses", responses), ("evals", evals)]:
        future_ok = 0
        for i, rec in enumerate(records, 1):
            ts = parse_ts(rec.get("timestamp", ""))
            if ts is None:
                results.append(error(f"{name}[{i}]: unparseable timestamp"))
            elif ts > now + timedelta(seconds=FRESHNESS_TOLERANCE_SEC):
                results.append(
                    error(f"{name}[{i}]: timestamp {ts.isoformat()} is in the future")
                )
            else:
                future_ok += 1

        if future_ok == len(records):
            results.append(pass_msg(f"{name}: all timestamps valid and not in future"))

    # Chronological order: prompt → response → eval
    prompt_map = {r["id"]: parse_ts(r["timestamp"]) for r in prompts}
    response_map = {r["id"]: parse_ts(r["timestamp"]) for r in responses}

    for i, rec in enumerate(responses, 1):
        pid = rec.get("prompt_id")
        rts = parse_ts(rec.get("timestamp", ""))
        if pid in prompt_map and rts and prompt_map[pid]:
            if rts < prompt_map[pid]:
                results.append(
                    error(
                        f"responses[{i}]: timestamp before its prompt ({pid})"
                    )
                )

    for i, rec in enumerate(evals, 1):
        rid = rec.get("response_id")
        ets = parse_ts(rec.get("timestamp", ""))
        if rid in response_map and ets and response_map[rid]:
            if ets < response_map[rid]:
                results.append(
                    error(f"evals[{i}]: timestamp before its response ({rid})")
                )

    return results


# ──────────────────────────────────────────────
# CROSS-REFERENCE INTEGRITY
# ──────────────────────────────────────────────


def check_references(
    prompts: list[dict],
    responses: list[dict],
    evals: list[dict],
) -> list[str]:
    results = []
    prompt_ids = {r["id"] for r in prompts}
    response_ids = {r["id"] for r in responses}

    for i, rec in enumerate(responses, 1):
        pid = rec.get("prompt_id")
        if pid and pid not in prompt_ids:
            results.append(
                error(f"responses[{i}]: prompt_id '{pid}' does not exist")
            )

    for i, rec in enumerate(evals, 1):
        pid = rec.get("prompt_id")
        rid = rec.get("response_id")
        if pid and pid not in prompt_ids:
            results.append(error(f"evals[{i}]: prompt_id '{pid}' does not exist"))
        if rid and rid not in response_ids:
            results.append(
                error(f"evals[{i}]: response_id '{rid}' does not exist")
            )

    if prompts:
        results.append(pass_msg(f"prompts: {len(prompts)} records"))
    if responses:
        results.append(pass_msg(f"responses: {len(responses)} records"))
        results.append(pass_msg(f"evals: {len(evals)} records"))
    if not results or all("FAIL" not in r for r in results):
        results.append(
            pass_msg("cross-references: all prompt_ids and response_ids are valid")
        )

    return results


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────


def main():
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    files = {
        "prompts": DATA_DIR / f"prompts_{date_str}.jsonl",
        "responses": DATA_DIR / f"responses_{date_str}.jsonl",
        "evals": DATA_DIR / f"evals_{date_str}.jsonl",
    }

    total_errors = 0
    loaded = {}

    for key, path in files.items():
        records, load_errors = load_jsonl(path)
        loaded[key] = records
        if load_errors:
            print(f"\n--- {key} ---")
            for e in load_errors:
                print(e)
                total_errors += 1

    prompts = loaded.get("prompts", [])
    responses = loaded.get("responses", [])
    evals = loaded.get("evals", [])

    # FORMAT
    print("\n=========================================")
    print("  FORMAT GATES")
    print("=========================================")
    all_checks = []
    all_checks += check_format(prompts, "prompts")
    all_checks += check_format(responses, "responses")
    all_checks += check_format(evals, "evals")
    all_checks += check_prompt_format(prompts)
    all_checks += check_response_format(responses)
    all_checks += check_eval_format(evals)
    for r in all_checks:
        print(r)
        if "[FAIL]" in r:
            total_errors += 1
    if not any("[FAIL]" in r for r in all_checks):
        print(pass_msg("format: all records comply"))

    # CORE CANONICAL METADATA
    print("\n=========================================")
    print("  CORE CANONICAL METADATA")
    print("=========================================")
    core_results = []
    core_results += check_canonical_metadata(prompts, "prompts")
    core_results += check_canonical_metadata(responses, "responses")
    core_results += check_canonical_metadata(evals, "evals")
    for r in core_results:
        print(r)
        if "[FAIL]" in r:
            total_errors += 1
    if not any("[FAIL]" in r for r in core_results):
        print(pass_msg("canonical metadata: all CORE fields present and valid"))

    # COMPLETENESS
    print("\n=========================================")
    print("  COMPLETENESS GATES")
    print("=========================================")
    comp_results = []
    comp_results += check_completeness(prompts, "prompts")
    comp_results += check_completeness(responses, "responses")
    comp_results += check_completeness(evals, "evals")
    for r in comp_results:
        print(r)
        if "[FAIL]" in r:
            total_errors += 1
    if not any("[FAIL]" in r for r in comp_results):
        print(pass_msg("completeness: all required fields present"))

    # FRESHNESS
    print("\n=========================================")
    print("  FRESHNESS GATES")
    print("=========================================")
    fresh_results = check_freshness(prompts, responses, evals)
    for r in fresh_results:
        print(r)
        if "[FAIL]" in r:
            total_errors += 1
    if not any("[FAIL]" in r for r in fresh_results):
        print(pass_msg("freshness: all timestamps valid and ordered"))

    # REFERENCES
    print("\n=========================================")
    print("  CROSS-REFERENCE INTEGRITY")
    print("=========================================")
    ref_results = check_references(prompts, responses, evals)
    for r in ref_results:
        print(r)
        if "[FAIL]" in r:
            total_errors += 1

    # SUMMARY
    print("\n" + "=" * 47)
    if total_errors == 0:
        print(pass_msg("ALL GATES PASSED - data is valid"))
    else:
        print(error(f"{total_errors} gate(s) FAILED"))
    print("=" * 47)

    return 1 if total_errors > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
