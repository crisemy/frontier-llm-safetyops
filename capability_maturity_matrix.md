# Capability Maturity Matrix

## Purpose
Medir la madurez real de capacidades del CORE para priorizar mejoras por impacto, riesgo y evidencia.

## Scope
- Skills del CORE (`skills/*.md`).
- Workflows del CORE (`workflows/*.md`).
- Regla: cada capacidad debe tener estado, evidencia, riesgo y siguiente paso.

## Maturity Scale (Task 14)
- `Draft`: definicion inicial documentada; sin evidencia operativa consistente.
- `Operational`: uso real repetible en al menos un contexto/proyecto con criterio tecnico claro.
- `Scaled`: uso estable en multiples proyectos con trazabilidad de resultados.
- `Optimized`: mejora continua basada en KPIs, feedback loop y ajustes sistematicos.

## Standard Assessment Criteria (Task 14)
| Level | Minimum Evidence | Risk Profile | Decision Rule |
|---|---|---|---|
| Draft | Documento y reglas base | Medio/Alto por falta de validacion | Mantener exploratorio |
| Operational | Flujo definido + criterio de ejecucion reproducible | Medio controlado | Puede usarse con supervision |
| Scaled | Evidencia en multiples contextos | Medio/Bajo | Estandar del CORE |
| Optimized | KPIs con mejora sostenida | Bajo | Referencia para evolucion |

## Evaluation Rules
- No asignar `Scaled` u `Optimized` sin evidencia verificable.
- Si falta evidencia, la capacidad queda en `Draft` o `Operational`.
- Toda clasificacion debe incluir riesgo actual y proximo paso.

## Skills Assessment (Tasks 15-18)
| Capability Type | Capability Name | Current Status | Evidence | Current Risk | Next Step | Owner | Last Update |
|---|---|---|---|---|---|---|---|
| Skill | ai_system_design.md | Operational | Principios y componentes definidos para integracion AI + oversight humano | Medium | Vincular con KPI governance y casos reales | QA+DS | 2026-05-12 |
| Skill | applied_ml.md | Operational | Tecnicas y modelos definidos para priorizacion/prediccion | Medium | Formalizar metricas por caso y baseline | DS | 2026-05-12 |
| Skill | change_impact_analysis.md | Operational | Inputs/outputs, estrategia por capas y anti-patrones claros | Medium | Conectar con data contracts y validacion historica | QA+DS | 2026-05-12 |
| Skill | data_collection.md | Draft | Fuentes y restricciones definidas, sin contrato de datos formal | High | Completar Task 25-30 (contratos y calidad) | DS | 2026-05-12 |
| Skill | data_engineering.md | Draft | Capacidad declarada, sin pipeline ni esquema validado en CORE | High | Definir dataset schemas y ownership operativo | DS | 2026-05-12 |
| Skill | experimentation.md | Draft | Enfoque y tooling listados, sin protocolo unificado en CORE | Medium | Estandarizar experiment card y criterios de salida | DS+Research | 2026-05-12 |
| Skill | failure_analysis.md | Operational | Taxonomia de salida y restricciones de evidencia bien definidas | Medium | Integrar trazabilidad con reportes de CI | QA | 2026-05-12 |
| Skill | observability_engineering.md | Draft | Stack y casos de uso definidos, sin integracion observability-QA formal | Medium | Definir mapa minimo de señales y ownership | QA+DS | 2026-05-12 |
| Skill | performance_testing.md | Draft | Framework de metricas y herramientas definido, sin workflow conectado | Medium | Integrar umbrales en pipeline/risk decisions | QA | 2026-05-12 |
| Skill | qa_observability.md | Operational | KPI/metricas de calidad y casos de uso descritos para monitoreo | Medium | Conectar a kpi_governance.md con formulas canonicas | QA+DS | 2026-05-12 |
| Skill | quality_economics.md | Draft | Concepto de costo-riesgo definido, sin modelo operativo documentado | Medium | Definir formula de costo de ejecucion vs riesgo | QA+DS | 2026-05-12 |
| Skill | test_data_management.md | Draft | Tareas clave definidas, falta politica de privacidad/reproducibilidad formal | High | Establecer reglas y contratos de datos de prueba | QA+DS | 2026-05-12 |
| Skill | test_prioritization.md | Operational | Estrategia heuristica+ML, override humano y constraints definidos | Medium | Validar precision en ciclos reales y feedback loop | QA+DS | 2026-05-12 |

## Workflows Assessment (Tasks 15-18)
| Capability Type | Capability Name | Current Status | Evidence | Current Risk | Next Step | Owner | Last Update |
|---|---|---|---|---|---|---|---|
| Workflow | ci_pipeline_workflow.md | Operational | Flujo E2E definido (contexto, impacto, priorizacion, ejecucion, reporte) | Medium | Agregar gates por KPI y tiempos objetivo | QA | 2026-05-12 |
| Workflow | regression_workflow.md | Operational | Modos por riesgo y driver de decision explicitos | Medium | Vincular thresholds de riesgo cuantitativos | QA | 2026-05-12 |
| Workflow | risk_based_testing.md | Operational | Secuencia completa con QA review y feedback loop definidos | Medium | Formalizar input schema y resultados esperados | QA+DS | 2026-05-12 |

## Summary Snapshot
- Total capabilities: 16
- Operational: 8
- Draft: 8
- Scaled: 0
- Optimized: 0

## Notes
- Esta asignacion inicial es conservadora y basada en evidencia documental actual del CORE.
- La promocion a `Scaled` requiere evidencia multi-proyecto.
- La promocion a `Optimized` requiere KPIs con mejora sostenida.
