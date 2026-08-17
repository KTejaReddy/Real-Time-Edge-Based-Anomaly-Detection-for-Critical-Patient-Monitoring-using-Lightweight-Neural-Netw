from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.repositories.domain import ModelRepository
from app.schemas.common import Message, Page, paginate
from app.schemas.ml import ModelCreate, ModelDeploy, ModelOut, ModelUpdate
from app.services.audit_service import AuditService
from app.services.model_service import ModelService

router = APIRouter(prefix="/models", tags=["edge-models"])


@router.get("", response_model=Page[ModelOut])
def list_models(
    db: DbDep,
    user: User = Depends(require_permission("models.view")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    architecture: Optional[str] = None,
    status_: Optional[str] = Query(None, alias="status"),
):
    repo = ModelRepository(db)
    filters = {k: v for k, v in {"architecture": architecture, "status": status_}.items() if v}
    total = repo.count(filters)
    models = repo.list(offset=(page - 1) * page_size, limit=page_size, filters=filters,
                       order_by=ModelRepository.model.created_at.desc())
    return paginate([ModelOut.model_validate(m) for m in models], total, page, page_size)


@router.post("", response_model=ModelOut, status_code=status.HTTP_201_CREATED)
def create_model(payload: ModelCreate, db: DbDep, user: User = Depends(require_permission("models.manage"))):
    model = ModelService(db).create(payload, actor=user)
    AuditService(db).record(action="model.create", resource_type="model", actor=user,
                            resource_id=str(model.id), details={"architecture": model.architecture})
    db.commit()
    return ModelOut.model_validate(model)


@router.get("/{model_id}", response_model=ModelOut)
def get_model(model_id: int, db: DbDep, user: User = Depends(require_permission("models.view"))):
    model = ModelRepository(db).get(model_id)
    if not model:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Model not found")
    return ModelOut.model_validate(model)


@router.patch("/{model_id}", response_model=ModelOut)
def update_model(
    model_id: int, payload: ModelUpdate, db: DbDep, user: User = Depends(require_permission("models.manage"))
):
    repo = ModelRepository(db)
    model = repo.get(model_id)
    if not model:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Model not found")
    repo.update(model, **payload.model_dump(exclude_unset=True))
    db.commit()
    return ModelOut.model_validate(model)


@router.post("/{model_id}/metrics", response_model=ModelOut)
def register_metrics(
    model_id: int, payload: dict, db: DbDep, user: User = Depends(require_permission("models.manage"))
):
    try:
        model = ModelService(db).register_metrics(model_id, payload)
    except ValueError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Model not found")
    db.commit()
    return ModelOut.model_validate(model)


@router.post("/{model_id}/deploy", response_model=dict)
def deploy_model(
    model_id: int, payload: ModelDeploy, db: DbDep, user: User = Depends(require_permission("models.deploy"))
):
    try:
        result = ModelService(db).deploy(model_id, payload.device_ids, actor=user)
    except ValueError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Model not found")
    AuditService(db).record(action="model.deploy", resource_type="model", actor=user,
                            resource_id=str(model_id), details=result)
    db.commit()
    return result


@router.post("/compare", response_model=list[dict])
def compare_models(payload: list[int], db: DbDep, user: User = Depends(require_permission("models.view"))):
    return ModelService(db).compare(payload[:10])


@router.get("/backends/list", response_model=list[dict])
def list_backends(_: User = Depends(require_permission("models.view"))):
    from app.ml.engine import registry

    return [{"name": name} for name in registry.list_backends()]


@router.delete("/{model_id}", response_model=Message)
def delete_model(model_id: int, db: DbDep, user: User = Depends(require_permission("models.manage"))):
    repo = ModelRepository(db)
    model = repo.get(model_id)
    if not model:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Model not found")
    repo.delete(model)
    db.commit()
    return Message(message="Model archived")
