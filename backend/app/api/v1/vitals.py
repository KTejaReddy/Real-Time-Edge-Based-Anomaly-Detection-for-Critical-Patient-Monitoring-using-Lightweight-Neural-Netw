from typing import Optional

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.repositories.domain import PatientRepository
from app.schemas.clinical import VitalsReadingIn, VitalsReadingOut
from app.services.telemetry_service import TelemetryService

router = APIRouter(prefix="/vitals", tags=["vitals"])


@router.get("/latest", response_model=list[VitalsReadingOut])
def latest_all(
    db: DbDep,
    user: User = Depends(require_permission("monitoring.view")),
    limit: int = Query(200, le=1000),
):
    """Latest vitals snapshot for every monitored patient."""
    repo = PatientRepository(db)
    from app.models.vitals import VitalsReading

    rows = (
        db.query(VitalsReading)
        .order_by(VitalsReading.measured_at.desc())
        .limit(limit)
        .all()
    )
    seen: dict[int, VitalsReadingOut] = {}
    for r in rows:
        if r.patient_id not in seen:
            seen[r.patient_id] = VitalsReadingOut.model_validate(r)
    return list(seen.values())


@router.get("/patient/{patient_id}", response_model=list[VitalsReadingOut])
def patient_history(
    patient_id: int,
    db: DbDep,
    user: User = Depends(require_permission("monitoring.view")),
    window_s: int = Query(600, ge=30, le=86400),
    limit: int = Query(500, le=5000),
):
    return [
        VitalsReadingOut.model_validate(r)
        for r in PatientRepository(db).recent_vitals(patient_id, window_s=window_s, limit=limit)
    ]


@router.post("/ingest", response_model=VitalsReadingOut, status_code=status.HTTP_202_ACCEPTED)
async def ingest(payload: VitalsReadingIn, db: DbDep, _: User = Depends(require_permission("devices.manage"))):
    """Gateway ingestion endpoint (used by the IoT simulator / MQTT bridge).

    async so telemetry fan-out runs on the main event loop where WebSocket
    connections live (reliable real-time vitals delivery)."""
    reading = TelemetryService(db).ingest(payload.model_dump())
    return VitalsReadingOut.model_validate(reading)
