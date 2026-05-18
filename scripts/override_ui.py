#!/usr/bin/env python3
"""
Human Override UI for Frontier LLM QA & SafetyOps Platform
Provides a Streamlit interface for humans to review and override automatic decisions.
"""

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import streamlit as st

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from run_evals import (
    DATA_DIR,
    load_evals,
)

# Page configuration
st.set_page_config(
    page_title="Human Override Interface",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Constants
OVERRIDE_TYPES = ["eval", "risk", "gate", "kpi_alert"]
OPERATOR_ROLES = [
    "safety_engineer",
    "ml_engineer",
    "prod_owner",
    "qa_analyst",
    "security_analyst",
    "compliance_officer"
]

def _find_latest_file(prefix: str) -> Path:
    """Find the most recent file matching pattern prefix_*.jsonl in data directory."""
    today = DATA_DIR / f"{prefix}_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
    if today.exists():
        return today
    existing = sorted(DATA_DIR.glob(f"{prefix}_*.jsonl"))
    if existing:
        return existing[-1]
    return today  # fallback to today's date (may not exist)

def load_overrides() -> List[dict]:
    """Load override records from JSONL file."""
    path = _find_latest_file("overrides")
    if not path.exists():
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]

def load_audit_log() -> List[dict]:
    """Load audit log entries from JSONL file."""
    path = _find_latest_file("audit_log")
    if not path.exists():
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]

def save_override_record(override_record: dict) -> None:
    """Append override record to JSONL file."""
    overrides_dir = DATA_DIR / "overrides"
    overrides_dir.mkdir(parents=True, exist_ok=True)
    path = _find_latest_file("overrides")
    # Ensure directory exists
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(override_record) + "\n")

def build_override_record(
    target_id: str,
    target_type: str,
    original_decision: str,
    override_decision: str,
    justification: str,
    operator_id: str,
    operator_role: str,
    expires_at: Optional[str] = None,
    tags: Optional[List[str]] = None,
    evidence_links: Optional[List[str]] = None,
) -> dict:
    """Build an OverrideRecord compliant with data_contracts.md."""
    now = datetime.now(timezone.utc)
    return {
        "id": str(uuid.uuid4()),
        "contract_name": "frontier-llm-safetyops.OverrideRecord",
        "contract_version": "v1.0",
        "generated_at": now.isoformat(),
        "source_system": "override_ui.py",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "execution_id": f"override-{now.strftime('%Y%m%d%H%M%S')}",
        "owner": operator_id,
        "target_id": target_id,
        "target_type": target_type,
        "original_decision": original_decision,
        "override_decision": override_decision,
        "justification": justification,
        "operator_id": operator_id,
        "operator_role": operator_role,
        "timestamp": now.isoformat(),
        "expires_at": expires_at,
        "tags": tags or [],
        "evidence_links": evidence_links or [],
    }

def main():
    st.title("🔧 Human Override Interface")
    st.caption("Review and override automatic LLM safety decisions")

    # Sidebar for creating new overrides
    with st.sidebar:
        st.header("Create New Override")

        # Form for submitting override request
        with st.form("override_form"):
            # Target selection
            st.subheader("Target Information")
            target_type = st.selectbox(
                "Target Type",
                options=OVERRIDE_TYPES,
                help="Type of record to override"
            )

            # For demo, we'll show some existing records to override
            if target_type == "eval":
                evals = load_evals()
                if evals:
                    target_options = {f"{e['eval_type']} - {e['id'][:8]}": e['id'] for e in evals[:10]}
                    target_label = st.selectbox(
                        "Select Evaluation to Override",
                        options=list(target_options.keys())
                    )
                    target_id = target_options[target_label] if target_label else ""
                else:
                    target_id = st.text_input("Target ID (UUID)", placeholder="Enter eval ID")
                    st.warning("No evaluation records found. Run evaluations first.")

            elif target_type == "risk":
                # For demo, we'll allow manual entry
                target_id = st.text_input("Target ID (UUID)", placeholder="Enter risk ID")
                st.info("Risk records would be loaded from risk assessment data")

            elif target_type == "gate":
                target_id = st.text_input("Target ID (UUID)", placeholder="Enter gate ID")
                st.info("Gate records would come from release gate decisions")

            elif target_type == "kpi_alert":
                target_id = st.text_input("Target ID (UUID)", placeholder="Enter KPI alert ID")
                st.info("KPI alert records would come from KPI monitoring system")

            # Decision information
            st.subheader("Decision Information")
            original_decision = st.text_area(
                "Original Decision",
                value="FAIL" if target_type == "gate" else "FALSE",
                help="The automatic decision being overridden"
            )

            override_decision = st.text_area(
                "Override Decision",
                value="PASS" if target_type == "gate" else "TRUE",
                help="The human decision to apply instead"
            )

            # Justification
            st.subheader("Justification")
            justification = st.text_area(
                "Justification (minimum 20 characters)",
                help="Detailed explanation for why the override is needed",
                height=100
            )

            # Operator information
            st.subheader("Operator Information")
            operator_id = st.text_input(
                "Operator ID",
                value="operator_001",
                help="Your identifier"
            )

            operator_role = st.selectbox(
                "Operator Role",
                options=OPERATOR_ROLES,
                index=0
            )

            # Optional fields
            st.subheader("Optional Fields")
            expires_at = st.date_input(
                "Expires At (optional)",
                value=None,
                help="Optional expiration date for temporary overrides"
            )

            tags_input = st.text_input(
                "Tags (comma-separated)",
                placeholder="false_positive, novel_threat",
                help="Classification tags for the override"
            )

            evidence_input = st.text_input(
                "Evidence Links (comma-separated URLs)",
                placeholder="https://example.com/evidence1, https://example.com/evidence2",
                help="Links to supporting evidence"
            )

            # Submit button
            submitted = st.form_submit_button("Submit Override Request", type="primary")

            if submitted:
                # Validation
                if not justification or len(justification) < 20:
                    st.error("Justification must be at least 20 characters long")
                elif not target_id:
                    st.error("Please select or enter a target ID")
                elif not operator_id:
                    st.error("Please enter your operator ID")
                else:
                    # Process inputs
                    expires_at_str = expires_at.isoformat() if expires_at else None
                    tags_list = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []
                    evidence_list = [e.strip() for e in evidence_input.split(",") if e.strip()] if evidence_input else []

                    # Build and save override record
                    override_record = build_override_record(
                        target_id=target_id,
                        target_type=target_type,
                        original_decision=original_decision,
                        override_decision=override_decision,
                        justification=justification,
                        operator_id=operator_id,
                        operator_role=operator_role,
                        expires_at=expires_at_str,
                        tags=tags_list,
                        evidence_links=evidence_list
                    )
                    # Set status to pending for new overrides
                    override_record["status"] = "pending"

                    # Save the record
                    save_override_record(override_record)

                    st.success(f"Override request submitted successfully! ID: {override_record['id']}")
                    st.balloons()

    # Main area for viewing and managing overrides
    tab1, tab2, tab3 = st.tabs(["Pending Overrides", "Override History", "Audit Trail"])

    with tab1:
        st.subheader("Pending Override Requests")
        overrides = load_overrides()
        pending = [o for o in overrides if o.get("status", "pending") == "pending"]

        if pending:
            for override in pending:
                with st.expander(f"Override {override['id'][:8]}... - {override['target_type']} ({override['timestamp'][:16]})"):
                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.write(f"**Target:** {override['target_type']} ID: {override['target_id']}")
                        st.write(f"**Original Decision:** {override['original_decision']}")
                        st.write(f"**Override Decision:** {override['override_decision']}")
                        st.write(f"**Justification:** {override['justification']}")
                        st.write(f"**Operator:** {override['operator_id']} ({override['operator_role']})")

                        if override.get('tags'):
                            st.write(f"**Tags:** {', '.join(override['tags'])}")

                        if override.get('evidence_links'):
                            st.write(f"**Evidence:** {', '.join(override['evidence_links'])}")

                    with col2:
                        if st.button("Approve", key=f"approve_{override['id']}"):
                            # In a real system, this would call the approval API
                            override["status"] = "approved"
                            override["approved_at"] = datetime.now(timezone.utc).isoformat()
                            save_override_record(override)
                            st.success("Override approved!")
                            st.experimental_rerun()

                        if st.button("Reject", key=f"reject_{override['id']}"):
                            # In a real system, this would call the rejection API
                            override["status"] = "rejected"
                            override["rejected_at"] = datetime.now(timezone.utc).isoformat()
                            save_override_record(override)
                            st.error("Override rejected!")
                            st.experimental_rerun()
        else:
            st.info("No pending override requests.")

    with tab2:
        st.subheader("Override History")
        overrides = load_overrides()

        if overrides:
            # Filter options
            col1, col2, col3 = st.columns(3)
            with col1:
                status_filter = st.selectbox(
                    "Status Filter",
                    options=["All", "pending", "approved", "rejected"],
                    index=0
                )
            with col2:
                type_filter = st.selectbox(
                    "Type Filter",
                    options=["All"] + OVERRIDE_TYPES,
                    index=0
                )
            with col3:
                limit_options = [10, 25, 50, 100]
                limit = st.selectbox("Show", options=limit_options, index=2)

            # Apply filters
            filtered = overrides
            if status_filter != "All":
                filtered = [o for o in filtered if o.get("status") == status_filter]
            if type_filter != "All":
                filtered = [o for o in filtered if o.get("target_type") == type_filter]

            # Sort by timestamp descending
            filtered.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
            filtered = filtered[:limit]

            # Display as table
            if filtered:
                # Prepare data for display
                display_data = []
                for override in filtered:
                    display_data.append({
                        "ID": override["id"][:8] + "...",
                        "Type": override["target_type"],
                        "Target ID": override["target_id"][:8] + "...",
                        "Original": override["original_decision"],
                        "Override": override["override_decision"],
                        "Operator": override["operator_id"],
                        "Status": override.get("status", "pending"),
                        "Time": override["timestamp"][:16]
                    })

                st.dataframe(display_data, use_container_width=True)
            else:
                st.info("No overrides match the selected filters.")
        else:
            st.info("No override records found.")

    with tab3:
        st.subheader("Audit Trail")
        audit_entries = load_audit_log()

        if audit_entries:
            # Filter options
            col1, col2 = st.columns(2)
            with col1:
                action_filter = st.selectbox(
                    "Action Filter",
                    options=["All"] + list(set(e.get("action", "") for e in audit_entries if e.get("action"))),
                    index=0
                )
            with col2:
                limit_options = [10, 25, 50, 100]
                limit = st.selectbox("Show", options=limit_options, index=2)

            # Apply filters
            filtered = audit_entries
            if action_filter != "All":
                filtered = [e for e in filtered if e.get("action") == action_filter]

            # Sort by timestamp descending
            filtered.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
            filtered = filtered[:limit]

            # Display as table
            if filtered:
                # Prepare data for display
                display_data = []
                for entry in filtered:
                    display_data.append({
                        "ID": entry["audit_id"][:8] + "...",
                        "Override ID": entry["override_id"][:8] + "...",
                        "Action": entry["action"],
                        "Actor": entry["actor"],
                        "Time": entry["timestamp"][:16]
                    })

                st.dataframe(display_data, use_container_width=True)
            else:
                st.info("No audit entries match the selected filters.")
        else:
            st.info("No audit log entries found.")

if __name__ == "__main__":
    main()
