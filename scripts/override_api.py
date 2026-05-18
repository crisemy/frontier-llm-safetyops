#!/usr/bin/env python3
"""
Human Override API for Frontier LLM QA & SafetyOps Platform
Provides REST endpoints for submitting, reviewing, and applying override requests.
"""

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field, validator

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import jsonschema
from run_evals import DATA_DIR

# Initialize FastAPI app
app = FastAPI(
    title="Frontier LLM SafetyOps Override API",
    description="API for human override of automatic decisions",
    version="1.0.0"
)

# Security
security = HTTPBearer(auto_error=False)

# In-memory storage for demo (in production would use database)
OVERRIDES_DB: Dict[str, dict] = {}
AUDIT_LOG: List[dict] = []

# Load JSON Schema for OverrideRecord
def load_override_schema():
    # For simplicity, we'll define the schema inline
    # In production, this would be loaded from a schema file
    return {
        "type": "object",
        "properties": {
            "id": {"type": "string", "format": "uuid"},
            "contract_name": {"type": "string", "pattern": "^frontier-llm-safetyops\\."},
            "contract_version": {"type": "string", "pattern": "^v\\d+\\.\\d+$"},
            "generated_at": {"type": "string", "format": "date-time"},
            "source_system": {"type": "string"},
            "environment": {"type": "string", "enum": ["local", "ci", "staging", "prod"]},
            "project_id": {"type": "string"},
            "execution_id": {"type": "string"},
            "owner": {"type": "string"},
            "target_id": {"type": "string", "format": "uuid"},
            "target_type": {"type": "string", "enum": ["eval", "risk", "gate", "kpi_alert"]},
            "original_decision": {"type": "string"},
            "override_decision": {"type": "string"},
            "justification": {"type": "string", "minLength": 20},
            "operator_id": {"type": "string"},
            "operator_role": {"type": "string"},
            "timestamp": {"type": "string", "format": "date-time"},
            "expires_at": {"type": ["string", "null"], "format": "date-time"},
            "tags": {"type": "array", "items": {"type": "string"}, "maxItems": 20},
            "evidence_links": {"type": "array", "items": {"type": "string", "format": "uri"}, "maxItems": 10}
        },
        "required": [
            "id", "contract_name", "contract_version", "generated_at",
            "source_system", "environment", "project_id", "execution_id", "owner",
            "target_id", "target_type", "original_decision", "override_decision",
            "justification", "operator_id", "operator_role", "timestamp"
        ]
    }

OVERRIDE_SCHEMA = load_override_schema()

# Pydantic models for API
class OverrideRequest(BaseModel):
    target_id: str = Field(..., description="ID of the record being overridden")
    target_type: str = Field(..., description="Type of target: eval, risk, gate, kpi_alert")
    original_decision: str = Field(..., description="The automatic decision being overridden")
    override_decision: str = Field(..., description="The human decision to apply instead")
    justification: str = Field(..., min_length=20, description="Detailed explanation for override")
    operator_id: str = Field(..., description="Identifier of the human operator")
    operator_role: str = Field(..., description="Role of operator (e.g., safety_engineer)")
    expires_at: Optional[str] = Field(None, description="Optional expiration for temporary overrides (ISO 8601)")
    tags: Optional[List[str]] = Field(None, max_items=20, description="Classification tags")
    evidence_links: Optional[List[str]] = Field(None, max_items=10, description="Links to supporting evidence")
    status: str = Field(default="pending", description="Override status: pending, approved, rejected")

    @validator('target_type')
    def validate_target_type(cls, v):
        allowed = ['eval', 'risk', 'gate', 'kpi_alert']
        if v not in allowed:
            raise ValueError(f'target_type must be one of {allowed}')
        return v

    @validator('status')
    def validate_status(cls, v):
        allowed = ['pending', 'approved', 'rejected']
        if v not in allowed:
            raise ValueError(f'status must be one of {allowed}')
        return v

class OverrideResponse(BaseModel):
    override_id: str
    status: str
    message: str
    timestamp: str

class AuditEntry(BaseModel):
    action: str
    actor: str
    timestamp: str
    changes: dict
    override_id: str

def verify_token(authorization: Optional[str] = Header(None)):
    """Simple token verification for demo."""
    # In production, this would validate JWT/OAuth tokens
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        # For demo, accept any token that starts with "demo-"
        if token.startswith("demo-"):
            return token
    # For demo purposes, we'll allow requests without auth but log it
    return None

def build_override_record(request: OverrideRequest, operator_info: dict) -> dict:
    """Build an OverrideRecord compliant with data_contracts.md."""
    now = datetime.now(timezone.utc)

    # Generate CORE metadata
    override_record = {
        "id": str(uuid.uuid4()),
        "contract_name": "frontier-llm-safetyops.OverrideRecord",
        "contract_version": "v1.0",
        "generated_at": now.isoformat(),
        "source_system": "override_api.py",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "execution_id": f"override-{now.strftime('%Y%m%d%H%M%S')}",
        "owner": operator_info.get("operator_id", "system"),
        # Override-specific fields
        "target_id": request.target_id,
        "target_type": request.target_type,
        "original_decision": request.original_decision,
        "override_decision": request.override_decision,
        "justification": request.justification,
        "operator_id": request.operator_id,
        "operator_role": request.operator_role,
        "status": request.status or "pending",
        "timestamp": now.isoformat(),
        "expires_at": request.expires_at,
        "tags": request.tags or [],
        "evidence_links": request.evidence_links or [],
    }

    return override_record

def log_audit_action(action: str, actor: str, override_id: str, changes: dict = None):
    """Log an audit entry for override actions."""
    audit_entry = {
        "audit_id": str(uuid.uuid4()),
        "override_id": override_id,
        "action": action,
        "actor": actor,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "changes": changes or {},
    }
    AUDIT_LOG.append(audit_entry)
    # Keep only last 1000 entries for demo
    if len(AUDIT_LOG) > 1000:
        AUDIT_LOG.pop(0)

    # Also save to file for persistence
    audit_file = DATA_DIR / "audit" / f"audit_log_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
    audit_file.parent.mkdir(parents=True, exist_ok=True)
    with open(audit_file, "a") as f:
        f.write(json.dumps(audit_entry) + "\n")

def save_override_record(override_record: dict):
    """Save override record to JSONL file."""
    overrides_dir = DATA_DIR / "overrides"
    overrides_dir.mkdir(parents=True, exist_ok=True)
    override_file = overrides_dir / f"overrides_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"

    with open(override_file, "a") as f:
        f.write(json.dumps(override_record) + "\n")

    # Also keep in memory for demo
    OVERRIDES_DB[override_record["id"]] = override_record

# API Endpoints
@app.post("/overrides", response_model=OverrideResponse)
async def create_override(
    request: OverrideRequest,
    authorization: Optional[str] = Depends(verify_token)
):
    """Submit a new override request."""
    # Verify authentication (in production would be stricter)
    if not authorization:
        # For demo, we'll allow it but log a warning
        print("[WARNING] Override request submitted without authentication")

    # Build override record
    operator_info = {
        "operator_id": request.operator_id,
        "operator_role": request.operator_role
    }
    override_record = build_override_record(request, operator_info)

    # Validate against schema
    try:
        jsonschema.validate(instance=override_record, schema=OVERRIDE_SCHEMA)
    except jsonschema.exceptions.ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Override validation failed: {str(e)}"
        )

    # Save the override request
    save_override_record(override_record)

    # Log audit action
    log_audit_action(
        action="override.requested",
        actor=request.operator_id or "unknown",
        override_id=override_record["id"],
        changes={"requested_fields": list(request.dict().keys())}
    )

    return OverrideResponse(
        override_id=override_record["id"],
        status="pending",
        message="Override request submitted successfully",
        timestamp=override_record["timestamp"]
    )

@app.get("/overrides/{override_id}")
async def get_override(override_id: str):
    """Get details of a specific override request."""
    # Check memory first
    if override_id in OVERRIDES_DB:
        return OVERRIDES_DB[override_id]

    # In production, would check database/files
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Override {override_id} not found"
    )

@app.post("/overrides/{override_id}/approve")
async def approve_override(
    override_id: str,
    authorization: Optional[str] = Depends(verify_token)
):
    """Approve an override request."""
    if override_id not in OVERRIDES_DB:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Override {override_id} not found"
        )

    override_record = OVERRIDES_DB[override_id]

    # Update status
    override_record["status"] = "approved"
    override_record["approved_at"] = datetime.now(timezone.utc).isoformat()
    override_record["approved_by"] = authorization or "unknown"

    # Save updated record
    save_override_record(override_record)

    # Log audit action
    log_audit_action(
        action="override.approved",
        actor=override_record["approved_by"],
        override_id=override_id,
        changes={"status": "pending -> approved"}
    )

    return {"message": f"Override {override_id} approved successfully"}

@app.post("/overrides/{override_id}/reject")
async def reject_override(
    override_id: str,
    authorization: Optional[str] = Depends(verify_token),
    reason: str = None
):
    """Reject an override request."""
    if override_id not in OVERRIDES_DB:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Override {override_id} not found"
        )

    override_record = OVERRIDES_DB[override_id]

    # Update status
    override_record["status"] = "rejected"
    override_record["rejected_at"] = datetime.now(timezone.utc).isoformat()
    override_record["rejected_by"] = authorization or "unknown"
    if reason:
        override_record["rejection_reason"] = reason

    # Save updated record
    save_override_record(override_record)

    # Log audit action
    log_audit_action(
        action="override.rejected",
        actor=override_record["rejected_by"],
        override_id=override_id,
        changes={"status": "pending -> rejected", "reason": reason}
    )

    return {"message": f"Override {override_id} rejected successfully"}

@app.get("/overrides")
async def list_overrides(
    status: Optional[str] = None,
    target_type: Optional[str] = None,
    limit: int = 100
):
    """List override requests with optional filtering."""
    # Filter from memory (in production would query database)
    filtered = []
    for override in OVERRIDES_DB.values():
        if status and override.get("status") != status:
            continue
        if target_type and override.get("target_type") != target_type:
            continue
        filtered.append(override)

    # Sort by timestamp descending (newest first)
    filtered.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

    return filtered[:limit]

@app.get("/audit/log")
async def get_audit_log(
    limit: int = 100,
    offset: int = 0,
    action: Optional[str] = None,
    override_id: Optional[str] = None
):
    """Query the audit trail."""
    # Filter audit log
    filtered = AUDIT_LOG
    if action:
        filtered = [entry for entry in filtered if entry.get("action") == action]
    if override_id:
        filtered = [entry for entry in filtered if entry.get("override_id") == override_id]

    # Sort by timestamp descending
    filtered.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

    # Apply pagination
    start = offset
    end = offset + limit
    return filtered[start:end]

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "overrides_count": len(OVERRIDES_DB),
        "audit_entries_count": len(AUDIT_LOG)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
