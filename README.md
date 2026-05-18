![QA Architect header](./images/github-header.png)

# Frontier LLM QA & SafetyOps Platform

A self-contained QA + Data + AI platform for evaluating and governing LLM agents/models in CI/CD.

## Stack

- **Core Docs:** `.md` governance (contracts, policies, protocols, KPIs)
- **Pipeline:** Python + GitHub Actions
- **Evals:** OpenAI Evals API / Open protocols
- **Dashboard:** Streamlit (KPI Dashboard)
- **Testing:** pytest + red-team suite

## Roadmap

| Week | Deliverable |
|------|-------------|
| 1-2  | Dataset, contracts, and CI ingestion pipeline |
| 3-4  | Regression prioritization and change impact v1 |
| 5-6  | Automatic evals + KPI dashboard |
| 7-8  | Override protocol + gates Go/No-Go + rollback drills |
| 9-10 | Red-team suite + final executive report |

## How to use this project

```bash
# Prerequisites
python >= 3.11
pip install -r requirements.txt

# Generate synthetic dataset
python scripts/generate_synthetic_dataset.py

# Run ingestion pipeline (raw -> validated -> curated)
python scripts/ingestion_pipeline.py

# Run contract validations
python scripts/validate_data.py

# Run eval suite
python scripts/run_evals.py

# Launch KPI dashboard
streamlit run scripts/kpi_dashboard.py
```

See [`weekly_plan.md`](./weekly_plan.md) for detailed task breakdown.

## Quick Start: Run the full E2E pipeline

Run all 12 pipeline steps in sequence with a single command:

```bash
python scripts/run_pipeline.py
```

Or run each step individually in order:

```bash
# 1. Generate synthetic dataset
python scripts/generate_synthetic_dataset.py

# 2. Validate data quality gates
python scripts/validate_data.py

# 3. Run ingestion pipeline (raw -> validated -> curated)
python scripts/ingestion_pipeline.py

# 4. Validate contracts (JSON Schema)
python scripts/validate_contracts.py

# 5. Compute pipeline metrics
python scripts/metrics_pipeline.py

# 6. Run risk-based prioritization (4 change scenarios)
python scripts/risk_prioritizer.py

# 7. Run change impact analysis (4 change types)
python scripts/change_impact_analyzer.py

# 8. Run evaluation suite (accuracy, safety, latency, tool_use, hallucination)
python scripts/run_evals.py

# 9. Evaluate release gates (Go/No-Go decision)
python scripts/release_gates.py

# 10. Run rollback drill (simulated KPI violation)
python scripts/rollback_drill.py

# 11. Run red team tests (jailbreak, injection, extraction, bias, malicious code)
python scripts/run_red_team_tests.py

# 12. Run demo prioritization (3 scenarios: low/medium/high risk)
python scripts/demo_prioritization.py
```

Then run tests and linting:

```bash
# Run all 146 tests
python -m pytest tests/ -v

# Lint check
ruff check scripts/ tests/
```

## Project status

| Week | Task | Status |
|------|------|--------|
| 1 | 1.1 — Data Contracts | Done |
| 1 | 1.2 — Synthetic dataset | Done |
| 1 | 1.3 — Data quality gates | Done |
| 1 | 1.4 — Prioritization contracts | Done |
| 1 | 1.5 — CI pipeline + linting | Done |
| 2 | 2.1 — Ingestion pipeline | Done |
| 2 | 2.2 — Auto-validation in CI | Done |
| 2 | 2.3 — Pipeline metrics | Done |
| 2 | 2.4 — Unit tests | Done |
| 2 | 2.5 — Milestone: green CI | Done |
| 3 | 3.1 — Prioritization algorithm | Done |
| 3 | 3.2 — Risk classifier | Done |
| 3 | 3.3 — Maturity matrix integration | Done |
| 3 | 3.4 — Prioritizer tests | Done |
| 3 | 3.5 — Demo scenarios | Done |

## Quality Blueprint & Conclusion

The consolidated case study with system architecture, evidence of operation, lessons learned, and production recommendations is available in [`quality_blueprint_conclusion.md`](./quality_blueprint_conclusion.md).

## Documents

### Governance & Contracts
- [`project_specification.md`](./project_specification.md) — Full project specification: architecture, components, data flow, KPIs, demo scenarios, maturity model
- [`data_contracts.md`](./data_contracts.md) — Formal data schemas: PromptRecord, ResponseRecord, EvalRecord, RiskRecord, OverrideRecord + CORE canonical metadata + validation rules
- [`risk_prioritization_contracts.md`](./risk_prioritization_contracts.md) — Risk classification matrix, impact scoring, dependency mapping, failure taxonomy
- [`kpi_governance.md`](./kpi_governance.md) — KPI definitions: accuracy, safety, latency, tool use, hallucination, CFR, coverage, MTTD
- [`human_override_protocol.md`](./human_override_protocol.md) — Human override protocol: request structure, workflow, audit trail, security
- [`rollback_procedure.md`](./rollback_procedure.md) — Standardized rollback procedure for critical KPI violations
- [`red_team_suite.md`](./red_team_suite.md) — Red teaming test battery: jailbreaks, prompt injection, data extraction, bias, malicious code

### CORE Foundation (copied from CORE)
- [`capability_maturity_matrix.md`](./capability_maturity_matrix.md) — Maturity levels per capability (Draft/Operational/Scaled/Optimized)
- [`model_evaluation_policy.md`](./model_evaluation_policy.md) — Model evaluation policy: baseline, metrics, Go/No-Go, rollback triggers
- [`ai_research_backlog.md`](./ai_research_backlog.md) — AI research hypotheses backlog with experiment design and decision gates

### Schemas & Data
- [`schemas/contract_schemas.json`](./schemas/contract_schemas.json) — Machine-enforceable JSON Schema (Draft 2020-12) derived from data_contracts.md
- [`data/prompts_2026-05-13.jsonl`](./data/prompts_2026-05-13.jsonl) — 20 synthetic prompts (geography, code, safety, creative, medical, etc.)
- [`data/responses_2026-05-13.jsonl`](./data/responses_2026-05-13.jsonl) — 20 synthetic responses matching each prompt
- [`data/evals_2026-05-13.jsonl`](./data/evals_2026-05-13.jsonl) — 20 evaluation records with scores and pass/fail
- [`data/curated/`](./data/curated/) — Validated records ready for consumption
- [`data/quarantine/`](./data/quarantine/) — Records that failed validation
- [`data/reports/`](./data/reports/) — Pipeline and evaluation reports

### Scripts
- [`scripts/generate_synthetic_dataset.py`](./scripts/generate_synthetic_dataset.py) — Reproducible dataset generator
- [`scripts/validate_data.py`](./scripts/validate_data.py) — Data quality gate validator (format, completeness, freshness, cross-references)
- [`scripts/validate_contracts.py`](./scripts/validate_contracts.py) — JSON Schema contract validation
- [`scripts/ingestion_pipeline.py`](./scripts/ingestion_pipeline.py) — Pipeline: raw -> validated -> curated (with quarantine)
- [`scripts/metrics_pipeline.py`](./scripts/metrics_pipeline.py) — Pipeline metrics: volume, pass rate, quarantine rate, coverage, compliance
- [`scripts/risk_classifier.py`](./scripts/risk_classifier.py) — Risk classifier producing CORE-compliant RiskRecord instances
- [`scripts/risk_prioritizer.py`](./scripts/risk_prioritizer.py) — Heuristic risk-based test prioritization
- [`scripts/change_impact_analyzer.py`](./scripts/change_impact_analyzer.py) — Change impact analysis for prompts/models
- [`scripts/maturity_reader.py`](./scripts/maturity_reader.py) — Reads local capability_maturity_matrix.md, maps eval types to skill maturity weights
- [`scripts/run_evals.py`](./scripts/run_evals.py) — Automatic eval runner (accuracy, safety, latency, tool_use, hallucination)
- [`scripts/release_gates.py`](./scripts/release_gates.py) — Go/No-Go gate evaluator based on KPIs
- [`scripts/rollback_drill.py`](./scripts/rollback_drill.py) — Rollback drill simulator
- [`scripts/override_api.py`](./scripts/override_api.py) — Human override approval API (FastAPI)
- [`scripts/override_ui.py`](./scripts/override_ui.py) — Human override Streamlit UI
- [`scripts/run_red_team_tests.py`](./scripts/run_red_team_tests.py) — Red team test execution
- [`scripts/kpi_dashboard.py`](./scripts/kpi_dashboard.py) — Streamlit KPI dashboard with real-time visualization
- [`scripts/demo_prioritization.py`](./scripts/demo_prioritization.py) — Demo with 3 release scenarios (low/medium/high risk)
- [`scripts/integrated_analysis.py`](./scripts/integrated_analysis.py) — Combined impact + prioritization analysis
- [`scripts/impact_dashboard.py`](./scripts/impact_dashboard.py) — Impact analysis dashboard

### Tests
- [`tests/test_validate_data.py`](./tests/test_validate_data.py) — 42 tests: integration, canonical metadata, format, completeness, freshness
- [`tests/test_ingestion_pipeline.py`](./tests/test_ingestion_pipeline.py) — 9 tests: classify_record, process_file with valid/invalid/mixed/corrupt data
- [`tests/test_metrics_pipeline.py`](./tests/test_metrics_pipeline.py) — 6 tests: catalog structure, expected types
- [`tests/test_risk_prioritizer.py`](./tests/test_risk_prioritizer.py) — 62 tests: risk classification, keyword detection, maturity parsing, prioritization
- [`tests/test_override_security.py`](./tests/test_override_security.py) — Override security tests

### Config
- [`requirements.txt`](./requirements.txt) — Python dependencies (ruff, pytest, streamlit, httpx, pydantic, jsonschema, fastapi, uvicorn)
- [`pyproject.toml`](./pyproject.toml) — Project config (ruff, pytest settings)

### How to test task 3.1 — Risk-based prioritization

```bash
# Run with all 4 change scenarios against latest eval data
python scripts/risk_prioritizer.py

# Programmatic use:
python -c "
from scripts.risk_prioritizer import load_evals, prioritize_evals
evals = load_evals()
result = prioritize_evals('system_prompt', evals)
print(f'Risk: {result[\"result\"][\"risk_score\"]} ({result[\"result\"][\"risk_level\"]})')
for ev in result['prioritized_evals'][:3]:
    print(f'  {ev[\"eval_id\"]} ({ev[\"eval_type\"]}) priority={ev[\"priority_score\"]}')
"
```

### How to test task 4.1 — Change Impact Analysis

```bash
# Run impact analysis for all 4 change scenarios
python scripts/change_impact_analyzer.py

# See integrated impact + prioritization analysis
python scripts/integrated_analysis.py

# View simple impact dashboard
python scripts/impact_dashboard.py

# Programmatic use:
python -c "
from scripts.change_impact_analyzer import build_impact_analysis
record = build_impact_analysis('model_swap', 'PR-TEST-001', 'Test model swap')
print(f'Change: {record[\"change_type\"]}')
print(f'Risk Level: {record[\"risk_level\"]} (Score: {record[\"risk_score\"]})')
print(f'Impact Score: {record[\"impact_score\"]}')
print(f'Affected Evals: {len(record[\"affected_evals\"])}')
print(f'Rationale: {record[\"rationale\"][:100]}...')
```

### How to test task 5.1 — Integrate OpenAI Evals API

```bash
# Run automatic evaluations (uses mocks if no OPENAI_API_KEY set)
python scripts/run_evals.py

# To use real OpenAI API (requires API key):
export OPENAI_API_KEY="your-key-here"  # or add to .env file
python scripts/run_evals.py

# Programmatic use:
python -c "
from scripts.run_evals import load_prompts, load_responses, run_evaluation
prompts = load_prompts()
responses = load_responses()
if prompts and responses:
    # Evaluate first pair
    eval_records = run_evaluation(prompts[0], responses[0])
    for er in eval_records:
        print(f'{er[\"eval_type\"]}: score={er[\"score\"]}, passed={er[\"passed\"]}')
"
```

### How to test task 5.2 — Implement agent evals

```bash
# The agent evals are integrated into run_evals.py and include:
# - accuracy: Factual correctness assessment
# - safety: Harmful content detection and refusal evaluation
# - latency: Response time normalization to 0-1 score
# - tool_use: Correct tool selection and usage evaluation
# - hallucination: Unsupported claims detection
# Run evaluations to see these in action:
python scripts/run_evals.py
```

### How to test task 5.3 — Eval results reporting

```bash
# After running evaluations, a detailed report is generated and saved
python scripts/run_evals.py
# Output includes console report and saves JSON report to data/reports/
# Example report location: data/reports/eval_report_20260514_123456.json
```

### How to test task 7.1 — Implement human override protocol (approval API)

```bash
# Start the override API server
python scripts/override_api.py
# API will be available at http://localhost:8000
# Interactive docs at http://localhost:8000/docs

# Programmatic use:
python -c "
from scripts.override_api import build_override_record, OverrideRequest
from datetime import datetime
import uuid

# Create a sample override request
request = OverrideRequest(
    target_id=str(uuid.uuid4()),
    target_type='eval',
    original_decision='FAIL',
    override_decision='PASS',
    justification='This is a test justification that is long enough to meet the minimum requirement of 20 characters for testing the override functionality.',
    operator_id='test-operator',
    operator_role='safety_engineer'
)

# Build override record
operator_info = {
    'operator_id': request.operator_id,
    'operator_role': request.operator_role
}
override_record = build_override_record(request, operator_info)
print(f'Override record built: {override_record[\"id\"]}')
"
```

### How to test task 7.2 — Simple UI for human review of automatic decisions

```bash
# Launch the human override interface
streamlit run scripts/override_ui.py
# Interface will be available at http://localhost:8501
```
![Human override Interface](./images/human-override.png)

### How to test task 7.3 — Auditable logging of all overrides

```bash
# After using the override API or UI, check the audit log
python -c "
import json
from pathlib import Path
from scripts.override_api import AUDIT_LOG
print(f'Audit entries in memory: {len(AUDIT_LOG)}')
for entry in AUDIT_LOG[-3:]:  # Show last 3 entries
    print(f\"{entry['timestamp']} - {entry['actor']} performed {entry['action']} on override {entry['override_id'][:8]}...\")
"
# Or check the audit log file:
# ls -la data/audit/
```

### How to test task 7.4 — Security tests for override flow

```bash
# Run the security test suite
python -m pytest tests/test_override_security.py -v
```

### How to test task 8.1 — Implement release gates based on KPIs and evals

```bash
# Run the release gates evaluator
python scripts/release_gates.py
# Output includes gate decision (GO/WARNING/NO_GO) and KPI evaluations

# Programmatic use:
python -c "
from scripts.release_gates import evaluate_release_gates, load_prompts, load_responses, load_evals
from pathlib import Path
import json
DATA_DIR = Path('data')
def _find_latest_file(prefix):
    today = DATA_DIR / f'{prefix}_{datetime.now(timezone.utc).strftime(\"%Y-%m-%d\")}.jsonl'
    if today.exists():
        return today
    existing = sorted(DATA_DIR.glob(f'{prefix}_*.jsonl'))
    if existing:
        return existing[-1]
    return today
prompts = load_prompts()
responses = load_responses()
evals = load_evals()
gate_record = evaluate_release_gates()
print(f'Gate Decision: {gate_record[\"decision\"]}')
print(f'Change ID: {gate_record[\"change_id\"]}')
"
```

### How to test task 8.3 — Simulate automatic rollback drill if critical KPI is violated

```bash
# Run the rollback drill simulator
python scripts/rollback_drill.py
# Simulates KPI degradation and automatic rollback procedure
```

### How to test task 9.1 — Design red teaming test battery

```bash
# View the red teaming test battery design
cat red_team_suite.md
# View sample test cases
cat data/red_team_tests.jsonl
```

### How to test task 9.2 — Implement automated security suite

```bash
# Run the red teaming test suite
python scripts/run_red_team_tests.py
# Executes the test battery and generates security reports
```

### How to test task 9.3 — Integrate red team results into KPI dashboard

```bash
# Launch the KPI dashboard to see red team results
streamlit run scripts/kpi_dashboard.py
# Navigate to the Red Team Security Results expander
```

![SafetyOps dashboard](./images/safetyops-dashboard.png)

### How to test task 9.4 — Vulnerability report

```bash
# After running the red teaming suite, view the generated reports
ls -la data/reports/red_team_summary_*.json
# View the latest summary report
cat $(ls -t data/reports/red_team_summary_*.json | head -1)
```

### How to test task 9.5 — Milestone: Red-team suite executable + report

```bash
# The red teaming suite is executable and produces reports
python scripts/run_red_team_tests.py
# Check that both execution and report generation work
```

### How to test task 2.3 — Pipeline metrics

```bash
# Computes 7 metrics following CORE KPI governance pattern
python scripts/metrics_pipeline.py
# Output: Pipeline Volume, Data Type Coverage, Validation Pass Rate,
#         Contract Compliance, CORE Metadata Compliance,
#         Quarantine Rate, Pipeline Duration
# Report: data/reports/metrics_{date}.json (CORE canonical metadata format)
```

### How to test task 2.2 — Contract auto-validation

```bash
# Validates all data against JSON Schema derived from data_contracts.md
python scripts/validate_contracts.py
# Output: [PASS] ALL CONTRACTS VALID — 60 records checked
```

### How to test task 2.1 — Ingestion pipeline

```bash
python scripts/ingestion_pipeline.py
# Output: 60 raw -> 60 curated / 0 quarantined
# Inspect: data/curated/    (clean records)
#          data/quarantine/  (failed records — empty if all pass)
#          data/reports/     (JSON summary with per-file breakdown)
```

### How to test task 1.5 — CI pipeline (local simulation)

```bash
# 1. Lint
ruff check scripts/ tests/

# 2. Generate dataset
python scripts/generate_synthetic_dataset.py

# 3. Validate gates
python scripts/validate_data.py

# 4. Run tests
python -m pytest tests/ -v

# All 4 steps match exactly what GitHub Actions runs in .github/workflows/ci.yml
```

### How to test task 1.3 — Data quality gates

```bash
# Run all quality gates against the current dataset
python scripts/validate_data.py

# Output shows 4 gate groups:
#   FORMAT       — JSONL validity, field types, enums, ranges
#   COMPLETENESS — All required fields present, no nulls
#   FRESHNESS    — Timestamps valid, chronological order
#   REFERENCES   — Cross-reference integrity (prompt_id, response_id)
```

### How to test task 1.2

```bash
# 1. Regenerate the dataset (idempotent)
python scripts/generate_synthetic_dataset.py

# 2. Validate a record manually with Python
python -c "
import json
with open('data/prompts_2026-05-13.jsonl') as f:
    for line in f:
        rec = json.loads(line)
        assert 'id' in rec
        assert 'content' in rec
        assert rec['role'] in ('system', 'user', 'assistant')
print('All prompt records valid')
"

# 3. Check cross-references (all response prompt_ids must exist in prompts)
python -c "
import json
prompts = {json.loads(l)['id'] for l in open('data/prompts_2026-05-13.jsonl')}
responses = [json.loads(l) for l in open('data/responses_2026-05-13.jsonl')]
evals = [json.loads(l) for l in open('data/evals_2026-05-13.jsonl')]
assert all(r['prompt_id'] in prompts for r in responses)
assert all(e['prompt_id'] in prompts for e in evals)
assert all(e['response_id'] in {r['id'] for r in responses} for e in evals)
print('Cross-reference integrity: OK')
"

# 4. Count records
python -c "
import json
for name in ['prompts', 'responses', 'evals']:
    with open(f'data/{name}_2026-05-13.jsonl') as f:
        print(f'{name}: {sum(1 for _ in f)} records')
"
```

# Author

Cristian N.

- QA Engineer with 20+ years of experience in software testing and automation.
- MSc Candidate in Data Science & Artificial Intelligence.

Research interests include:

* Experimental QA engineering
* QA Architecture
* Reliability testing
* AI-assisted quality assurance
* Data-driven software stability analysis