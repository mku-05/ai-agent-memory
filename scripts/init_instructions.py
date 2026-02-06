import argparse
from pathlib import Path

TEMPLATES = {
    "PROJECT_MEMORY.md": """# Project Memory

## Project Goal
- What is this project and why does it exist?

## Users / Stakeholders
- Who uses this and what do they care about?

## Architecture Overview
- High-level components and how they interact.

## Key Workflows
- Critical flows the system must support.

## Constraints
- Non-negotiable constraints (performance, compliance, etc).

## Glossary
- Domain-specific terms and definitions.
""",
    "AGENT_RULES.md": """# Agent Rules

## Non-Negotiables
- Things an agent must never do.

## Coding Standards
- Languages, frameworks, patterns to follow.

## Safety / Security
- Data handling rules, secrets, access.

## Testing Expectations
- Required test types or coverage.

## Tooling / Commands
- Preferred tools or commands.
""",
    "DECISIONS.md": """# Architectural Decisions

## Decision Log
- Date:
- Decision:
- Context:
- Alternatives Considered:
- Tradeoffs:
- Outcome:
""",
    "CURRENT_STATE.md": """# Current State

## Implemented
- What is already built and working.

## Known Issues
- Bugs, gaps, or limitations.

## Next Steps
- Concrete tasks to do next.
""",
}


def write_file(path: Path, content: str, force: bool) -> bool:
    if path.exists() and not force:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def main():
    parser = argparse.ArgumentParser(description="Initialize agent instruction files")
    parser.add_argument("--root", required=True, help="Path to agent_instructions folder")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files")
    args = parser.parse_args()

    root = Path(args.root)
    root.mkdir(parents=True, exist_ok=True)

    created = []
    skipped = []
    for name, content in TEMPLATES.items():
        path = root / name
        if write_file(path, content, args.force):
            created.append(str(path))
        else:
            skipped.append(str(path))

    if created:
        print("Created:")
        for p in created:
            print(f"- {p}")
    if skipped:
        print("Skipped (already exists):")
        for p in skipped:
            print(f"- {p}")


if __name__ == "__main__":
    main()
