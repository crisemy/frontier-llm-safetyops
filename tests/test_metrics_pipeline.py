import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from metrics_pipeline import (
    EXPECTED_DATA_TYPES,
    METRICS_CATALOG,
)


class TestMetricsCatalog:
    def test_all_metrics_have_required_fields(self):
        for key, meta in METRICS_CATALOG.items():
            assert "name" in meta, f"{key} missing 'name'"
            assert "formula" in meta, f"{key} missing 'formula'"
            assert "source" in meta, f"{key} missing 'source'"
            assert "frequency" in meta, f"{key} missing 'frequency'"
            assert "owner" in meta, f"{key} missing 'owner'"
            assert "threshold" in meta, f"{key} missing 'threshold'"
            assert "action" in meta, f"{key} missing 'action'"

    def test_catalog_has_expected_metrics(self):
        expected = {
            "pipeline_volume",
            "data_type_coverage",
            "validation_pass_rate",
            "contract_compliance_rate",
            "canonical_metadata_compliance",
            "quarantine_rate",
            "pipeline_duration_seconds",
        }
        assert METRICS_CATALOG.keys() == expected

    def test_all_owners_are_valid(self):
        valid_owners = {"qa-architect", "ds-lead", "qa-lead"}
        for key, meta in METRICS_CATALOG.items():
            assert meta["owner"] in valid_owners, f"{key} owner '{meta['owner']}' invalid"

    def test_frequencies_are_valid(self):
        valid_freqs = {"per_run", "per_release", "weekly", "monthly"}
        for key, meta in METRICS_CATALOG.items():
            assert meta["frequency"] in valid_freqs, f"{key} frequency '{meta['frequency']}' invalid"


class TestExpectedDataTypes:
    def test_expected_types_are_defined(self):
        assert "prompts" in EXPECTED_DATA_TYPES
        assert "responses" in EXPECTED_DATA_TYPES
        assert "evals" in EXPECTED_DATA_TYPES

    def test_expected_types_count(self):
        assert len(EXPECTED_DATA_TYPES) == 3
