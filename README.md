# Intelligent Enterprise Data Trust & Autonomous Operations Platform

**WCE Hackathon 2027 — Problem Statement 2**

## Overview

An enterprise-grade data governance and observability platform demonstrating:

1. **Automated Discovery & Cataloging** of data assets with metadata extraction
2. **Dynamic Lineage Tracking** showing pipeline dependencies and data flow
3. **AI-Powered Observability** with anomaly detection and quality monitoring
4. **Evidence-Based Root Cause Analysis** with plausibility ranking and uncertainty quantification
5. **Purpose-Aware Data Trust Scoring** parameterized by intended use case
6. **Human-in-the-Loop Governance** requiring explicit review of AI suggestions

## 5-Stage Workflow

```
┌──────────┐    ┌─────────┐    ┌─────────┐    ┌──────────┐    ┌────────┐
│ DISCOVER │───▶│ CONNECT │───▶│ OBSERVE │───▶│ DIAGNOSE │───▶│ REVIEW │
└──────────┘    └─────────┘    └─────────┘    └──────────┘    └────────┘
     │               │              │               │               │
   Catalog       Lineage      Anomaly         Root Cause      Governance
   Assets        Graph        Detection       Analysis        Approval
```

1. **Discover**: Register data assets with schema, ownership, business terms
2. **Connect**: Build lineage graph showing upstream/downstream dependencies
3. **Observe**: Monitor quality signals (freshness, volume, schema drift) and detect anomalies
4. **Diagnose**: Inject incidents, rank root causes with evidence, propagate impact
5. **Review**: Human approval of AI-suggested findings (quality alerts, ownership gaps, PII classification)

## Team Ownership Matrix

| Component | Owner | Technology | Responsibility |
|-----------|-------|------------|----------------|
| **Backend Routes & API** | Om | FastAPI, Pydantic v2 | Route implementation, incident orchestration, integration |
| **Database & Deployment** | Neel | SQLAlchemy, PostgreSQL/SQLite, Docker | Schema design, Repository impl, containerization |
| **ML & Analytics** | Subrav | Python (numpy, pandas, scikit-learn) | Anomaly detection, RCA, trust scoring |
| **Frontend UI** | Ajit | React, D3.js/Cytoscape | Catalog, Lineage Graph, RCA Evidence Panel |

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Frontend (Ajit)                      │
│  Catalog UI • Lineage Graph • RCA Evidence • Trust View │
└────────────────────────┬────────────────────────────────┘
                         │ REST API (/api/v1)
┌────────────────────────▼────────────────────────────────┐
│              FastAPI Backend (Om)                        │
│  ┌──────────┐  ┌─────────┐  ┌──────────┐  ┌─────────┐ │
│  │ Routers  │─▶│Services │◀─│Repository│◀─│ML/Analyt│ │
│  └──────────┘  └─────────┘  │Interface │  │Interface│ │
│                              └────┬─────┘  └────┬────┘ │
└───────────────────────────────────┼─────────────┼──────┘
                                    │             │
                     ┌──────────────▼──┐    ┌────▼──────────┐
                     │  Database (Neel) │    │ ML Logic      │
                     │  SQL Repository  │    │ (Subrav)      │
                     └──────────────────┘    └───────────────┘
```

### Key Design Principles

- **Repository Pattern**: All data access through abstract `BaseRepository` interface
- **Storage Backend Agnostic**: `STORAGE_BACKEND` env var (`memory` | `sql`) enables pluggable storage
- **ML Interface Layer**: Clean Python function signatures for analytics logic
- **Pydantic Contracts**: Strongly-typed API schemas shared across all layers

## Local Backend Setup

### Prerequisites

- Python 3.11+
- PowerShell (Windows) or Bash (Linux/macOS)

### Installation

```powershell
# 1. Clone repository
git clone <repo-url>
cd "ACM Hackathon"

# 2. Create virtual environment
cd backend
python -m venv venv

# 3. Activate virtual environment
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux/macOS:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Configure environment
cp ..\.env.example ..\.env
# Edit .env if needed

# 6. Run FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Verify Installation

```powershell
# Health check
curl http://localhost:8000/health
# Expected: {"status": "healthy", "timestamp": "..."}

# Interactive API docs
# Open browser: http://localhost:8000/docs
```

## API Endpoints (Planned)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/api/v1/assets` | GET | List all data assets |
| `/api/v1/assets/{id}` | GET | Get asset details with schema |
| `/api/v1/lineage/{asset_id}` | GET | Retrieve lineage graph |
| `/api/v1/observability/baselines` | POST | Create quality signal baseline |
| `/api/v1/observability/observe` | POST | Record quality observation |
| `/api/v1/observability/anomalies/{asset_id}` | GET | Detect anomalies for asset |
| `/api/v1/incidents/inject` | POST | Inject incident simulation |
| `/api/v1/incidents/diagnose/{incident_id}` | POST | Diagnose root cause with evidence |
| `/api/v1/incidents/active` | GET | List active incidents |
| `/api/v1/trust/assess/{asset_id}` | POST | Assess purpose-aware trust score |
| `/api/v1/governance/findings` | GET | List suggested findings |
| `/api/v1/governance/findings/{id}/review` | POST | Human review decision |
| `/api/v1/governance/audit-log` | GET | Governance audit trail |
| `/api/v1/admin/reset` | POST | Reset all state (dev only) |

## Team Handoff Contracts

- **Neel (Database)**: See `backend/docs/DB_CONTRACT_FOR_NEEL.md` for table schemas and Repository implementation guide
- **Subrav (ML)**: See `backend/docs/ML_CONTRACT_FOR_SUBRAV.md` for function signatures and sample I/O
- **Ajit (Frontend)**: Interactive API docs at `http://localhost:8000/docs` once backend is running

## Development Workflow

1. **Read** `AGENTS.md` for architecture and coding conventions
2. **Check** `PROGRESS.md` for current phase and completed deliverables
3. **Follow** `.kiro/steering/backend-rules.md` for critical coding rules
4. **Update** `PROGRESS.md` after completing any task

## Testing

```powershell
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Type checking
mypy app/
```

## Project Structure

```
ACM Hackathon/
├── .kiro/steering/              # AI coding rules
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI app
│   │   ├── config.py           # Settings
│   │   ├── schemas/            # Pydantic models
│   │   ├── repositories/       # Data access layer
│   │   ├── ml/                 # ML interface
│   │   ├── routers/            # Route handlers
│   │   └── services/           # Business logic
│   ├── docs/                   # Team contracts
│   └── requirements.txt
├── frontend/                    # React UI (Ajit)
├── .env.example
├── AGENTS.md                    # Onboarding guide
├── PROGRESS.md                  # Execution tracker
└── README.md                    # This file
```

## License

MIT License — WCE Hackathon 2027
