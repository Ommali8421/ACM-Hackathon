"""ML/Analytics engine entry point (thin adapter to top-level `ML/` package).

All ML/analytics logic lives in the top-level `ML/` folder (`ML/subrav_engine.py`).
This module re-exports those functions so FastAPI routes and services keep
importing `app.ml.engine` unchanged.
"""
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ML.subrav_engine import (  # noqa: E402
    detect_anomalies,
    rank_root_causes,
    propagate_downstream_impact,
    evaluate_trust_for_purpose,
)

__all__ = [
    "detect_anomalies",
    "rank_root_causes",
    "propagate_downstream_impact",
    "evaluate_trust_for_purpose",
]
