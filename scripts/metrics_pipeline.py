import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from validate_data import (
    check_canonical_metadata,
    check_completeness,
    check_eval_format,
    check_format,
    check_prompt_format,
    check_response_format,
    load_jsonl,
)

DATA_DIR = Path(__file__).parent.parent / "data"
REPORTS_DIR = DATA_DIR / "reports"
CURATED_DIR = DATA_DIR / "curated"

EXPECTED_DATA_TYPES = {"prompts", "responses", "evals"}

METRICS_CATALOG = {
    "pipeline_volume": {
        "name": "Pipeline Volume",
        "formula": "total_records_ingested",
        "source": "ingestion_pipeline.py output",
        "frequency": "per_run",
        "owner": "qa-architect",
        "threshold": "> 0",
        "action": "If 0: check data sources and generator",
    },
    "data_type_coverage": {
        "name": "Data Type Coverage",
        "formula": "(data_types_present / expected_data_types) * 100",
        "source": "data/ directory scan",
        "frequency": "per_run",
        "owner": "qa-architect",
        "threshold": "= 100%",
        "action": "If < 100%: check missing data type generation",
    },
    "validation_pass_rate": {
        "name": "Validation Pass Rate",
        "formula": "(valid_records / total_records) * 100",
        "source": "validate_data.py output",
        "frequency": "per_run",
        "owner": "qa-architect",
        "threshold": ">= 95%",
        "action": "If < 95%: inspect quarantine for pattern",
    },
    "contract_compliance_rate": {
        "name": "Contract Compliance Rate",
        "formula": "(contract_valid_records / total_records) * 100",
        "source": "validate_contracts.py output",
        "frequency": "per_run",
        "owner": "qa-architect",
        "threshold": "= 100%",
        "action": "If < 100%: schema mismatch, update contracts or data",
    },
    "canonical_metadata_compliance": {
        "name": "CORE Canonical Metadata Compliance",
        "formula": "(records_with_full_metadata / total_records) * 100",
        "source": "validate_data.py (CORE CANONICAL METADATA gate)",
        "frequency": "per_run",
        "owner": "qa-architect",
        "threshold": "= 100%",
        "action": "If < 100%: generator missing CORE fields, check build_metadata()",
    },
    "quarantine_rate": {
        "name": "Quarantine Rate",
        "formula": "(quarantined_records / total_records) * 100",
        "source": "ingestion_pipeline.py output",
        "frequency": "per_run",
        "owner": "qa-architect",
        "threshold": "< 5%",
        "action": "If >= 5%: investigate systemic validation failure",
    },
    "pipeline_duration_seconds": {
        "name": "Pipeline Duration",
        "formula": "end_time - start_time (seconds)",
        "source": "metrics_pipeline.py timing",
        "frequency": "per_run",
        "owner": "qa-architect",
        "threshold": "< 30s local, < 120s CI",
        "action": "If exceeded: optimize data processing steps",
    },
}


def scan_data_types() -> set[str]:
    present = set()
    for f in os.listdir(DATA_DIR):
        if f.endswith(".jsonl") and not os.path.basename(os.path.dirname(f)):
            dtype = f.split("_")[0]
            present.add(dtype)
    return present


def count_records(path: Path) -> int:
    if not path.exists():
        return 0
    with open(path, "r") as f:
        return sum(1 for line in f if line.strip())


def compute_metrics() -> dict:
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    source_files = {
        t: DATA_DIR / f"{t}_{date_str}.jsonl" for t in EXPECTED_DATA_TYPES
    }

    total_records = 0
    type_counts = {}
    validation_errors = 0
    metadata_errors = 0

    for dtype, path in source_files.items():
        records, load_errs = load_jsonl(path)
        count = len(records)
        total_records += count
        type_counts[dtype] = count

        validation_errors += len(load_errs)

        errs = check_format(records, dtype)
        validation_errors += len(errs)

        if dtype == "prompts":
            errs = check_prompt_format(records)
        elif dtype == "responses":
            errs = check_response_format(records)
        elif dtype == "evals":
            errs = check_eval_format(records)
        else:
            errs = []
        validation_errors += len(errs)

        completeness_errs = check_completeness(records, dtype)
        validation_errors += len(completeness_errs)

        meta_errs = check_canonical_metadata(records, dtype)
        metadata_errors += len(meta_errs)

    data_types_present = scan_data_types()
    quarantine_paths = list(Path(DATA_DIR / "quarantine").glob(f"*_{date_str}.jsonl"))
    quarantined = sum(count_records(p) for p in quarantine_paths)

    data_type_cov = (len(data_types_present & EXPECTED_DATA_TYPES) / len(EXPECTED_DATA_TYPES)) * 100
    valid = total_records - quarantined
    val_pass_rate = (valid / total_records * 100) if total_records > 0 else 0.0
    contract_ok = total_records - validation_errors
    contract_rate = (contract_ok / total_records * 100) if total_records > 0 else 0.0
    meta_ok = total_records - metadata_errors
    meta_rate = (meta_ok / total_records * 100) if total_records > 0 else 0.0
    quarantine_rate = (quarantined / total_records * 100) if total_records > 0 else 0.0

    metrics_values = {
        "pipeline_volume": total_records,
        "data_type_coverage": round(data_type_cov, 1),
        "validation_pass_rate": round(val_pass_rate, 1),
        "contract_compliance_rate": round(contract_rate, 1),
        "canonical_metadata_compliance": round(meta_rate, 1),
        "quarantine_rate": round(quarantine_rate, 1),
    }

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "project_id": "frontier-llm-safetyops",
        "execution_id": f"metrics-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        "source_system": "metrics_pipeline.py",
        "contract_name": "frontier-llm-safetyops.PipelineMetrics",
        "contract_version": "v1.0",
        "environment": "local",
        "owner": "qa-architect",
        "metrics_catalog": METRICS_CATALOG,
        "metrics_values": metrics_values,
        "details": {
            "record_counts": type_counts,
            "total_records": total_records,
            "valid_records": valid,
            "quarantined_records": quarantined,
            "validation_errors": validation_errors,
            "metadata_errors": metadata_errors,
            "data_types_expected": sorted(EXPECTED_DATA_TYPES),
            "data_types_present": sorted(data_types_present),
        },
    }


def print_metrics_report(report: dict):
    print("=" * 55)
    print("  Pipeline Metrics Report")
    print("=" * 55)
    print(f"  Run ID:     {report['execution_id']}")
    print(f"  Timestamp:  {report['timestamp']}")
    print()

    print(f"  {'Metric':<38} {'Value':<12} {'Threshold'}")
    print(f"  {'-'*38} {'-'*12} {'-'*20}")
    for key, value in report["metrics_values"].items():
        meta = METRICS_CATALOG[key]
        if key in ("pipeline_volume", "pipeline_duration_seconds"):
            display_val = str(value)
        elif isinstance(value, float):
            display_val = f"{value}%"
        else:
            display_val = str(value)
        print(f"  {meta['name']:<38} {display_val:<12} {meta['threshold']}")

    print()
    det = report["details"]
    print(f"  Record counts: {det['record_counts']}")
    print(f"  Total: {det['total_records']} | Valid: {det['valid_records']} | "
          f"Quarantined: {det['quarantined_records']}")
    print(f"  Validation errors: {det['validation_errors']} | "
          f"Metadata errors: {det['metadata_errors']}")
    print(f"  Data types: {det['data_types_present']}")
    print()


def main():
    start = time.time()
    report = compute_metrics()
    elapsed = time.time() - start
    report["metrics_values"]["pipeline_duration_seconds"] = round(elapsed, 2)
    report["details"]["duration_seconds"] = round(elapsed, 2)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    report_path = REPORTS_DIR / f"metrics_{date_str}.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print_metrics_report(report)

    print(f"  Full report: {report_path}")
    print("=" * 55)

    return 0


if __name__ == "__main__":
    sys.exit(main())
