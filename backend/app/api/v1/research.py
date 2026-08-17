from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.models.research import ResearchExperiment, TrainingRun
from app.schemas.common import Message, Page, paginate
from app.schemas.ml import ExperimentCreate, ExperimentOut, TrainingRunCreate, TrainingRunOut
from app.services.audit_service import AuditService

router = APIRouter(prefix="/research", tags=["research"])


@router.get("", response_model=Page[ExperimentOut])
def list_experiments(
    db: DbDep,
    user: User = Depends(require_permission("research.view")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    total = db.query(ResearchExperiment).count()
    items = (
        db.query(ResearchExperiment)
        .order_by(ResearchExperiment.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return paginate([ExperimentOut.model_validate(e) for e in items], total, page, page_size)


@router.post("", response_model=ExperimentOut, status_code=status.HTTP_201_CREATED)
def create_experiment(payload: ExperimentCreate, db: DbDep, user: User = Depends(require_permission("research.manage"))):
    exp = ResearchExperiment(
        name=payload.name,
        description=payload.description,
        hypothesis=payload.hypothesis,
        dataset=payload.dataset,
        created_by=user.id,
    )
    db.add(exp)
    db.commit()
    AuditService(db).record(action="research.create", resource_type="experiment", actor=user,
                            resource_id=str(exp.id))
    db.commit()
    return ExperimentOut.model_validate(exp)


@router.get("/{experiment_id}", response_model=ExperimentOut)
def get_experiment(experiment_id: int, db: DbDep, user: User = Depends(require_permission("research.view"))):
    exp = db.get(ResearchExperiment, experiment_id)
    if not exp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Experiment not found")
    return ExperimentOut.model_validate(exp)


@router.post("/runs", response_model=TrainingRunOut, status_code=status.HTTP_201_CREATED)
def create_training_run(payload: TrainingRunCreate, db: DbDep, user: User = Depends(require_permission("training.manage"))):
    run = TrainingRun(**payload.model_dump(), status="queued")
    db.add(run)
    db.commit()
    return TrainingRunOut.model_validate(run)


@router.get("/runs/list", response_model=Page[TrainingRunOut])
def list_runs(
    db: DbDep,
    user: User = Depends(require_permission("research.view")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    total = db.query(TrainingRun).count()
    runs = (
        db.query(TrainingRun)
        .order_by(TrainingRun.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return paginate([TrainingRunOut.model_validate(r) for r in runs], total, page, page_size)


@router.post("/runs/{run_id}/simulate", response_model=TrainingRunOut)
def simulate_run(run_id: int, db: DbDep, user: User = Depends(require_permission("training.manage"))):
    """Complete a queued run with deterministic simulated training metrics."""
    run = db.get(TrainingRun, run_id)
    if not run:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Run not found")
    from app.services.research_service import simulate_training

    simulate_training(run)
    db.commit()
    return TrainingRunOut.model_validate(run)


@router.delete("/{experiment_id}", response_model=Message)
def delete_experiment(experiment_id: int, db: DbDep, user: User = Depends(require_permission("research.manage"))):
    exp = db.get(ResearchExperiment, experiment_id)
    if not exp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Experiment not found")
    db.delete(exp)
    db.commit()
    return Message(message="Experiment deleted")
