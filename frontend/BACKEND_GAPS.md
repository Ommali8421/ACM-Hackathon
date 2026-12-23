# Known Backend Gaps

This document tracks gaps discovered while integrating `frontend/` against the live FastAPI backend (`backend/`). Per project rules, neither `backend/` nor `ML/` was modified — all gaps below are handled client-side.

1. **Findings have no `incident_id` foreign key.**
   - `SuggestedFinding` links to `asset_id` only. The UI associates incident-created findings using `created_finding_id` returned from `POST /api/v1/incidents/inject` and the `finding_incident_*` ID prefix.

2. **Untyped response models on three endpoints.**
   - `GET /api/v1/assets/{id}/signals`, `POST /api/v1/incidents/inject`, and `POST /api/v1/incidents/reset` do not declare Pydantic `response_model` schemas in OpenAPI. Hand-written TypeScript interfaces are maintained in `src/api/types.ts`.

3. **No bulk trust endpoint.**
   - Catalog cards call `GET /api/v1/trust/{id}?intended_use=` per asset to render live trust badges. For a 5-asset estate this is fast; for large estates a bulk endpoint (`GET /api/v1/trust?intended_use=...`) would reduce round trips.

4. **Observation history capped at 10 points.**
   - `GET /api/v1/assets/{id}/signals` returns at most 10 `recent_observations`, limiting trend chart depth.

5. **No natural-language search endpoint.**
   - `GET /api/v1/assets?q=` performs case-insensitive substring matching across `display_name`, `description`, `tags`, and `business_terms`.

6. **In-memory storage only.**
   - Backend state is global and volatile (lost on server restart). `STORAGE_BACKEND=sql` is not yet implemented.

7. **Stale handoff documentation.**
   - `backend/docs/API_HANDOFF_FOR_AJIT_AND_NEEL.md` contains outdated paths and field names. The frontend strictly targets `backend/docs/openapi.json` and `backend/app/schemas/*.py` / `backend/app/routers/*.py`.
