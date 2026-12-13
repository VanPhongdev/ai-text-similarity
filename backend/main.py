"""Local Uvicorn entry point for the backend."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env", interpolate=False)
sys.path.insert(0, str(BACKEND_DIR / "src"))

if os.getenv("PLAGIARISM_PROFILE", "").lower() == "h0" and not os.getenv("PLAGIARISM_E5_PATH"):
    from plagiarism_checker.matching.profiles import H0

    base = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".cache")
    os.environ["PLAGIARISM_E5_PATH"] = str(base / "AI-text-similarity" / "models" / H0.revision)

from plagiarism_checker.api.main import app  # noqa: E402, F401
