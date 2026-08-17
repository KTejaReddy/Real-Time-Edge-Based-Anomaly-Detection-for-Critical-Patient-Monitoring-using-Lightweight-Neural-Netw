from fastapi import APIRouter, Depends, HTTPException, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.schemas.common import Message, Page, paginate
from app.schemas.ml import SimulationCreate, SimulationOut
from app.services.audit_service import AuditService
from app.services.simulation_service import SimulationService

router = APIRouter(prefix="/simulation", tags=["simulation"])


@router.get("/scenarios", response_model=list[dict])
def list_scenarios(_: User = Depends(require_permission("simulation.manage"))):
    from app.services.simulation_service import SCENARIOS

    return [
        {"key": k, "name": k.replace("_", " ").title(),
         "description": (fn.__doc__ or "Simulated clinical event.").strip()}
        for k, fn in SCENARIOS.items()
    ]


@router.get("", response_model=Page[SimulationOut])
def list_runs(
    db: DbDep,
    _: User = Depends(require_permission("simulation.manage")),
    page: int = 1,
    page_size: int = 50,
):
    from app.models.simulation import SimulationRun

    total = db.query(SimulationRun).count()
    runs = db.query(SimulationRun).order_by(SimulationRun.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return paginate([SimulationOut.model_validate(r) for r in runs], total, page, page_size)


@router.post("", response_model=SimulationOut, status_code=status.HTTP_201_CREATED)
def create_run(payload: SimulationCreate, db: DbDep, user: User = Depends(require_permission("simulation.manage"))):
    run = SimulationService(db).create(payload, actor_id=user.id)
    AuditService(db).record(action="simulation.create", resource_type="simulation", actor=user,
                            resource_id=str(run.id), details={"scenario": run.scenario})
    db.commit()
    return SimulationOut.model_validate(run)


@router.post("/{run_id}/start", response_model=SimulationOut)
async def start_run(run_id: int, db: DbDep, user: User = Depends(require_permission("simulation.manage"))):
    svc = SimulationService(db)
    run = svc.get(run_id)
    if not run:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Simulation not found")
    run = await svc.run(run)
    AuditService(db).record(action="simulation.start", resource_type="simulation", actor=user,
                            resource_id=str(run_id), details={"status": run.status})
    db.commit()
    return SimulationOut.model_validate(run)


@router.delete("/{run_id}", response_model=Message)
def delete_run(run_id: int, db: DbDep, _: User = Depends(require_permission("simulation.manage"))):
    from app.models.simulation import SimulationRun

    run = db.get(SimulationRun, run_id)
    if not run:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Simulation not found")
    db.delete(run)
    db.commit()
    return Message(message="Simulation run deleted")
