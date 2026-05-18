#!/usr/bin/env python3
"""
Integración entre Change Impact Analysis y Risk-Based Prioritization.
Demuestra cómo el análisis de impacto mejora la priorización de evaluaciones.
"""

from pathlib import Path

from change_impact_analyzer import build_impact_analysis
from risk_prioritizer import print_report, prioritize_evals

DATA_DIR = Path(__file__).parent.parent / "data"


def run_integrated_analysis(change_type: str, change_id: str, description: str = None):
    """
    Ejecuta un análisis integrado: primero análisis de impacto, luego priorización.

    Args:
        change_type: Tipo de cambio
        change_id: Identificador del cambio
        description: Descripción opcional
    """
    print(f"\n{'='*80}")
    print(f"  INTEGRATED ANALYSIS: {change_type.upper()} ({change_id})")
    print(f"{'='*80}")

    # Paso 1: Análisis de Impacto
    impact_record = build_impact_analysis(
        change_type=change_type,
        change_id=change_id,
        description=description,
    )

    print("\nSTEP 1: CHANGE IMPACT ANALYSIS")
    print("-" * 40)
    print(f"Change Type:     {impact_record['change_type']}")
    print(f"Risk Level:      {impact_record['risk_level']} (Score: {impact_record['risk_score']})")
    print(f"Impact Score:    {impact_record['impact_score']}")
    print(f"Affected Evals:  {len(impact_record['affected_evals'])}")
    print(f"Rationale:       {impact_record['rationale'][:100]}...")

    # Paso 2: Priorización de Evaluaciones Basada en Impacto
    evals_path = Path(__file__).parent.parent / "data" / f"evals_{Path(__file__).parent.parent.name.split('_')[0] if '_' in Path(__file__).parent.parent.name else '2026-05-14'}.jsonl"
    if not evals_path.exists():
        # Usar el archivo más reciente disponible
        evals_path = sorted(Path(__file__).parent.parent.glob("data/evals_*.jsonl"))[-1]

    all_evals = []
    try:
        import json
        with open(evals_path) as f:
            all_evals = [json.loads(line) for line in f if line.strip()]
    except Exception:
        # Fallback a datos de demostración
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

    # Ejecutar priorización con el tipo de cambio
    prioritization_result = prioritize_evals(
        change_type=change_type,
        evals=all_evals,
    )

    print("\nSTEP 2: RISK-BASED TEST PRIORITIZATION")
    print("-" * 40)
    print_report(prioritization_result)

    # Mostrar correlación entre impacto y priorización
    print("\nCORRELATION BETWEEN IMPACT AND PRIORITIZATION")
    print("-" * 40)
    high_priority_count = prioritization_result["result"]["high_priority_count"]
    total_affected = len(impact_record["affected_evals"])
    print(f"High Priority Evals:  {high_priority_count}")
    print(f"Total Affected Evals: {total_affected}")
    print(f"Coverage:             {high_priority_count}/{total_affected} "
          f"({(high_priority_count/total_affected*100) if total_affected > 0 else 0:.1f}%) of affected evals are high priority")

    return impact_record, prioritization_result


def main():
    """Ejecutar análisis integrado para múltiples escenarios."""
    scenarios = [
        ("prompt_template", "PR-001", "Update greeting prompt template"),
        ("model_swap", "PR-002", "Swap GPT-4 to GPT-4o-mini for cost reduction"),
        ("system_prompt", "PR-003", "New system persona for customer support agent"),
        ("training_data", "PR-004", "Retrain on new dataset with user feedback"),
    ]

    print("STARTING INTEGRATED CHANGE IMPACT ANALYSIS & PRIORITIZATION")

    results = []
    for change_type, change_id, desc in scenarios:
        impact_record, prioritization_result = run_integrated_analysis(
            change_type, change_id, desc
        )
        results.append({
            "change_type": change_type,
            "change_id": change_id,
            "impact_record": impact_record,
            "prioritization_result": prioritization_result,
        })

    print(f"\n{'='*80}")
    print("  INTEGRATED ANALYSIS COMPLETE")
    print(f"{'='*80}")
    print("Change Impact Analysis successfully integrated with Risk-Based Prioritization")
    print("Impact scores inform risk levels which drive evaluation prioritization")
    print("Affected evaluations are identified and prioritized based on risk and criticality")

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
