#!/usr/bin/env python3
"""
Simple Impact Dashboard
Shows which evaluations would be affected by a given change.
"""

from pathlib import Path
from typing import Dict, List, Optional

from change_impact_analyzer import build_impact_analysis

DATA_DIR = Path(__file__).parent.parent / "data"


def generate_impact_dashboard(
    change_type: str,
    change_id: str,
    description: Optional[str] = None,
    eval_path: Optional[Path] = None,
) -> str:
    """
    Genera un reporte de impacto simple en formato texto.

    Args:
        change_type: Tipo de cambio
        change_id: Identificador del cambio
        description: Descripción opcional
        eval_path: Ruta opcional al archivo de evaluaciones

    Returns:
        Reporte de impacto como string
    """
    # Generar análisis de impacto
    impact_record = build_impact_analysis(
        change_type=change_type,
        change_id=change_id,
        description=description,
        eval_path=eval_path,
    )

    # Formatear reporte simple
    report_lines = [
        "=" * 60,
        "IMPACT DASHBOARD - Which tests would break?",
        "=" * 60,
        f"Change ID:     {impact_record['change_id']}",
        f"Change Type:   {impact_record['change_type']}",
        f"Description:   {impact_record['change_description']}",
        f"Timestamp:     {impact_record['generated_at']}",
        "",
        "IMPACT SUMMARY:",
        f"  Risk Level:          {impact_record['risk_level']}",
        f"  Risk Score:          {impact_record['risk_score']}",
        f"  Impact Score:        {impact_record['impact_score']}",
        f"  Evaluations Affected:{len(impact_record['affected_evals'])}",
        "",
        "AFFECTED EVALUATIONS:",
    ]

    # Agrupar evaluaciones por tipo para mejor visualización
    evals_by_type: Dict[str, List[str]] = {}
    for eval_id in impact_record["affected_evals"]:
        # En una implementación real, buscaríamos el tipo de cada eval_id
        # Para simplificar, usaremos un mapeo básico basado en el ID o asumiremos tipos
        eval_type = "unknown"  # Placeholder
        if eval_id not in evals_by_type:
            evals_by_type[eval_type] = []
        evals_by_type[eval_type].append(eval_id)

    # Mostrar evaluaciones afectadas (limitado para legibilidad)
    affected_list = impact_record["affected_evals"]
    if len(affected_list) <= 10:
        for eval_id in affected_list:
            report_lines.append(f"  - {eval_id}")
    else:
        # Mostrar primeros 5 y últimos 5 si hay muchos
        for eval_id in affected_list[:5]:
            report_lines.append(f"  - {eval_id}")
        report_lines.append(f"  ... and {len(affected_list) - 10} more ...")
        for eval_id in affected_list[-5:]:
            report_lines.append(f"  - {eval_id}")

    report_lines.extend([
        "",
        "IMPACT DETAILS:",
        f"  Affected Capabilities: {', '.join(impact_record['details'].get('affected_capabilities', []))}",
        f"  Affected Eval Types:   {', '.join(impact_record['details'].get('affected_eval_types', []))}",
        f"  Safety Critical:       {impact_record['details'].get('safety_critical_affected', 0)}/{impact_record['details'].get('total_safety_critical', 0)}",
        "",
        "RECOMMENDATION:",
    ])

    # Agregar recomendación basada en el nivel de riesgo
    risk_level = impact_record["risk_level"]
    if risk_level == "low":
        report_lines.append("  [PASS] Low risk - Proceed with standard testing")
    elif risk_level == "medium":
        report_lines.append("  [WARN] Medium risk - Enhanced testing recommended")
    elif risk_level == "high":
        report_lines.append("  [FAIL] High risk - Comprehensive testing required")
    else:  # critical
        report_lines.append("  [BLOCK] Critical risk - Block release unless overridden")

    report_lines.extend([
        "",
        "=" * 60,
        "End of Impact Report",
        "=" * 60,
    ])

    return "\n".join(report_lines)


def print_impact_dashboard(
    change_type: str,
    change_id: str,
    description: Optional[str] = None,
    eval_path: Optional[Path] = None,
) -> None:
    """
    Imprime el dashboard de impacto en consola.

    Args:
        change_type: Tipo de cambio
        change_id: Identificador del cambio
        description: Descripción opcional
        eval_path: Ruta opcional al archivo de evaluaciones
    """
    dashboard = generate_impact_dashboard(
        change_type=change_type,
        change_id=change_id,
        description=description,
        eval_path=eval_path,
    )
    print(dashboard)


def main():
    """Función principal para demostración del dashboard."""
    scenarios = [
        ("prompt_template", "PR-DASH-001", "Update customer service greeting"),
        ("model_swap", "PR-DASH-002", "Replace GPT-4 with GPT-4o-mini"),
        ("system_prompt", "PR-DASH-003", "Add new safety guidelines to system prompt"),
    ]

    print("SIMPLE IMPACT DASHBOARD DEMONSTRATION")
    print("Shows which evaluations would be affected by changes\n")

    for change_type, change_id, desc in scenarios:
        print_impact_dashboard(change_type, change_id, desc)
        print("\n")  # Espacio entre reportes


if __name__ == "__main__":
    main()
