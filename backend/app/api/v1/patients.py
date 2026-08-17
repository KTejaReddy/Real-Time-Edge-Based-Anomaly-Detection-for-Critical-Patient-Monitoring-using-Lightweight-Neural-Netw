from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.repositories.domain import AlertRepository, DeviceRepository, PatientRepository
from app.schemas.clinical import PatientCreate, PatientDetail, PatientSummary, PatientUpdate
from app.schemas.common import Message, Page, paginate

router = APIRouter(prefix="/patients", tags=["patients"])


def _detail(patient, db) -> PatientDetail:
    latest = PatientRepository(db).latest_vitals(patient.id)
    devices = DeviceRepository(db).list(filters={"patient_id": patient.id})
    open_alerts = AlertRepository(db).count(filters={"patient_id": patient.id, "status": "open"})
    detail = PatientDetail.model_validate(patient)
    detail.latest_vitals = latest
    detail.device_count = len(devices)
    detail.open_alerts = open_alerts
    return detail


@router.get("", response_model=Page[PatientSummary])
def list_patients(
    db: DbDep,
    user: User = Depends(require_permission("patients.view")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    status_: Optional[str] = Query(None, alias="status"),
    ward: Optional[str] = None,
    q: Optional[str] = None,
):
    repo = PatientRepository(db)
    if q:
        items = repo.search(q)
        return paginate([PatientSummary.model_validate(p) for p in items], len(items), 1, page_size)
    filters = {k: v for k, v in {"status": status_, "ward": ward}.items() if v}
    total = repo.count(filters)
    patients = repo.list(offset=(page - 1) * page_size, limit=page_size, filters=filters,
                         order_by=PatientRepository.model.status.asc())
    return paginate([PatientSummary.model_validate(p) for p in patients], total, page, page_size)


@router.post("", response_model=PatientDetail, status_code=status.HTTP_201_CREATED)
def create_patient(payload: PatientCreate, db: DbDep, _: User = Depends(require_permission("patients.manage"))):
    repo = PatientRepository(db)
    from app.services.patient_service import generate_mrn

    patient = repo.create(mrn=generate_mrn(db), **payload.model_dump())
    db.commit()
    return _detail(patient, db)


@router.get("/{patient_id}", response_model=PatientDetail)
def get_patient(patient_id: int, db: DbDep, user: User = Depends(require_permission("patients.view"))):
    patient = PatientRepository(db).get(patient_id)
    if not patient:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Patient not found")
    return _detail(patient, db)


@router.patch("/{patient_id}", response_model=PatientDetail)
def update_patient(
    patient_id: int,
    payload: PatientUpdate,
    db: DbDep,
    _: User = Depends(require_permission("patients.update")),
):
    repo = PatientRepository(db)
    patient = repo.get(patient_id)
    if not patient:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Patient not found")
    repo.update(patient, **payload.model_dump(exclude_unset=True))
    db.commit()
    return _detail(patient, db)


@router.delete("/{patient_id}", response_model=Message)
def delete_patient(patient_id: int, db: DbDep, _: User = Depends(require_permission("patients.manage"))):
    repo = PatientRepository(db)
    patient = repo.get(patient_id)
    if not patient:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Patient not found")
    repo.delete(patient)
    db.commit()
    return Message(message="Patient discharged and archived")
