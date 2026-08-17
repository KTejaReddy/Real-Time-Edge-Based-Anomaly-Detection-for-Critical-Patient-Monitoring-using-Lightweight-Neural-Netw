from fastapi import APIRouter, Depends

from app.core.deps import CurrentUser, require_permission
from app.models.user import User
from app.schemas.ops import SystemSettings

router = APIRouter(prefix="/settings", tags=["settings"])

_DEFAULTS = SystemSettings().model_dump()


@router.get("", response_model=SystemSettings)
def get_settings(_: User = Depends(require_permission("settings.manage"))):
    return SystemSettings(**_DEFAULTS)


@router.patch("", response_model=SystemSettings)
def update_settings(payload: SystemSettings, _: User = Depends(require_permission("settings.manage"))):
    _DEFAULTS.update(payload.model_dump(exclude_unset=True))
    return SystemSettings(**_DEFAULTS)
