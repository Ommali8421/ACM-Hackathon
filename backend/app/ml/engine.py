"""ML/Analytics engine entry point.

This module imports and re-exports the analytics functions.
Currently uses fallback_engine.py for deterministic rule-based logic.

HANDOFF NOTE FOR SUBRAV:
When your statistical implementations are ready, replace the imports below:
  from app.ml.fallback_engine import ...
with:
  from app.ml.subrav_engine import ...

The function signatures and return types must match app.ml.interface.py exactly.
"""
from app.ml.fallback_engine import (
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
