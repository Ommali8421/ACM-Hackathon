"""Incident simulation and diagnosis API routes."""
from fastapi import APIRouter, Depends, HTTPException
from app.repositories.base import BaseRepository
from app.dependencies import get_repository
from app.schemas.incident import InjectIncidentRequest, ActiveIncident, DiagnosisResponse
from app.services.incident_simulator import IncidentSimulatorService


router = APIRouter(prefix="/incidents", tags=["Incidents & Diagnosis"])


@router.post("/inject")
async def inject_incident(
    request: InjectIncidentRequest,
    repo: BaseRepository = Depends(get_repository),
):
    """
    Inject a simulated incident scenario.
    
    Returns:
        JSON with incident, diagnosis, and created_finding_id
    """
    simulator = IncidentSimulatorService(repo)
    incident, diagnosis, finding_id = await simulator.inject_incident(request)
    
    return {
        "incident": incident,
        "diagnosis": diagnosis,
        "created_finding_id": finding_id,
    }


@router.get("", response_model=list[ActiveIncident])
async def list_active_incidents(
    repo: BaseRepository = Depends(get_repository),
):
    """List all active incidents."""
    return await repo.list_active_incidents()


@router.get("/{incident_id}/diagnosis", response_model=DiagnosisResponse)
async def get_incident_diagnosis(
    incident_id: str,
    repo: BaseRepository = Depends(get_repository),
):
    """Get diagnosis for a specific incident."""
    diagnosis = await repo.get_diagnosis(incident_id)
    if not diagnosis:
        raise HTTPException(status_code=404, detail=f"Diagnosis for incident '{incident_id}' not found")
    return diagnosis


@router.post("/reset")
async def reset_all_state(
    repo: BaseRepository = Depends(get_repository),
):
    """
    Reset all data to healthy baseline state.
    
    Clears all incidents, restores healthy observations, and resets to initial findings.
    """
    await repo.reset_all_state()
    
    # Verify reset state
    assets = await repo.list_assets()
    incidents = await repo.list_active_incidents()
    findings = await repo.list_findings()
    
    return {
        "status": "reset_complete",
        "message": "Estate restored to healthy baseline state",
        "assets_count": len(assets),
        "active_incidents": len(incidents),
        "pending_findings": len([f for f in findings if f.status.value == "pending"]),
    }
