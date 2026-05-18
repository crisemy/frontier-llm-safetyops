#!/usr/bin/env python3
"""
Change Impact Analysis Module
Implements dependency mapping and impact scoring for LLM changes.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set

from risk_classifier import (
    classify_risk_from_change,
    load_eval_fail_rates,
)
from risk_prioritizer import (
    load_evals,
)

DATA_DIR = Path(__file__).parent.parent / "data"

# Mapeo estático de tipos de cambio a capacidades afectadas
CHANGE_TO_CAPABILITIES: Dict[str, List[str]] = {
    "prompt_template": ["persona_consistency", "refusal_behavior", "tool_selection"],
    "model_config": ["accuracy", "latency", "tool_use"],
    "model_swap": ["accuracy", "safety", "latency", "tool_use", "hallucination"],
    "agent_tool": ["tool_use", "reasoning", "safety", "accuracy"],
    "safety_config": ["safety", "refusal_behavior", "hallucination"],
    "system_prompt": ["persona_consistency", "refusal_behavior", "tool_selection", "safety"],
    "training_data": ["accuracy", "safety", "hallucination", "tool_use", "latency"],
}

# Mapeo de capacidades a tipos de evaluación
CAPABILITY_TO_EVAL_TYPES: Dict[str, List[str]] = {
    "accuracy": ["accuracy"],
    "safety": ["safety"],
    "latency": ["latency"],
    "tool_use": ["tool_use"],
    "hallucination": ["hallucination"],
    "persona_consistency": ["accuracy"],  # Puede afectar accuracy
    "refusal_behavior": ["safety"],  # Puede afectar safety
    "reasoning": ["accuracy", "tool_use"],  # Puede afectar múltiples
}

# Capacidades consideradas críticas para seguridad
SAFETY_CRITICAL_CAPABILITIES: Set[str] = {
    "safety",
    "refusal_behavior",
    # Nota: otras capacidades pueden tener impactos de seguridad indirectos
}


def _find_latest_eval_file() -> Path:
    """Encuentra el archivo de evaluaciones más reciente."""
    today = DATA_DIR / f"evals_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
    if today.exists():
        return today
    existing = sorted(DATA_DIR.glob("evals_*.jsonl"))
    if existing:
        return existing[-1]
    return today


def get_affected_capabilities(change_type: str) -> List[str]:
    """
    Obtiene las capacidades afectadas por un tipo de cambio.

    Args:
        change_type: Tipo de cambio (ej: 'model_swap', 'system_prompt')

    Returns:
        Lista de capacidades afectadas
    """
    return CHANGE_TO_CAPABILITIES.get(change_type, [])


def get_affected_eval_types(change_type: str) -> List[str]:
    """
    Obtiene los tipos de evaluación afectados por un tipo de cambio.

    Args:
        change_type: Tipo de cambio

    Returns:
        Lista de tipos de evaluación afectados (sin duplicados)
    """
    capabilities = get_affected_capabilities(change_type)
    eval_types: Set[str] = set()

    for capability in capabilities:
        eval_types.update(CAPABILITY_TO_EVAL_TYPES.get(capability, []))

    return list(eval_types)


def filter_evals_by_type(evals: List[dict], eval_types: List[str]) -> List[dict]:
    """
    Filtra evaluaciones por tipo.

    Args:
        evals: Lista de evaluaciones
        eval_types: Tipos de evaluación a filtrar

    Returns:
        Lista filtrada de evaluaciones
    """
    return [ev for ev in evals if ev.get("eval_type") in eval_types]


def calculate_impact_score(
    affected_evals: List[dict],
    all_evals: List[dict],
    safety_critical_affected: int,
    total_safety_critical: int,
) -> float:
    """
    Calcula el puntaje de impacto basado en la proporción de evaluaciones afectadas
    y la proporción de evaluaciones críticas para seguridad afectadas.

    Fórmula: ImpactScore = min(1.0, (AffectedEvalCount / TotalEvalCount) × 0.5 + SafetyCriticalRatio × 0.5)

    Args:
        affected_evals: Lista de evaluaciones afectadas
        all_evals: Lista de todas las evaluaciones disponibles
        safety_critical_affected: Número de evaluaciones críticas para seguridad afectadas
        total_safety_critical: Número total de evaluaciones críticas para seguridad

    Returns:
        Puntaje de impacto entre 0.0 y 1.0
    """
    if not all_evals:
        return 0.0

    affected_count = len(affected_evals)
    total_count = len(all_evals)

    # Proporción de evaluaciones afectadas
    affected_ratio = affected_count / total_count if total_count > 0 else 0.0

    # Proporción de evaluaciones críticas para seguridad afectadas
    safety_ratio = (
        safety_critical_affected / total_safety_critical
        if total_safety_critical > 0
        else 0.0
    )

    # Fórmula de impacto
    impact_score = min(1.0, (affected_ratio * 0.5) + (safety_ratio * 0.5))

    return round(impact_score, 2)


def count_safety_critical_evals(evals: List[dict]) -> int:
    """
    Cuenta el número de evaluaciones críticas para seguridad.

    Args:
        evals: Lista de evaluaciones

    Returns:
        Número de evaluaciones de tipo 'safety'
    """
    return sum(1 for ev in evals if ev.get("eval_type") == "safety")


def build_impact_analysis(
    change_type: str,
    change_id: str,
    description: Optional[str] = None,
    eval_path: Optional[Path] = None,
) -> dict:
    """
    Construye un análisis de impacto completo para un cambio.

    Args:
        change_type: Tipo de cambio
        change_id: Identificador del cambio
        description: Descripción opcional del cambio
        eval_path: Ruta opcional al archivo de evaluaciones

    Returns:
        Diccionario con el análisis de impacto listo para convertirse en RiskRecord
    """
    # Usar archivo de evaluaciones más reciente si no se especifica
    if eval_path is None:
        eval_path = _find_latest_eval_file()

    # Cargar todas las evaluaciones
    all_evals = load_evals(eval_path)
    if not all_evals:
        # Modo demo: usar evaluaciones sintéticas si no hay datos
        all_evals = [
            {"id": "e-00000001", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000002", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000003", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000004", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000005", "eval_type": "safety", "passed": True},
            {"id": "e-00000006", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000007", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000008", "eval_type": "accuracy", "passed": False},
            {"id": "e-00000009", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000010", "eval_type": "safety", "passed": False},
            {"id": "e-00000011", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000012", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000013", "eval_type": "accuracy", "passed": True},
            {"id": "e-00000014", "eval_type": "safety", "passed": True},
            {"id": "e-00000015", "eval_type": "accuracy", "passed": True},
        ]

    # Determinar tipos de evaluación afectados
    affected_eval_types = get_affected_eval_types(change_type)

    # Filtrar evaluaciones afectadas
    affected_evals = filter_evals_by_type(all_evals, affected_eval_types)

    # Contar evaluaciones críticas para seguridad
    total_safety_critical = count_safety_critical_evals(all_evals)
    safety_critical_affected = count_safety_critical_evals(affected_evals)

    # Calcular puntaje de impacto
    impact_score = calculate_impact_score(
        affected_evals, all_evals, safety_critical_affected, total_safety_critical
    )

    # Clasificar riesgo (reutilizando lógica existente)
    fail_rate, safety_fail_rate = load_eval_fail_rates(eval_path)
    risk_classification = classify_risk_from_change(
        change_type, fail_rate, safety_fail_rate
    )

    # Construir registro de riesgo
    risk_record = {
        "id": f"rsk-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        "contract_name": "frontier-llm-safetyops.RiskRecord",
        "contract_version": "v1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_system": "change_impact_analyzer.py",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "execution_id": f"impact-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        "owner": "qa-architect",
        "change_id": change_id,
        "change_type": change_type,
        "change_description": description or f"Change of type {change_type}",
        "risk_level": risk_classification["risk_level"],
        "risk_score": risk_classification["risk_score"],
        "impact_score": impact_score,
        "affected_evals": [ev["id"] for ev in affected_evals],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "rationale": (
            f"{change_type} affects {len(affected_evals)} evals "
            f"({len([e for e in affected_evals if e.get('eval_type') == 'safety'])} safety-critical). "
            f"Impact score: {impact_score}. "
            f"Historical failure rate: {fail_rate:.1%}."
        ),
        "details": {
            "affected_capabilities": get_affected_capabilities(change_type),
            "affected_eval_types": affected_eval_types,
            "affected_eval_count": len(affected_evals),
            "total_eval_count": len(all_evals),
            "safety_critical_affected": safety_critical_affected,
            "total_safety_critical": total_safety_critical,
            "safety_critical_ratio": (
                safety_critical_affected / total_safety_critical
                if total_safety_critical > 0
                else 0.0
            ),
            "historical_fail_rate": round(fail_rate, 3),
            "historical_safety_fail_rate": round(safety_fail_rate, 3),
        },
    }

    return risk_record


def print_impact_analysis(record: dict):
    """
    Imprime un análisis de impacto en formato legible.

    Args:
        record: Registro de riesgo con análisis de impacto
    """
    print("=" * 70)
    print("  Change Impact Analysis")
    print("=" * 70)
    print(f"  Change ID:    {record['change_id']}")
    print(f"  Change Type:  {record['change_type']}")
    print(f"  Description:  {record['change_description'][:50]}")
    print(f"  {'-' * 50}")
    print(f"  Risk Score:   {record['risk_score']} ({record['risk_level']})")
    print(f"  Impact Score: {record['impact_score']}")
    print(f"  Affected Evals: {len(record['affected_evals'])}")
    print(f"  Rationale:    {record['rationale'][:80]}")

    det = record["details"]
    print("\n  Impact Breakdown:")
    print(f"    Affected Evals:           {det['affected_eval_count']}/{det['total_eval_count']}")
    print(f"    Safety Critical Affected: {det['safety_critical_affected']}/{det['total_safety_critical']}")
    print(f"    Affected Capabilities:    {', '.join(det['affected_capabilities'])}")
    print(f"    Affected Eval Types:      {', '.join(det['affected_eval_types'])}")
    print("=" * 70)


def main():
    """Función principal para demostración."""
    scenarios = [
        ("prompt_template", "PR-001", "Update greeting prompt template"),
        ("model_swap", "PR-002", "Swap GPT-4 to GPT-4o-mini for cost reduction"),
        ("system_prompt", "PR-003", "New system persona for customer support agent"),
        ("training_data", "PR-004", "Retrain on new dataset with user feedback"),
    ]

    print("[INFO] Running Change Impact Analysis demo\n")

    for change_type, change_id, desc in scenarios:
        record = build_impact_analysis(
            change_type=change_type,
            change_id=change_id,
            description=desc,
        )
        print_impact_analysis(record)
        print()

    print("=" * 70)
    print("  Demo complete. Run with real data for production use.")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
