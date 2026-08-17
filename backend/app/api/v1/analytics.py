from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.models.alert import Alert
from app.models.device import EdgeDevice
from app.models.inference import InferenceLog
from app.models.patient import Patient

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _buckets(days: int):
    today = datetime.utcnow().replace(tzinfo=None).date()
    return [(today - timedelta(days=i)) for i in range(days - 1, -1, -1)]


@router.get("/alert-timeline", response_model=list[dict])
def alert_timeline(
    db: DbDep,
    _: User = Depends(require_permission("analytics.view")),
    days: int = Query(14, ge=1, le=90),
):
    out = []
    for day in _buckets(days):
        start = datetime.combine(day, datetime.min.time())
        end = start + timedelta(days=1)
        counts = (
            db.query(Alert.severity, Alert.status)
            .filter(Alert.created_at >= start, Alert.created_at < end)
            .all()
        )
        row = {"date": day.isoformat(), "total": len(counts), "critical": 0, "high": 0, "medium": 0, "low": 0}
        for severity, _status in counts:
            if severity in row:
                row[severity] += 1
        out.append(row)
    return out


@router.get("/anomaly-distribution", response_model=list[dict])
def anomaly_distribution(db: DbDep, _: User = Depends(require_permission("analytics.view"))):
    rows = db.query(InferenceLog.anomaly_type, InferenceLog.anomaly_type).filter(
        InferenceLog.anomaly_detected.is_(True)
    ).all()
    counts: dict[str, int] = {}
    for (t, _) in rows:
        counts[t or "unknown"] = counts.get(t or "unknown", 0) + 1
    return [{"type": k, "count": v} for k, v in sorted(counts.items(), key=lambda x: -x[1])]


@router.get("/model-accuracy", response_model=list[dict])
def model_accuracy(db: DbDep, _: User = Depends(require_permission("analytics.view"))):
    from app.models.model import EdgeModel

    return [
        {
            "name": m.name,
            "architecture": m.architecture,
            "accuracy": m.accuracy,
            "precision": m.precision,
            "recall": m.recall,
            "f1_score": m.f1_score,
            "roc_auc": m.roc_auc,
            "latency_ms": m.latency_ms,
            "size_kb": m.size_kb,
        }
        for m in db.query(EdgeModel).all()
    ]


@router.get("/hospital-occupancy", response_model=dict)
def occupancy(db: DbDep, _: User = Depends(require_permission("analytics.view"))):
    wards = {}
    for patient in db.query(Patient).filter(Patient.status != "discharged").all():
        wards.setdefault(patient.ward, {"occupied": 0, "critical": 0, "high_risk": 0})
        wards[patient.ward]["occupied"] += 1
        if patient.status == "critical":
            wards[patient.ward]["critical"] += 1
        if patient.status == "high_risk":
            wards[patient.ward]["high_risk"] += 1
    return {"wards": wards, "total_beds": 120}


@router.get("/device-health", response_model=list[dict])
def device_health(db: DbDep, _: User = Depends(require_permission("analytics.view"))):
    return [
        {
            "device_id": d.device_id,
            "name": d.name,
            "status": d.edge_status,
            "battery": d.battery_percent,
            "cpu": d.cpu_usage,
            "memory": d.memory_usage,
            "signal": d.signal_strength,
            "last_seen": d.last_seen.isoformat(),
        }
        for d in db.query(EdgeDevice).all()
    ]


@router.get("/bandwidth-savings", response_model=list[dict])
def bandwidth_savings(db: DbDep, _: User = Depends(require_permission("analytics.view")), days: int = Query(14)):
    out = []
    for day in _buckets(days):
        start = datetime.combine(day, datetime.min.time())
        end = start + timedelta(days=1)
        n = db.query(InferenceLog).filter(InferenceLog.created_at >= start, InferenceLog.created_at < end).count()
        out.append({"date": day.isoformat(), "cloud_samples": n, "edge_samples": n,
                    "bandwidth_saved_mb": round(n * 0.9 * 1.2 / 1024, 2)})
    return out
