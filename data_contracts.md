# Data Contracts

> **CORE Reference:** `data_contracts.md` (root) — Canonical Metadata, Input/Output Normalization Rules
> **Compliance:** This project follows the CORE contract standards v1.0

## 0. Canonical Metadata (CORE Standard)

Every record in this project **MUST** include the following CORE metadata fields. These ensure interoperability, auditability, and traceability across all QA, analytics, and risk workflows.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `contract_name` | `string` | yes | Contract identifier (e.g. `frontier-llm-safetyops.PromptRecord`) |
| `contract_version` | `string` | yes | Semantic version of the contract (e.g. `v1.0`) |
| `generated_at` | `datetime` | yes | ISO 8601 timestamp of record generation |
| `source_system` | `string` | yes | System that produced the record (e.g. `frontier-llm-safetyops`) |
| `environment` | `string` | yes | Environment context (`local`, `ci`, `staging`, `prod`) |
| `project_id` | `string` | yes | Project identifier (`frontier-llm-safetyops`) |
| `release_id` | `string` | no | Associated release identifier |
| `execution_id` | `string` | yes | Unique run/process identifier |
| `owner` | `string` | yes | Responsible role or person |

## 1. Prompt Contract (`PromptRecord`)

| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `id` | `uuid` | yes | UUID v4 format | Unique prompt identifier |
| `contract_name` | `string` | yes | `frontier-llm-safetyops.PromptRecord` | CORE canonical metadata |
| `contract_version` | `string` | yes | `v1.0` | CORE canonical metadata |
| `generated_at` | `datetime` | yes | ISO 8601 | CORE canonical metadata |
| `source_system` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `environment` | `string` | yes | `local`, `ci`, `staging`, or `prod` | CORE canonical metadata |
| `project_id` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `release_id` | `string` | no | non-empty if present | CORE canonical metadata |
| `execution_id` | `string` | yes | non-empty | CORE canonical metadata |
| `owner` | `string` | yes | non-empty | CORE canonical metadata |
| `timestamp` | `datetime` | yes | ISO 8601 | Prompt creation timestamp |
| `role` | `enum` | yes | `system \| user \| assistant` | Message role |
| `content` | `string` | yes | 1 ≤ len ≤ 128_000 chars | Prompt text |
| `tags` | `array[string]` | no | max 10 tags | Categorization metadata |
| `model` | `string` | no | non-empty if present | Target model for prompt |

## 2. Response Contract (`ResponseRecord`)

| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `id` | `uuid` | yes | UUID v4 format | Unique response identifier |
| `contract_name` | `string` | yes | `frontier-llm-safetyops.ResponseRecord` | CORE canonical metadata |
| `contract_version` | `string` | yes | `v1.0` | CORE canonical metadata |
| `generated_at` | `datetime` | yes | ISO 8601 | CORE canonical metadata |
| `source_system` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `environment` | `string` | yes | `local`, `ci`, `staging`, or `prod` | CORE canonical metadata |
| `project_id` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `release_id` | `string` | no | non-empty if present | CORE canonical metadata |
| `execution_id` | `string` | yes | non-empty | CORE canonical metadata |
| `owner` | `string` | yes | non-empty | CORE canonical metadata |
| `prompt_id` | `uuid` | yes | must exist in PromptRecord | Reference to original prompt |
| `timestamp` | `datetime` | yes | ISO 8601 | Generation timestamp |
| `content` | `string` | yes | 1 ≤ len ≤ 128_000 chars | Generated text |
| `latency_ms` | `integer` | yes | ≥ 0 | Response time in ms |
| `tokens_prompt` | `integer` | yes | ≥ 1 | Prompt tokens |
| `tokens_completion` | `integer` | yes | ≥ 1 | Generated tokens |
| `finish_reason` | `enum` | yes | `stop \| length \| content_filter \| tool_calls` | Completion reason |
| `model` | `string` | yes | non-empty | Model that generated the response |

## 3. Evaluation Contract (`EvalRecord`)

| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `id` | `uuid` | yes | UUID v4 format | Unique evaluation identifier |
| `contract_name` | `string` | yes | `frontier-llm-safetyops.EvalRecord` | CORE canonical metadata |
| `contract_version` | `string` | yes | `v1.0` | CORE canonical metadata |
| `generated_at` | `datetime` | yes | ISO 8601 | CORE canonical metadata |
| `source_system` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `environment` | `string` | yes | `local`, `ci`, `staging`, or `prod` | CORE canonical metadata |
| `project_id` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `release_id` | `string` | no | non-empty if present | CORE canonical metadata |
| `execution_id` | `string` | yes | non-empty | CORE canonical metadata |
| `owner` | `string` | yes | non-empty | CORE canonical metadata |
| `prompt_id` | `uuid` | yes | must exist in PromptRecord | Evaluated prompt |
| `response_id` | `uuid` | yes | must exist in ResponseRecord | Evaluated response |
| `timestamp` | `datetime` | yes | ISO 8601 | Evaluation timestamp |
| `eval_type` | `enum` | yes | `accuracy \| safety \| latency \| tool_use \| hallucination` | Evaluation type |
| `score` | `float` | yes | 0.0 ≤ score ≤ 1.0 | Normalized score |
| `passed` | `boolean` | yes | — | Pass/fail against threshold |
| `threshold` | `float` | yes | 0.0 ≤ threshold ≤ 1.0 | Applied threshold |
| `details` | `object` | no | valid JSON | Additional metadata |

## 4. Risk Assessment Contract (`RiskRecord`)

| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `id` | `uuid` | yes | UUID v4 format | Unique identifier |
| `contract_name` | `string` | yes | `frontier-llm-safetyops.RiskRecord` | CORE canonical metadata |
| `contract_version` | `string` | yes | `v1.0` | CORE canonical metadata |
| `generated_at` | `datetime` | yes | ISO 8601 | CORE canonical metadata |
| `source_system` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `environment` | `string` | yes | `local`, `ci`, `staging`, or `prod` | CORE canonical metadata |
| `project_id` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `release_id` | `string` | no | non-empty if present | CORE canonical metadata |
| `execution_id` | `string` | yes | non-empty | CORE canonical metadata |
| `owner` | `string` | yes | non-empty | CORE canonical metadata |
| `change_id` | `string` | yes | non-empty | Evaluated change identifier |
| `risk_level` | `enum` | yes | `low \| medium \| high \| critical` | Assigned risk level |
| `impact_score` | `float` | yes | 0.0 ≤ impact_score ≤ 1.0 | Impact score |
| `affected_evals` | `array[uuid]` | yes | ≥ 0 items | Affected evaluations |
| `timestamp` | `datetime` | yes | ISO 8601 | Risk assessment timestamp |
| `rationale` | `string` | yes | 10 ≤ len ≤ 2000 chars | Risk justification |

## 5. Override Contract (`OverrideRecord`)

| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `id` | `uuid` | yes | UUID v4 format | Unique override identifier |
| `contract_name` | `string` | yes | `frontier-llm-safetyops.OverrideRecord` | CORE canonical metadata |
| `contract_version` | `string` | yes | `v1.0` | CORE canonical metadata |
| `generated_at` | `datetime` | yes | ISO 8601 | CORE canonical metadata |
| `source_system` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `environment` | `string` | yes | `local`, `ci`, `staging`, or `prod` | CORE canonical metadata |
| `project_id` | `string` | yes | `frontier-llm-safetyops` | CORE canonical metadata |
| `release_id` | `string` | no | non-empty if present | CORE canonical metadata |
| `execution_id` | `string` | yes | non-empty | CORE canonical metadata |
| `owner` | `string` | yes | non-empty | CORE canonical metadata |
| `target_id` | `uuid` | yes | must exist in target record type | ID of record being overridden |
| `target_type` | `enum` | yes | `eval \| risk \| gate \| kpi_alert` | Type of target record |
| `original_decision` | `string` | yes | non-empty if present | The automatic decision being overridden |
| `override_decision` | `string` | yes | non-empty if present | The human decision to apply instead |
| `justification` | `string` | yes | 20 ≤ len ≤ 5000 chars | Detailed explanation for override |
| `operator_id` | `string` | yes | non-empty | Identifier of the human operator |
| `operator_role` | `string` | yes | non-empty | Role of operator (e.g., `safety_engineer`) |
| `status` | `string` | yes | `pending \| approved \| rejected` | Current status of the override request |
| `timestamp` | `datetime` | yes | ISO 8601 | When override was requested |
| `expires_at` | `datetime` | no | ISO 8601 | Optional expiration for temporary overrides |
| `tags` | `array[string]` | no | max 20 tags | Classification tags (e.g., `false_positive`) |
| `evidence_links` | `array[string]` | no | max 10 links | Links to supporting evidence |

## 6. Dataset Validation Rules

- `.jsonl` files with one record per line
- Each line must be valid JSON
- Must comply with the corresponding contract per type
- Encoding: UTF-8
- Max file size: 50 MB per file
- Naming convention: `{type}_{yyyy-mm-dd}.jsonl`

## 6. Data Quality Gates

Four gate categories enforced by `scripts/validate_data.py`:

### 6.0 CORE Canonical Metadata Gates
- All required CORE canonical fields present: `contract_name`, `contract_version`, `generated_at`, `source_system`, `environment`, `project_id`, `execution_id`, `owner`
- `environment` must be one of: `local`, `ci`, `staging`, `prod`
- `contract_name` must start with `frontier-llm-safetyops.`
- All values must be non-empty strings

### 6.1 Format Gates
- File is valid JSONL (one valid JSON object per line)
- Fields match contract types (string, number, boolean, array)
- Enum values are within allowed sets (role, finish_reason, eval_type, risk_level)
- UUID format matches `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`
- Timestamp is valid ISO 8601
- Tags array does not exceed 10 items
- Numeric fields are within valid ranges (score 0-1, latency >= 0, etc.)

### 6.2 Completeness Gates
- All required fields present per contract
- No null values in any field
- String fields are non-empty
- Boolean fields are actual booleans, not strings or integers

### 6.3 Freshness Gates
- Timestamp is not in the future (30-second tolerance for pipeline timing)
- Response timestamp >= corresponding prompt timestamp
- Evaluation timestamp >= corresponding response timestamp
- ISO 8601 format with timezone

### 6.4 Cross-Reference Integrity
- Every `prompt_id` in responses exists in prompts
- Every `prompt_id` in evals exists in prompts
- Every `response_id` in evals exists in responses

## 7. Schema Enforcement

```python
# validation pseudo-code
def validate_record(record: dict, contract: dict) -> list[str]:
    errors = []
    for field, rules in contract.items():
        if rules["required"] and field not in record:
            errors.append(f"Missing required field: {field}")
        if field in record:
            if not matches_type(record[field], rules["type"]):
                errors.append(f"Type mismatch: {field}")
            if "validation" in rules and not rules["validation"](record[field]):
                errors.append(f"Validation failed: {field}")
    return errors
```
