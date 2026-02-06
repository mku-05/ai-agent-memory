from pathlib import Path
from .config import settings

CURRENT_STATE_FILE = settings.project_root / "CURRENT_STATE.md"


def append_current_state(section: str, lines: list[str]):
    if not CURRENT_STATE_FILE.exists():
        CURRENT_STATE_FILE.write_text(
            "# Current State\n\n## Implemented\n\n## Known Issues\n\n## Next Steps\n\n"
        )

    content = CURRENT_STATE_FILE.read_text()
    marker = f"## {section}\n"

    if marker not in content:
        raise ValueError(f"Section {section} not found")

    before, after = content.split(marker, 1)
    updated = before + marker + "\n".join(f"- {l}" for l in lines) + "\n\n" + after

    CURRENT_STATE_FILE.write_text(updated)
