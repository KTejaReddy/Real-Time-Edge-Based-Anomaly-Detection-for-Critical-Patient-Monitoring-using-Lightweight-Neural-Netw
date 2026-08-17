from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.repositories.domain import DeviceRepository
from app.schemas.clinical import DeviceCreate, DeviceOut, DeviceUpdate
from app.schemas.common import Message, Page, paginate
from app.services.device_service import DeviceService

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=Page[DeviceOut])
def list_devices(
    db: DbDep,
    user: User = Depends(require_permission("devices.view")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    status_: Optional[str] = Query(None, alias="status"),
    device_type: Optional[str] = None,
):
    repo = DeviceRepository(db)
    filters = {k: v for k, v in {"edge_status": status_, "device_type": device_type}.items() if v}
    total = repo.count(filters)
    devices = repo.list(offset=(page - 1) * page_size, limit=page_size, filters=filters,
                        order_by=DeviceRepository.model.edge_status.asc())
    return paginate([DeviceOut.model_validate(d) for d in devices], total, page, page_size)


@router.post("", response_model=DeviceOut, status_code=status.HTTP_201_CREATED)
def create_device(payload: DeviceCreate, db: DbDep, _: User = Depends(require_permission("devices.manage"))):
    repo = DeviceRepository(db)
    if repo.get_by(device_id=payload.device_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Device ID already registered")
    device = repo.create(**payload.model_dump())
    db.commit()
    return DeviceOut.model_validate(device)


@router.get("/{device_id}", response_model=DeviceOut)
def get_device(device_id: str, db: DbDep, user: User = Depends(require_permission("devices.view"))):
    device = DeviceRepository(db).get_by(device_id=device_id)
    if not device:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")
    return DeviceOut.model_validate(device)


@router.patch("/{device_id}", response_model=DeviceOut)
def update_device(
    device_id: str, payload: DeviceUpdate, db: DbDep, _: User = Depends(require_permission("devices.manage"))
):
    repo = DeviceRepository(db)
    device = repo.get_by(device_id=device_id)
    if not device:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")
    repo.update(device, **payload.model_dump(exclude_unset=True))
    db.commit()
    return DeviceOut.model_validate(device)


@router.delete("/{device_id}", response_model=Message)
def delete_device(device_id: str, db: DbDep, _: User = Depends(require_permission("devices.manage"))):
    repo = DeviceRepository(db)
    device = repo.get_by(device_id=device_id)
    if not device:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")
    repo.delete(device)
    db.commit()
    return Message(message="Device decommissioned")


@router.post("/{device_id}/heartbeat", response_model=DeviceOut)
async def heartbeat(device_id: str, payload: Optional[dict] = None, db: DbDep = None):
    """Device telemetry heartbeat (MQTT bridge + simulator).

    Intentionally unauthenticated: mirrors what the gateway / MQTT bridge
    calls with device credentials. The `db` default of None is only to keep
    the signature friendly for direct invocation; DbDep injects the session.
    async keeps device fan-out on the main event loop (WebSocket delivery).
    """
    device = DeviceService(db).heartbeat(device_id, payload or {})
    return DeviceOut.model_validate(device)
