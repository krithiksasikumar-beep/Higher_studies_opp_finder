import os
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent

DB_PATH = Path(
    os.environ.get(
        "DATABASE_PATH",
        str(PROJECT_FOLDER / "demo_opportunities.db"),
    )
)
