# Model Evaluation Policy

## Purpose
Establecer un gate tecnico y operativo para evaluar modelos usados en el CORE (priorizacion, prediccion de riesgo y analitica de fallas) antes de su adopcion.

## Scope
- Modelos heuristico+ML para priorizacion de tests.
- Modelos de prediccion de riesgo de cambio/release.
- Modelos de clasificacion para failure analysis asistido.

## Task 32 - Baseline Heuristico Obligatorio
### Baseline Definition
Todo caso de uso debe compararse contra un baseline simple y explicable antes de promover cualquier modelo ML.

### Baseline by Use Case
- Test Prioritization: scoring heuristico ponderado por `historical_fail_rate`, `business_criticality`, `avg_execution_time_ms`.
- Change Risk Prediction: regla por criticidad del modulo + tipo de cambio + historial de defectos.
- Failure Analysis: clasificacion por reglas (`error signatures` + contexto de entorno).

### Baseline Rule
- Si ML no supera baseline en metricas objetivo durante 2 ciclos consecutivos, queda en modo experimental.

## Task 33 - Metrics by Use Case
### 1) Test Prioritization
- `Precision@K` (K = subset recomendado)
- `Recall de fallas criticas` en subset
- `Execution Time Reduction %` vs full regression

### 2) Change Risk Prediction
- `Precision (High Risk)`
- `Recall (High Risk)`
- `False Negative Rate` para cambios criticos

### 3) Failure Analysis
- `Macro F1` por clase (`test_issue`, `environment_issue`, `product_bug`, `unknown`)
- `Unknown Rate` (incertidumbre declarada)
- `Actionability Rate` (porcentaje de salidas con accion util)

### 4) Global Stability Metrics
- `Drift Alert Rate`
- `Data Quality Pass Rate`
- `Model Recommendation Override Rate`

## Evaluation Protocol
1. Validar calidad de datos de entrada (segun `data_contracts.md`).
2. Ejecutar baseline.
3. Ejecutar modelo candidato con mismo dataset y ventana temporal.
4. Comparar metricas por caso de uso.
5. Revisar explicabilidad y riesgo operacional.
6. Emitir decision: `Go`, `Conditional Go`, `No-Go`.

## Task 34 - Go/No-Go + Rollback
### Go Criteria
- Supera baseline en metricas objetivo del caso de uso.
- No incrementa riesgo critico (especialmente falsos negativos high risk).
- Cumple reglas de explicabilidad minima.
- Cumple reglas anti-leakage y versionado.

### Conditional Go Criteria
- Mejora parcial sobre baseline.
- Riesgo controlado con supervision QA reforzada.
- Plan de remediacion en <= 2 ciclos.

### No-Go Criteria
- No supera baseline.
- Falso negativo high risk por encima de umbral aceptable.
- Evidencia de leakage, drift severo o baja trazabilidad.

### Rollback Triggers
- Caida >10% en metrica principal durante 2 ciclos.
- Incremento sostenido de leakage/CFR asociado a decisiones del modelo.
- Drift no resuelto en 1 ciclo de release.
- Override rate >40% por baja confianza operativa.

### Rollback Procedure
1. Desactivar modelo activo y volver a baseline heuristico.
2. Registrar incidente de modelo con causa raiz.
3. Ejecutar analisis de impacto en releases afectados.
4. Reentrenar/recalibrar y pasar nuevamente por evaluacion completa.

## Thresholds (Initial)
| Use Case | Primary Metric | Minimum | Guardrail |
|---|---|---|---|
| Test Prioritization | Precision@K | >= 0.70 | Recall fallas criticas >= 0.80 |
| Change Risk | Recall High Risk | >= 0.80 | FNR High Risk <= 0.20 |
| Failure Analysis | Macro F1 | >= 0.65 | Unknown Rate <= 0.25 |

## Governance and Ownership
- Owner tecnico: DS Lead.
- Owner operativo: QA Architect.
- Review cadence: por release + revision mensual consolidada.

## Versioning
- Version: `v1.0`
- Last update: `2026-05-12`
- Related docs: `kpi_governance.md`, `data_contracts.md`, `capability_maturity_matrix.md`
