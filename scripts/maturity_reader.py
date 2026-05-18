import re
from pathlib import Path

CORE_MATRIX_PATH = Path(__file__).parent.parent / "capability_maturity_matrix.md"

MATURITY_WEIGHTS = {
    "Draft": 1.0,
    "Operational": 0.8,
    "Scaled": 0.6,
    "Optimized": 0.4,
}

EVAL_TO_SKILLS = {
    "accuracy": ["applied_ml.md"],
    "safety": ["ai_system_design.md"],
    "latency": ["performance_testing.md", "observability_engineering.md"],
    "tool_use": ["change_impact_analysis.md"],
    "hallucination": ["experimentation.md", "failure_analysis.md"],
}

DEFAULT_EVAL_WEIGHTS = {
    "accuracy": 0.8,
    "safety": 0.8,
    "latency": 1.0,
    "tool_use": 0.8,
    "hallucination": 0.8,
}


def parse_maturity_matrix(path: Path = CORE_MATRIX_PATH) -> dict[str, str]:
    if not path.exists():
        return {}

    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    skills = {}

    # Match table rows: | Skill | name.md | Status | ...
    pattern = re.compile(
        r"\|\s*Skill\s*\|\s*([\w_]+\.md)\s*\|\s*(\w+)\s*\|"
    )
    for match in pattern.finditer(content):
        skill_name = match.group(1)
        status = match.group(2)
        if status in MATURITY_WEIGHTS:
            skills[skill_name] = status

    return skills


def get_maturity_weight(
    eval_type: str,
    matrix: dict[str, str] | None = None,
) -> float:
    if matrix is None:
        matrix = parse_maturity_matrix()

    skill_names = EVAL_TO_SKILLS.get(eval_type, [])
    if not skill_names:
        return DEFAULT_EVAL_WEIGHTS.get(eval_type, 0.8)

    weights = []
    for skill in skill_names:
        status = matrix.get(skill, "Operational")
        weight = MATURITY_WEIGHTS.get(status, 0.8)
        weights.append(weight)

    if not weights:
        return DEFAULT_EVAL_WEIGHTS.get(eval_type, 0.8)

    return sum(weights) / len(weights)


def print_maturity_report():
    matrix = parse_maturity_matrix()

    print("=" * 55)
    print("  CORE Maturity Matrix Integration")
    print("=" * 55)
    print(f"\n  Source: {CORE_MATRIX_PATH}")
    print(f"  Skills found: {len(matrix)}")

    if matrix:
        statuses = list(matrix.values())
        draft = statuses.count("Draft")
        operational = statuses.count("Operational")
        print(f"  Draft: {draft} | Operational: {operational}")
        print()
        print(f"  {'Skill':<30} {'Status':<15} {'Weight':<8}")
        print(f"  {'-'*30} {'-'*15} {'-'*8}")
        for skill, status in sorted(matrix.items()):
            weight = MATURITY_WEIGHTS.get(status, 0.8)
            print(f"  {skill:<30} {status:<15} {weight:<8}")

        print()
        print("  Eval Type -> Maturity Weight (from CORE skills):")
        print(f"  {'Eval Type':<20} {'Mapped Skills':<40} {'Weight':<8}")
        print(f"  {'-'*20} {'-'*40} {'-'*8}")
        for eval_type, skills in sorted(EVAL_TO_SKILLS.items()):
            weight = get_maturity_weight(eval_type, matrix)
            skill_str = ", ".join(skills)
            print(f"  {eval_type:<20} {skill_str:<40} {weight:<8}")
    else:
        print("  Matrix file not found — using default weights")
        print(f"\n  {'Eval Type':<20} {'Default Weight':<15}")
        print(f"  {'-'*20} {'-'*15}")
        for eval_type, weight in sorted(DEFAULT_EVAL_WEIGHTS.items()):
            print(f"  {eval_type:<20} {weight:<15}")

    print("=" * 55)


def main():
    print_maturity_report()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
