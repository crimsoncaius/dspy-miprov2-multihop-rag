"""Canonical project and artifact paths."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
CHROMA_DIR = PROJECT_ROOT / "chroma_db"

ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"
EVALUATIONS_DIR = ARTIFACTS_DIR / "evaluations"
TRACES_DIR = ARTIFACTS_DIR / "traces"
REPORTS_DIR = ARTIFACTS_DIR / "reports"
DEMOS_DIR = ARTIFACTS_DIR / "demos"
DEMO_DATA_DIR = DEMOS_DIR / "data"
RUNS_DIR = ARTIFACTS_DIR / "runs"

OPTIMIZED_PROGRAM_PATH = MODELS_DIR / "optimized_agent.json"


def ensure_artifact_dirs() -> None:
    """Create the canonical generated-artifact directories."""
    for path in (
        MODELS_DIR,
        EVALUATIONS_DIR,
        TRACES_DIR,
        REPORTS_DIR,
        DEMOS_DIR,
        DEMO_DATA_DIR,
        RUNS_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)

