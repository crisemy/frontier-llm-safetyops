# AI Research Backlog

## Purpose
Priorizar y ejecutar investigacion aplicada de IA para mejorar decisiones de calidad en el CORE con impacto medible y riesgo controlado.

## Prioritization Framework
- Impacto esperado en leakage, flakiness, tiempo de regresion o precision de riesgo.
- Costo estimado de implementacion/experimento.
- Riesgo tecnico/operativo.
- Time-to-signal (tiempo hasta obtener evidencia util).

## Decision Labels
- `Productizar`: pasa a roadmap operativo.
- `Pausar`: requiere dependencias o mas datos.
- `Descartar`: bajo valor o riesgo/costo no justificado.

## Hypothesis Backlog (Task 38)

### H1 - Flaky Test Clustering with Embeddings
- Problem: deteccion reactiva de flakiness y alto costo de debugging.
- Hypothesis: agrupar errores por embeddings de logs reduce tiempo de RCA flaky.
- Experiment: comparar clustering embedding vs reglas actuales en 3 ciclos de CI.
- Cost: Medio.
- Risk: Medio (calidad de logs).
- Success Criteria:
  - Reduccion >=20% en tiempo de clasificacion de flakies.
  - Precision de cluster >=0.70 validada por QA.
- Decision Gate: `Productizar` si cumple ambos criterios; sino `Pausar`.

### H2 - Risk-Aware Regression Optimization
- Problem: subset de regresion no siempre captura fallas criticas.
- Hypothesis: combinar risk score + criticidad negocio + change impact mejora recall critico.
- Experiment: A/B en releases comparando subset actual vs subset risk-aware.
- Cost: Medio.
- Risk: Alto (falsos negativos criticos).
- Success Criteria:
  - Recall de fallas criticas >=0.85.
  - Reduccion de tiempo regresion >=15% sin subir leakage.
- Decision Gate: `Productizar` con guardrails si cumple; `Descartar` si aumenta leakage.

### H3 - LLM-Assisted Failure Triage
- Problem: alta variabilidad en clasificacion manual de fallas.
- Hypothesis: LLM con prompt estructurado mejora consistencia de `root_cause_class`.
- Experiment: comparar clasificacion manual vs LLM asistido en lote historico etiquetado.
- Cost: Bajo/Medio.
- Risk: Medio (alucinacion).
- Success Criteria:
  - Macro F1 >=0.70.
  - Unknown rate <=0.25 con evidencia trazable.
- Decision Gate: `Productizar` como asistente (no autonomo) si cumple; `Pausar` si no.

### H4 - Drift Detection for Risk Models
- Problem: degradacion silenciosa de precision del modelo de riesgo.
- Hypothesis: detector de drift temprano reduce decisiones de mala calidad.
- Experiment: monitoreo con alarmas PSI/KS sobre 4 ciclos de release.
- Cost: Bajo.
- Risk: Bajo.
- Success Criteria:
  - 100% de degradaciones significativas detectadas antes de 2 ciclos.
  - Falsas alarmas <=20%.
- Decision Gate: `Productizar` si mantiene sensibilidad y bajo ruido.

### H5 - Synthetic Test Data for Rare Risk Scenarios
- Problem: pocos casos de fallas criticas para entrenar/evaluar.
- Hypothesis: datos sinteticos controlados mejoran robustez de modelos sin leakage.
- Experiment: entrenar con y sin sinteticos, validar en holdout real temporal.
- Cost: Medio/Alto.
- Risk: Alto (desalineacion con realidad).
- Success Criteria:
  - Mejora >=10% en recall high risk sin caida >5% precision.
  - Sin evidencia de overfitting a sinteticos.
- Decision Gate: `Pausar` si no hay mejora robusta; `Productizar` parcial si mejora estable.

### H6 - Adaptive Thresholding by Release Criticality
- Problem: mismo umbral de riesgo para releases heterogeneos.
- Hypothesis: umbrales adaptativos por criticidad mejoran balance precision/recall.
- Experiment: simulacion retroactiva + piloto en 2 releases.
- Cost: Bajo.
- Risk: Medio.
- Success Criteria:
  - Mejora neta de F1 high risk >=8%.
  - Sin aumento de false negatives criticos.
- Decision Gate: `Productizar` si mejora balance sin comprometer seguridad.

### H7 - Root-Cause Knowledge Graph
- Problem: repeticion de fallas sin aprendizaje transversal.
- Hypothesis: grafo causa-modulo-test acelera diagnostico y prevencion.
- Experiment: construir POC con historico de fallas de 1 dominio.
- Cost: Alto.
- Risk: Medio/Alto (esfuerzo de modelado).
- Success Criteria:
  - Reduccion >=20% en tiempo medio de RCA.
  - Reutilizacion de patrones en >=30% de fallas nuevas.
- Decision Gate: `Pausar` hasta contar con data contracts maduros y taxonomia estable.

### H8 - Prompt-Routed QA Copilot for Exploratory Testing
- Problem: baja sistematicidad en cobertura exploratoria.
- Hypothesis: copilot guiado por riesgo/impacto aumenta cobertura efectiva.
- Experiment: sesiones exploratorias con y sin copilot en mismo scope funcional.
- Cost: Bajo.
- Risk: Medio.
- Success Criteria:
  - +15% hallazgos relevantes por hora.
  - Tasa de falsos hallazgos <=20%.
- Decision Gate: `Productizar` como soporte si cumple; `Descartar` si ruido alto.

## Backlog Ordering
1. H2 - Risk-Aware Regression Optimization
2. H4 - Drift Detection for Risk Models
3. H3 - LLM-Assisted Failure Triage
4. H6 - Adaptive Thresholding by Release Criticality
5. H1 - Flaky Test Clustering with Embeddings
6. H8 - Prompt-Routed QA Copilot
7. H5 - Synthetic Test Data
8. H7 - Root-Cause Knowledge Graph

## Execution Cadence
- Weekly research sync: estado de experimentos y bloqueos.
- Per release checkpoint: impacto potencial en KPIs operativos.
- Monthly decision board: Productizar / Pausar / Descartar.

## Traceability Fields (for each experiment run)
- `hypothesis_id`
- `dataset_version`
- `model_or_prompt_version`
- `evaluation_window`
- `result_summary`
- `decision`
- `decision_rationale`

## Versioning
- Version: `v1.0`
- Last update: `2026-05-12`
- Owners: IA Research + DS Lead + QA Architect
