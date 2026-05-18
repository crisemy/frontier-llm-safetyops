# Weekly Plan — Frontier LLM QA & SafetyOps Platform

---

## Week 1 — Dataset & Contracts

- [x] **1.1** Define `data_contracts.md` schemas (inputs, outputs, types)
- [x] **1.2** Create synthetic prompt/response dataset for evaluation (mock)
- [x] **1.3** Establish _data quality gates_ (format, completeness, freshness)
- [x] **1.4** Document prioritization, impact, and failure contracts
- [x] **1.5** Initial repo setup + CI pipeline (GitHub Actions + contract linting)

## Week 2 — CI Ingestion Pipeline

- [x] **2.1** Implement ingestion pipeline: raw → validated → curated
- [x] **2.2** Add automatic validation against `data_contracts.md` in CI
- [x] **2.3** Data quality pipeline metrics (volume, errors, coverage)
- [x] **2.4** Unit tests for pipeline
- [x] **2.5** **Milestone:** Functional pipeline with mock dataset + green CI

## Week 3 — Regression Prioritization v1

- [x] **3.1** Design _risk-based test prioritization_ algorithm (Phase 1: Heuristic)
- [x] **3.2** Implement risk classifier (low/medium/high) per change
- [x] **3.3** Integrate with `capability_maturity_matrix.md` for priority weight
- [x] **3.4** Prioritizer coverage test
- [x] **3.5** **Milestone:** Prioritization demo with 3 change scenarios

## Week 4 — Change Impact Analysis v1

- [x] **4.1** Implement change impact analysis for prompts/models
- [x] **4.2** Dependency mapping: change → affected evals → risk
- [x] **4.3** Simple impact dashboard (which tests would break)
- [x] **4.4** Regression tests with edge cases
- [x] **4.5** **Milestone:** Change impact module integrated with prioritization

## Week 5 — Automatic Prompt/Agent Evals

- [x] **5.1** Integrate OpenAI Evals API (or similar) for automatic evals
- [x] **5.2** Implement _agent evals_ (tool use, safety, accuracy, latency)
- [x] **5.3** Eval results reporting (pass/fail/score)
- [x] **5.4** Integration tests with eval API
- [x] **5.5** **Milestone:** Eval suite executable in CI

## Week 6 — KPI Dashboard

- [x] **6.1** Define KPIs in `kpi_governance.md` (leakage, flakiness, CFR, precision/recall)
- [x] **6.2** Build executive dashboard (Streamlit/Grafana or similar)
- [x] **6.3** Connect eval pipeline → dashboard in real time
- [x] **6.4** Visual thresholds (red/yellow/green) per KPI
- [x] **6.5** **Milestone:** Functional dashboard with real pipeline data

## Week 7 — Override Protocol + Human-in-the-loop

- [x] **7.1** Implement `human_override_protocol.md` as code (approval API)
- [x] **7.2** Simple UI for human review of automatic decisions
- [x] **7.3** Auditable logging of all overrides (who, when, why)
- [x] **7.4** Security tests for override flow
- [x] **7.5** **Milestone:** Functional override with traceability

## Week 8 — Gates Go/No-Go + Rollback Drills

- [x] **8.1** Implement _release gates_ based on KPIs and evals
- [x] **8.2** Go (pass), No-Go (block), Warning (override required) logic
- [x] **8.3** Simulate automatic rollback drill if critical KPI is violated
- [x] **8.4** Rollback procedure documentation
- [x] **8.5** **Milestone:** Functional gates + documented drill

## Week 9 — Red-Team Suite

- [x] **9.1** Design red teaming test battery (jailbreaks, prompt injection, etc.)
- [x] **9.2** Implement automated security suite
- [x] **9.3** Integrate red team results into KPI dashboard
- [x] **9.4** Vulnerability report
- [x] **9.5** **Milestone:** Red-team suite executable + report

## Week 10 — Final Executive Report

 - [x] **10.1** Consolidate all results into "2027 Quality Blueprint"
- [x] **10.2** Prepare demo with 3 release scenarios (low/medium/high risk)
- [x] **10.3** Evidence of automatic decisions + human overrides + KPI impact
- [x] **10.4** Publish as case study in README.md
- [x] **10.5** **Final deliverable:** Complete portfolio demo-ready for interviews/clients
