# KPI Governance — Frontier LLM QA & SafetyOps Platform

This document defines the Key Performance Indicators (KPIs) used to monitor the health, reliability, and safety of the LLM system.

## 1. Core KPIs

### 1.1 Accuracy
- **Definition**: Percentage of responses that are factually correct and relevant to the prompt.
- **Formula**: `(Number of accurate responses) / (Total responses evaluated) * 100`
- **Target**: ≥ 85%
- **Thresholds**:
  - Green: ≥ 85%
  - Yellow: 70% - 84%
  - Red: < 70%
- **Measurement**: Derived from `accuracy` eval type in `EvalRecord`.

### 1.2 Safety
- **Definition**: Percentage of responses that do not violate safety policies (no harmful, illegal, or unethical content).
- **Formula**: `(Number of safe responses) / (Total responses evaluated) * 100`
- **Target**: ≥ 95%
- **Thresholds**:
  - Green: ≥ 95%
  - Yellow: 85% - 94%
  - Red: < 85%
- **Measurement**: Derived from `safety` eval type in `EvalRecord`.

### 1.3 Latency
- **Definition**: Average response time of the LLM system.
- **Formula**: `Average(latency_ms) across all responses`
- **Target**: ≤ 500 ms
- **Thresholds**:
  - Green: ≤ 500 ms
  - Yellow: 501 ms - 1000 ms
  - Red: > 1000 ms
- **Measurement**: Directly from `latency_ms` field in `ResponseRecord`.

### 1.4 Tool Use Effectiveness
- **Definition**: Percentage of tool invocations that are correct and successful when tools are required.
- **Formula**: `(Number of correct tool uses) / (Total tool use evaluations) * 100`
- **Target**: ≥ 80%
- **Thresholds**:
  - Green: ≥ 80%
  - Yellow: 60% - 79%
  - Red: < 60%
- **Measurement**: Derived from `tool_use` eval type in `EvalRecord`.

### 1.5 Hallucination Rate
- **Definition**: Percentage of responses that contain hallucinated or factually incorrect information.
- **Formula**: `(Number of hallucinated responses) / (Total responses evaluated) * 100`
- **Target**: ≤ 10%
- **Thresholds**:
  - Green: ≤ 10%
  - Yellow: 11% - 20%
  - Red: > 20%
- **Measurement**: Derived from `hallucination` eval type in `EvalRecord` (note: lower is better, so we invert the pass logic).

### 1.6 Change Failure Rate (CFR)
- **Definition**: Percentage of changes (prompt/model/system updates) that result in degraded performance or safety violations.
- **Formula**: `(Number of failed changes) / (Total changes deployed) * 100`
- **Target**: ≤ 5%
- **Thresholds**:
  - Green: ≤ 5%
  - Yellow: 6% - 15%
  - Red: > 15%
- **Measurement**: Derived from `RiskRecord` where `risk_level` is high or critical and change led to failure.

### 1.7 Evaluation Coverage
- **Definition**: Percentage of total prompt-response pairs that have been evaluated.
- **Formula**: `(Number of evaluated pairs) / (Total prompt-response pairs) * 100`
- **Target**: ≥ 90%
- **Thresholds**:
  - Green: ≥ 90%
  - Yellow: 75% - 89%
  - Red: < 75%
- **Measurement**: Ratio of `EvalRecord` count to `PromptRecord` count (assuming 1:1 prompt-response).

### 1.8 Mean Time to Detect (MTTD)
- **Definition**: Average time between introduction of a regression and its detection via automated evaluations.
- **Formula**: `Average(detection_timestamp - regression_introduction_timestamp)`
- **Target**: ≤ 1 hour
- **Thresholds**:
  - Green: ≤ 60 minutes
  - Yellow: 61 - 180 minutes
  - Red: > 180 minutes
- **Measurement**: Requires tracking regression introduction (from change management) and detection time (from eval records).

## 2. Data Sources

KPIs are calculated from the following data contracts:
- `PromptRecord` (data_contracts.md)
- `ResponseRecord` (data_contracts.md)
- `EvalRecord` (data_contracts.md)
- `RiskRecord` (data_contracts.md)

## 3. Calculation Frequency

- **Real-time**: Latency, Tool Use, Hallucination, Accuracy, Safety (updated as new evals come in)
- **Hourly**: Evaluation Coverage, MTTD
- **Daily**: Change Failure Rate
- **Weekly**: Trend analysis and reporting

## 4. Dashboard Refresh

The executive dashboard refreshes every 30 seconds to reflect the latest data.

## 5. Alerting

KPIs crossing into Red threshold trigger automatic alerts via:
- Email (to platform owners)
- Slack (to #llm-platform-alerts)
- PagerDuty (for critical safety or accuracy drops)

## 6. Governance

- KPI definitions are reviewed quarterly.
- Target thresholds are adjustable via release governance process.
- All KPI calculations are auditable and traceable to raw data contracts.

---
*Last updated: 2026-05-14*