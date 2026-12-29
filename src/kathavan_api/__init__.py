"""kathavan-api: catalogue API and web player shell for the Kathavan audio app.

Kathavan Audio Pvt Ltd is a fictional company created for a Torodo internship task.
"""
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent


def version() -> str:
    """Return the release version.

    In the repository the VERSION file sits two folders up (repo root).
    Inside a release artefact it sits one folder up (next to the package).
    """
    for candidate in (PACKAGE_DIR.parent / "VERSION", PACKAGE_DIR.parent.parent / "VERSION"):
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8").strip()
    return "0.0.0+unknown"
