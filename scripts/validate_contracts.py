import json
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:
    print("[FAIL] jsonschema not installed. Run: pip install jsonschema")
    sys.exit(1)

SCHEMA_PATH = Path(__file__).parent.parent / "schemas" / "contract_schemas.json"
DATA_DIR = Path(__file__).parent.parent / "data"

RECORD_MAP = {
    "prompts": "PromptRecord",
    "responses": "ResponseRecord",
    "evals": "EvalRecord",
}


def load_jsonl(path: Path) -> list[dict]:
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"  [FAIL] {path.name}:{i} — invalid JSON: {e}")
    return records


def main():
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schemas = json.load(f)

    sources = {
        name: DATA_DIR / f"{name}_{date_str}.jsonl"
        for name in RECORD_MAP
    }

    total_records = 0
    total_errors = 0

    print("=" * 55)
    print(f"  Contract validation: {SCHEMA_PATH.name}")
    print("=" * 55)

    validator = Draft202012Validator(schemas)

    for record_type, path in sources.items():
        if not path.exists():
            print(f"\n  [SKIP] {path.name} — not found")
            continue

        schema_name = RECORD_MAP[record_type]
        ref = f"#/definitions/{schema_name}"
        records = load_jsonl(path)
        file_errors = 0

        print(f"\n  {record_type} ({schema_name}): {len(records)} records")

        for i, rec in enumerate(records, 1):
            errs = list(validator.evolve(schema={"$ref": ref}).iter_errors(rec))
            if errs:
                for e in errs:
                    print(f"  [FAIL] {record_type}[{i}]: {e.message}")
                file_errors += 1

        if file_errors == 0:
            print(f"  [PASS] all {len(records)} records valid")
        else:
            print(f"  [FAIL] {file_errors}/{len(records)} records invalid")

        total_records += len(records)
        total_errors += file_errors

    print("\n" + "=" * 55)
    if total_errors == 0:
        print(f"  [PASS] ALL CONTRACTS VALID — {total_records} records checked")
    else:
        print(f"  [FAIL] {total_errors} contract violation(s) in {total_records} records")
    print("=" * 55)

    return 1 if total_errors > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
