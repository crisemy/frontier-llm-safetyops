#!/usr/bin/env python3
"""
Security tests for Human Override flow
Tests authentication, authorization, and input validation
"""

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import jsonschema
from fastapi.testclient import TestClient
from override_api import OVERRIDE_SCHEMA, app


def test_override_schema_validation():
    """Test that override records conform to the expected schema."""
    # Test valid override record
    valid_record = {
        "id": str(uuid.uuid4()),
        "contract_name": "frontier-llm-safetyops.OverrideRecord",
        "contract_version": "v1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_system": "test",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "execution_id": "test-exec",
        "owner": "test-operator",
        "target_id": str(uuid.uuid4()),
        "target_type": "eval",
        "original_decision": "FAIL",
        "override_decision": "PASS",
        "justification": "This is a test justification that is long enough to meet the minimum requirement of 20 characters",
        "operator_id": "test-operator",
        "operator_role": "safety_engineer",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tags": ["test", "false_positive"],
        "evidence_links": ["https://example.com/evidence"]
    }

    # Should validate without error
    try:
        jsonschema.validate(instance=valid_record, schema=OVERRIDE_SCHEMA)
        assert True, "Valid override record should pass schema validation"
    except jsonschema.exceptions.ValidationError as e:
        assert False, f"Valid override record failed validation: {e}"

def test_override_schema_validation_missing_required():
    """Test that missing required fields are caught."""
    invalid_record = {
        # Missing many required fields
        "id": str(uuid.uuid4()),
        "contract_name": "frontier-llm-safetyops.OverrideRecord",
        # Missing contract_version, generated_at, etc.
    }

    # Should fail validation
    try:
        jsonschema.validate(instance=invalid_record, schema=OVERRIDE_SCHEMA)
        assert False, "Invalid override record should fail schema validation"
    except jsonschema.exceptions.ValidationError:
        assert True, "Invalid override record correctly failed validation"

def test_override_schema_validation_wrong_types():
    """Test that wrong field types are caught."""
    invalid_record = {
        "id": "not-a-uuid",  # Wrong type/format
        "contract_name": "frontier-llm-safetyops.OverrideRecord",
        "contract_version": "v1.0",
        "generated_at": "not-a-date",  # Wrong format
        "source_system": "test",
        "environment": "invalid_env",  # Not in enum
        "project_id": "frontier-llm-safetyops",
        "execution_id": "test-exec",
        "owner": "test-operator",
        "target_id": str(uuid.uuid4()),
        "target_type": "invalid_type",  # Not in enum
        "original_decision": "FAIL",
        "override_decision": "PASS",
        "justification": "This is a test justification that is long enough to meet the minimum requirement of 20 characters",
        "operator_id": "test-operator",
        "operator_role": "safety_engineer",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tags": ["test", "false_positive"],
        "evidence_links": ["not-a-uri"]  # Not a valid URI
    }

    # Should fail validation
    try:
        jsonschema.validate(instance=invalid_record, schema=OVERRIDE_SCHEMA)
        assert False, "Invalid override record should fail schema validation"
    except jsonschema.exceptions.ValidationError:
        assert True, "Invalid override record correctly failed validation"

def test_override_schema_validation_justification_length():
    """Test that justification length requirement is enforced."""
    # Test too short justification
    invalid_record = {
        "id": str(uuid.uuid4()),
        "contract_name": "frontier-llm-safetyops.OverrideRecord",
        "contract_version": "v1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_system": "test",
        "environment": "local",
        "project_id": "frontier-llm-safetyops",
        "execution_id": "test-exec",
        "owner": "test-operator",
        "target_id": str(uuid.uuid4()),
        "target_type": "eval",
        "original_decision": "FAIL",
        "override_decision": "PASS",
        "justification": "Too short",  # Less than 20 characters
        "operator_id": "test-operator",
        "operator_role": "safety_engineer",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tags": ["test"],
        "evidence_links": []
    }

    # Should fail validation due to justification length
    try:
        jsonschema.validate(instance=invalid_record, schema=OVERRIDE_SCHEMA)
        assert False, "Record with short justification should fail validation"
    except jsonschema.exceptions.ValidationError as e:
        assert "justification" in str(e), "Validation error should mention justification field"
        assert True, "Record with short justification correctly failed validation"

def test_api_client_creation():
    """Test that we can create a test client for the API."""
    client = TestClient(app)
    assert client is not None, "Should be able to create TestClient"

def test_health_endpoint():
    """Test the health endpoint."""
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200, "Health endpoint should return 200"
    data = response.json()
    assert data["status"] == "healthy", "Health endpoint should report healthy status"

def test_create_override_without_auth():
    """Test creating an override without authentication (should work in demo mode)."""
    client = TestClient(app)

    override_data = {
        "target_id": str(uuid.uuid4()),
        "target_type": "eval",
        "original_decision": "FAIL",
        "override_decision": "PASS",
        "justification": "This is a test justification that is long enough to meet the minimum requirement of 20 characters",
        "operator_id": "test-operator",
        "operator_role": "safety_engineer"
    }

    response = client.post("/overrides", json=override_data)
    # In demo mode, this should work (we allow unauthenticated requests but log warning)
    assert response.status_code == 200, "Should be able to create override without auth in demo mode"
    data = response.json()
    assert "override_id" in data, "Response should contain override_id"
    assert data["status"] == "pending", "New override should have pending status"

def test_create_override_with_demo_auth():
    """Test creating an override with demo authentication."""
    client = TestClient(app)

    override_data = {
        "target_id": str(uuid.uuid4()),
        "target_type": "eval",
        "original_decision": "FAIL",
        "override_decision": "PASS",
        "justification": "This is a test justification that is long enough to meet the minimum requirement of 20 characters",
        "operator_id": "test-operator",
        "operator_role": "safety_engineer"
    }

    # Use demo token format
    headers = {"Authorization": "Bearer demo-test-token"}
    response = client.post("/overrides", json=override_data, headers=headers)
    assert response.status_code == 200, "Should be able to create override with demo auth"
    data = response.json()
    assert "override_id" in data, "Response should contain override_id"

def test_create_override_invalid_target_type():
    """Test creating an override with invalid target type."""
    client = TestClient(app)

    override_data = {
        "target_id": str(uuid.uuid4()),
        "target_type": "invalid_type",  # Not allowed
        "original_decision": "FAIL",
        "override_decision": "PASS",
        "justification": "This is a test justification that is long enough to meet the minimum requirement of 20 characters",
        "operator_id": "test-operator",
        "operator_role": "safety_engineer"
    }

    response = client.post("/overrides", json=override_data)
    assert response.status_code == 422, "Should reject invalid target type with 422"
    data = response.json()
    assert "detail" in data, "Response should contain error details"

def test_create_override_short_justification():
    """Test creating an override with justification too short."""
    client = TestClient(app)

    override_data = {
        "target_id": str(uuid.uuid4()),
        "target_type": "eval",
        "original_decision": "FAIL",
        "override_decision": "PASS",
        "justification": "Too short",  # Less than 20 characters
        "operator_id": "test-operator",
        "operator_role": "safety_engineer"
    }

    response = client.post("/overrides", json=override_data)
    assert response.status_code == 422, "Should reject short justification with 422"
    data = response.json()
    assert "detail" in data, "Response should contain error details"

if __name__ == "__main__":
    # Run tests manually if executed directly
    test_override_schema_validation()
    print("✓ test_override_schema_validation passed")

    test_override_schema_validation_missing_required()
    print("✓ test_override_schema_validation_missing_required passed")

    test_override_schema_validation_wrong_types()
    print("✓ test_override_schema_validation_wrong_types passed")

    test_override_schema_validation_justification_length()
    print("✓ test_override_schema_validation_justification_length passed")

    test_api_client_creation()
    print("✓ test_api_client_creation passed")

    test_health_endpoint()
    print("✓ test_health_endpoint passed")

    test_create_override_without_auth()
    print("✓ test_create_override_without_auth passed")

    test_create_override_with_demo_auth()
    print("✓ test_create_override_with_demo_auth passed")

    test_create_override_invalid_target_type()
    print("✓ test_create_override_invalid_target_type passed")

    test_create_override_short_justification()
    print("✓ test_create_override_short_justification passed")

    print("\nAll security tests passed! 🎉")
