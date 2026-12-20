# ML & Analytics (`ML/`)

All machine learning and statistical analytics work lives in this top-level folder (owned by **Subrav**).

## Layout

```text
ML/
├── __init__.py          # Package exports for the 4 analytics functions
├── subrav_engine.py     # Anomaly detection, RCA ranking, impact propagation, trust scoring
├── requirements.txt     # ML Python dependencies (numpy, pandas, scikit-learn)
├── README.md            # This file
└── tests/
    ├── conftest.py      # Ensures repo root and backend/ are on sys.path
    └── test_ml_engine.py
```

## Integration with Backend

`backend/app/ml/engine.py` and `backend/app/ml/interface.py` act as thin adapters that import from `ML.subrav_engine`. FastAPI routes and services continue calling `app.ml.engine` unchanged.

## Contract

See [`backend/docs/ML_CONTRACT_FOR_SUBRAV.md`](../backend/docs/ML_CONTRACT_FOR_SUBRAV.md) for the 4 function signatures and sample I/O:

- `detect_anomalies`
- `rank_root_causes`
- `propagate_downstream_impact`
- `evaluate_trust_for_purpose`

## Running Tests

From the repo root:

```powershell
# ML unit tests only
python -m pytest ML/tests -v

# Full backend integration tests
cd backend
python -m pytest tests -v
```
