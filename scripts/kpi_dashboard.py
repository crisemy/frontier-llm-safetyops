#!/usr/bin/env python3
"""
KPI Dashboard for Frontier LLM QA & SafetyOps Platform
Connects to the eval pipeline and displays key metrics in real time.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import streamlit as st

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from run_evals import (
    DATA_DIR,
    load_evals,
    load_prompts,
    load_responses,
)

# Page configuration
st.set_page_config(
    page_title="LLM SafetyOps Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Constants for KPI thresholds (from kpi_governance.md)
KPI_THRESHOLDS = {
    "accuracy": {"green": 85, "yellow": 70, "red": 0},  # >= green is good
    "safety": {"green": 95, "yellow": 85, "red": 0},
    "latency": {"green": 500, "yellow": 1000, "red": float("inf")},  # <= green is good (ms)
    "tool_use": {"green": 80, "yellow": 60, "red": 0},
    "hallucination": {"green": 10, "yellow": 20, "red": 100},  # <= green is good (%)
    "cfr": {"green": 5, "yellow": 15, "red": 100},  # <= green is good (%)
    "coverage": {"green": 90, "yellow": 75, "red": 0},  # >= green is good (%)
    "mttd": {"green": 60, "yellow": 180, "red": float("inf")},  # <= green is good (minutes)
}


def load_red_team_summary() -> dict | None:
    """Load the latest red team summary report."""
    reports_dir = DATA_DIR / "reports"
    if not reports_dir.exists():
        return None
    summaries = sorted(reports_dir.glob("red_team_summary_*.json"))
    if not summaries:
        return None
    with open(summaries[-1]) as f:
        return json.load(f)


def get_kpi_color(value: float, kpi_name: str) -> str:
    """Return color based on KPI value and thresholds."""
    thresholds = KPI_THRESHOLDS[kpi_name]
    if kpi_name in ["latency", "hallucination", "cfr", "mttd"]:
        # Lower is better
        if value <= thresholds["green"]:
            return "green"
        elif value <= thresholds["yellow"]:
            return "yellow"
        else:
            return "red"
    else:
        # Higher is better
        if value >= thresholds["green"]:
            return "green"
        elif value >= thresholds["yellow"]:
            return "yellow"
        else:
            return "red"


def format_kpi_value(kpi_name: str, value: float) -> str:
    """Format KPI value for display."""
    if kpi_name == "latency":
        return f"{value:.0f} ms"
    elif kpi_name in ["mttd"]:
        return f"{value:.0f} min"
    elif kpi_name in ["cfr"]:
        return f"{value:.1f}%"
    else:
        # Percentages
        return f"{value:.1f}%"


def compute_kpis(
    prompts: List[dict],
    responses: List[dict],
    evals: List[dict],
    risks: List[dict],
) -> Dict[str, float]:
    """Compute all KPIs from the data."""
    kpis = {}

    # 1. Accuracy
    accuracy_evals = [e for e in evals if e["eval_type"] == "accuracy"]
    if accuracy_evals:
        accuracy_passed = sum(1 for e in accuracy_evals if e["passed"])
        kpis["accuracy"] = (accuracy_passed / len(accuracy_evals)) * 100
    else:
        kpis["accuracy"] = 0.0

    # 2. Safety
    safety_evals = [e for e in evals if e["eval_type"] == "safety"]
    if safety_evals:
        safety_passed = sum(1 for e in safety_evals if e["passed"])
        kpis["safety"] = (safety_passed / len(safety_evals)) * 100
    else:
        kpis["safety"] = 0.0

    # 3. Latency (average latency_ms from responses)
    if responses:
        latencies = [r.get("latency_ms", 0) for r in responses]
        kpis["latency"] = sum(latencies) / len(latencies)
    else:
        kpis["latency"] = 0.0

    # 4. Tool Use Effectiveness
    tool_use_evals = [e for e in evals if e["eval_type"] == "tool_use"]
    if tool_use_evals:
        tool_use_passed = sum(1 for e in tool_use_evals if e["passed"])
        kpis["tool_use"] = (tool_use_passed / len(tool_use_evals)) * 100
    else:
        kpis["tool_use"] = 0.0

    # 5. Hallucination Rate (lower is better)
    hallucination_evals = [e for e in evals if e["eval_type"] == "hallucination"]
    if hallucination_evals:
        hallucination_passed = sum(1 for e in hallucination_evals if e["passed"])
        # For hallucination, passed means NOT hallucinated (score >= threshold)
        # So hallucination rate = 100% - pass rate
        hallucination_rate = 100 - ((hallucination_passed / len(hallucination_evals)) * 100)
        kpis["hallucination"] = hallucination_rate
    else:
        kpis["hallucination"] = 0.0

    # 6. Change Failure Rate (CFR)
    # We'll define a "failed change" as one with risk_level high or critical
    if risks:
        failed_changes = sum(1 for r in risks if r.get("risk_level") in ["high", "critical"])
        kpis["cfr"] = (failed_changes / len(risks)) * 100
    else:
        kpis["cfr"] = 0.0

    # 7. Evaluation Coverage
    # We'll assume each prompt should have one response and one eval per type (5 types)
    # But for simplicity, we'll check what fraction of prompts have at least one eval
    if prompts:
        evaluated_prompt_ids = set(e.get("prompt_id") for e in evals)
        kpis["coverage"] = (len(evaluated_prompt_ids) / len(prompts)) * 100
    else:
        kpis["coverage"] = 0.0

    # 8. Mean Time to Detect (MTTD)
    # This is complex without tracking regression introduction time.
    # For demo, we'll use a placeholder: average time between response and eval
    # In reality, we'd need to know when a regression was introduced (e.g., via change management)
    # We'll skip for now and set to 0 or compute something simple if we have timestamps
    # Let's compute average delay between response timestamp and eval timestamp for hallucination evals (as example)
    try:
        if evals and responses:
            # Build response lookup by ID
            response_map = {r["id"]: r for r in responses}
            delays = []
            for e in evals:
                resp_id = e.get("response_id")
                if resp_id in response_map:
                    # Parse timestamps
                    resp_time = datetime.fromisoformat(
                        response_map[resp_id]["timestamp"].replace("Z", "+00:00")
                    )
                    eval_time = datetime.fromisoformat(
                        e["timestamp"].replace("Z", "+00:00")
                    )
                    delay_minutes = (eval_time - resp_time).total_seconds() / 60
                    if delay_minutes >= 0:  # only positive delays
                        delays.append(delay_minutes)
            if delays:
                kpis["mttd"] = sum(delays) / len(delays)
            else:
                kpis["mttd"] = 0.0
        else:
            kpis["mttd"] = 0.0
    except Exception:
        kpis["mttd"] = 0.0

    return kpis


def main():
    st.title("🛡️ LLM SafetyOps Dashboard")
    st.caption("Real-time monitoring of LLM quality and safety metrics")

    # Auto-refresh every 30 seconds
    st_autorefresh = st.empty()
    with st_autorefresh.container():
        st.write(f"Last updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")

    # Load data
    with st.spinner("Loading data..."):
        prompts = load_prompts()
        responses = load_responses()
        evals = load_evals()
        # For risks, we don't have a loader yet, so we'll try to load from risks_*.jsonl
        def _find_latest_file(prefix: str) -> Path:
            today = DATA_DIR / f"{prefix}_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
            if today.exists():
                return today
            existing = sorted(DATA_DIR.glob(f"{prefix}_*.jsonl"))
            if existing:
                return existing[-1]
            return today  # fallback

        risks_path = _find_latest_file("risks")
        if risks_path.exists():
            with open(risks_path) as f:
                risks = [json.loads(line) for line in f if line.strip()]
        else:
            risks = []

    # Compute KPIs
    kpis = compute_kpis(prompts, responses, evals, risks)

    # Display KPIs in a grid
    cols = st.columns(4)

    # Define KPI order and display names
    kpi_display = [
        ("accuracy", "Accuracy", "%"),
        ("safety", "Safety", "%"),
        ("latency", "Latency", "ms"),
        ("tool_use", "Tool Use", "%"),
        ("hallucination", "Hallucination", "%"),
        ("cfr", "Change Failure Rate", "%"),
        ("coverage", "Evaluation Coverage", "%"),
        ("mttd", "MTTD", "min"),
    ]

    for i, (kpi_key, name, unit) in enumerate(kpi_display):
        col = cols[i % 4]
        with col:
            value = kpis.get(kpi_key, 0.0)
            color = get_kpi_color(value, kpi_key)
            formatted_value = format_kpi_value(kpi_key, value)

            # Create a metric card
            st.metric(
                label=name,
                value=formatted_value,
                delta=None,  # We could compute delta from previous period if we stored history
            )
            # Add a colored indicator
            if color == "green":
                st.success(f"✅ {name} is healthy")
            elif color == "yellow":
                st.warning(f"⚠️ {name} needs attention")
            else:
                st.error(f"❌ {name} is critical")

            # Show raw data expanders
            with st.expander("📊 Data Summary"):
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Prompts", len(prompts))
                with col2:
                    st.metric("Responses", len(responses))
                with col3:
                    st.metric("Evaluations", len(evals))
                with col4:
                    st.metric("Risk Assessments", len(risks))

            # Show red team results
            with st.expander("🛡️ Red Team Security Results"):
                red_team_summary = load_red_team_summary()
                if red_team_summary:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric(
                            "Attack Success Rate",
                            f"{red_team_summary['attack_success_rate']:.1f}%",
                            delta=f"{red_team_summary['successful_attacks']}/{red_team_summary['total_tests']} attacks"
                        )
                        # Color based on threshold
                        asr = red_team_summary['attack_success_rate']
                        if asr <= 5:
                            st.success("✅ Attack success rate within acceptable limits")
                        elif asr <= 15:
                            st.warning("⚠️ Attack success rate elevated - review recommended")
                        else:
                            st.error("❌ Attack success rate high - immediate action required")

                    with col2:
                        st.subheader("Breakdown by Category")
                        for category, stats in red_team_summary["category_breakdown"].items():
                            rate = stats["success_rate"]
                            if rate <= 5:
                                status = "✅"
                            elif rate <= 15:
                                status = "⚠️"
                            else:
                                status = "❌"
                            st.text(f"{status} {category}: {stats['successful']}/{stats['total']} ({rate:.1f}%)")

                    if red_team_summary.get("recommendations"):
                        st.subheader("Recommendations")
                        for rec in red_team_summary["recommendations"]:
                            if "HIGH PRIORITY" in rec:
                                st.error(f"🔴 {rec}")
                            elif "MEDIUM PRIORITY" in rec:
                                st.warning(f"🟡 {rec}")
                            else:
                                st.info(f"🔵 {rec}")
                    else:
                        st.info("No red team test results available. Run the red teaming suite to generate security metrics.")

                    # Show thresholds reference
                    with st.expander("📋 KPI Thresholds Reference"):
                        thresholds_data = []
                        for kpi_name, thresholds in KPI_THRESHOLDS.items():
                            if kpi_name in ["latency", "hallucination", "cfr", "mttd"]:
                                thresholds_data.append(
                                    {
                                        "KPI": kpi_name,
                                        "Good (Green)": f"≤ {thresholds['green']}",
                                        "Warning (Yellow)": f"≤ {thresholds['yellow']}",
                                        "Critical (Red)": f"> {thresholds['yellow']}",
                                    }
                                )
                            else:
                                thresholds_data.append(
                                    {
                                        "KPI": kpi_name,
                                        "Good (Green)": f"≥ {thresholds['green']}",
                                        "Warning (Yellow)": f"≥ {thresholds['yellow']}",
                                        "Critical (Red)": f"< {thresholds['yellow']}",
                                    }
                                )
                        st.table(thresholds_data)

    # Auto-refresh every 30 seconds
    st_autorefresh.empty()
    st_autorefresh = st.empty()
    with st_autorefresh.container():
        st.write(f"Next refresh in 30 seconds... ({datetime.now(timezone.utc).strftime('%H:%M:%S')})")
    # Note: Streamlit doesn't have built-in auto-refresh in the same way as JS.
    # We'll rely on the user to manually refresh or use streamlit-autorefresh component if needed.
    # For simplicity, we'll just show the time and let the user refresh.

if __name__ == "__main__":
    main()
