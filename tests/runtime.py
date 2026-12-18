"""Settings shared by the standalone browser checks."""
import os
from pathlib import Path

CHROMIUM = os.environ.get("CHROMIUM") or None
HISTORY = Path(os.environ["SCAFF_HISTORY"]) if "SCAFF_HISTORY" in os.environ else None
