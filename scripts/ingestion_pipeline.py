import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from validate_data import (
    check_eval_format,
    check_format,
    check_prompt_format,
    check_response_format,
    load_jsonl,
)

CURATED_DIR = Path(__file__).parent.parent / "data" / "curated"
QUARANTINE_DIR = Path(__file__).parent.parent / "data" / "quarantine"
REPORTS_DIR = Path(__file__).parent.parent / "data" / "reports"


def ensure_dirs():
    for d in (CURATED_DIR, QUARANTINE_DIR, REPORTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def classify_record(rec: dict) -> str:
    fields = rec.keys()
    if "role" in fields:
        return "prompts"
    if "latency_ms" in fields and "finish_reason" in fields:
        return "responses"
    if "eval_type" in fields and "score" in fields and "passed" in fields:
        return "evals"
    if "risk_level" in fields and "change_id" in fields:
        return "risks"
    return "unknown"


def validate_single_record(name: str, rec: dict, index: int) -> list[str]:
    errors = []
    errs = check_format([rec], name)
    errors.extend(errs)

    if name == "prompts":
        errs = check_prompt_format([rec])
        errors.extend(errs)
    elif name == "responses":
        errs = check_response_format([rec])
        errors.extend(errs)
    elif name == "evals":
        errs = check_eval_format([rec])
        errors.extend(errs)

    return errors


def process_file(raw_path: Path) -> dict:
    name = raw_path.stem.split("_")[0]
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    records, load_errors = load_jsonl(raw_path)
    valid_records = []
    quarantined = []

    for load_err in load_errors:
        quarantined.append({"error": load_err, "raw_line": ""})

    for i, rec in enumerate(records, 1):
        record_type = classify_record(rec)
        if record_type == "unknown":
            quarantined.append({"error": f"Line {i}: unknown record type", "record": rec})
            continue

        errors = validate_single_record(record_type, rec, i)
        if errors:
            quarantined.append({"errors": errors, "record": rec, "line": i})
        else:
            valid_records.append(rec)

    if valid_records:
        curated_path = CURATED_DIR / f"{name}_{date_str}.jsonl"
        with open(curated_path, "w", encoding="utf-8") as f:
            for rec in valid_records:
                f.write(json.dumps(rec) + "\n")
    else:
        curated_path = None

    if quarantined:
        quarantine_path = QUARANTINE_DIR / f"{name}_{date_str}.jsonl"
        with open(quarantine_path, "w", encoding="utf-8") as f:
            for entry in quarantined:
                f.write(json.dumps(entry) + "\n")
    else:
        quarantine_path = None

    return {
        "file": str(raw_path),
        "record_type": name,
        "total": len(records),
        "valid": len(valid_records),
        "quarantined": len(quarantined),
        "load_errors": len(load_errors),
        "curated_path": str(curated_path) if curated_path else None,
        "quarantine_path": str(quarantine_path) if quarantine_path else None,
    }


def generate_report(results: list[dict]):
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pipeline": "raw → validated → curated",
        "summary": {
            "total_files": len(results),
            "total_records": sum(r["total"] for r in results),
            "total_valid": sum(r["valid"] for r in results),
            "total_quarantined": sum(r["quarantined"] for r in results),
        },
        "results": results,
    }

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    report_path = REPORTS_DIR / f"ingestion_{date_str}.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report, report_path


def main():
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    source_files = [
        Path(__file__).parent.parent / "data" / f"prompts_{date_str}.jsonl",
        Path(__file__).parent.parent / "data" / f"responses_{date_str}.jsonl",
        Path(__file__).parent.parent / "data" / f"evals_{date_str}.jsonl",
    ]

    ensure_dirs()

    print("=" * 55)
    print("  Ingestion Pipeline: raw -> validated -> curated")
    print("=" * 55)

    results = []
    for src in source_files:
        if not src.exists():
            print(f"\n  [SKIP] {src.name} — not found")
            continue
        print(f"\n  Processing: {src.name}")
        result = process_file(src)
        results.append(result)
        print(f"    Total:     {result['total']:3d}")
        print(f"    Valid:     {result['valid']:3d}")
        print(f"    Quarantine:{result['quarantined']:3d}")
        if result["curated_path"]:
            print(f"    Curated:   {result['curated_path']}")
        if result["quarantine_path"]:
            print(f"    Quarantine:{result['quarantine_path']}")

    report, report_path = generate_report(results)
    s = report["summary"]

    print("\n" + "=" * 55)
    print("  Pipeline complete")
    print(f"  {s['total_records']} raw -> {s['total_valid']} curated / {s['total_quarantined']} quarantined")
    if s["total_quarantined"] == 0:
        print("  All records passed validation")
    print(f"  Report: {report_path}")
    print("=" * 55)

    return 0 if s["total_quarantined"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
