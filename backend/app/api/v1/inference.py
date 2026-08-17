from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.repositories.domain import InferenceRepository
from app.schemas.common import Page, paginate
from app.schemas.ml import InferenceLogOut, InferenceRequest
from app.services.inference_service import InferenceService

router = APIRouter(prefix="/inference", tags=["inference"])


@router.get("", response_model=Page[InferenceLogOut])
def list_inference(
    db: DbDep,
    user: User = Depends(require_permission("edge.view")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    anomaly_only: bool = Query(False),
):
    repo = InferenceRepository(db)
    total = repo.count({"anomaly_detected": True} if anomaly_only else None)
    logs = repo.list(offset=(page - 1) * page_size, limit=page_size,
                     filters={"anomaly_detected": True} if anomaly_only else None,
                     order_by=InferenceRepository.model.created_at.desc())
    return paginate([InferenceLogOut.model_validate(l) for l in logs], total, page, page_size)


@router.get("/stats", response_model=dict)
def inference_stats(db: DbDep, _: User = Depends(require_permission("edge.view"))):
    return InferenceRepository(db).stats()


@router.post("/replay", response_model=InferenceLogOut)
def replay(payload: InferenceRequest, db: DbDep, _: User = Depends(require_permission("models.view"))):
    """Replay a vitals window through a model (Simulation Lab)."""
    log = InferenceService(db).execute(
        window=payload.window,
        model_id=payload.model_id,
        edge_executed=True,
    )
    return InferenceLogOut.model_validate(log)
