from datetime import datetime, timedelta

from fastapi import APIRouter, Depends

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.models.alert import Alert
from app.models.inference import InferenceLog
from app.models.patient import Patient
from app.models.vitals import VitalsReading

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/patient/{patient_id}", response_model=dict)
def patient_report(patient_id: int, db: DbDep, _: User = Depends(require_permission("reports.view"))):
    patient = db.get(Patient, patient_id)
    if not patient:
        return {"error": "patient not found"}
    vitals = (
        db.query(VitalsReading)
        .filter(VitalsReading.patient_id == patient_id)
        .order_by(VitalsReading.measured_at.asc())
        .limit(5000)
        .all()
    )
    alerts = db.query(Alert).filter(Alert.patient_id == patient_id).order_by(Alert.created_at.desc()).limit(100).all()
    avg = {
        "hr": round(sum(v.hr or 0 for v in vitals) / max(len(vitals), 1), 1),
        "spo2": round(sum(v.spo2 or 0 for v in vitals) / max(len(vitals), 1), 1),
        "temperature": round(sum(v.temperature or 0 for v in vitals) / max(len(vitals), 1), 1),
        "respiration": round(sum(v.respiration or 0 for v in vitals) / max(len(vitals), 1), 1),
    }
    return {
        "patient_id": patient.id,
        "mrn": patient.mrn,
        "name": patient.full_name,
        "status": patient.status,
        "admitted_at": patient.admitted_at.isoformat(),
        "samples": len(vitals),
        "averages": avg,
        "alert_count": len(alerts),
        "critical_alerts": sum(1 for a in alerts if a.severity == "critical"),
        "recent_alerts": [
            {"id": a.id, "type": a.alert_type, "severity": a.severity, "status": a.status,
             "created_at": a.created_at.isoformat(), "message": a.message}
            for a in alerts[:20]
        ],
        "generated_at": datetime.utcnow().replace(tzinfo=None).isoformat(),
    }


@router.get("/summary", response_model=dict)
def hospital_summary(db: DbDep, _: User = Depends(require_permission("reports.view")), days: int = 7):
    since = datetime.utcnow().replace(tzinfo=None) - timedelta(days=days)
    patients = db.query(Patient).count()
    alerts = db.query(Alert).filter(Alert.created_at >= since).count()
    critical = db.query(Alert).filter(Alert.severity == "critical", Alert.created_at >= since).count()
    resolved = db.query(Alert).filter(Alert.status == "resolved", Alert.created_at >= since).count()
    inferences = db.query(InferenceLog).filter(InferenceLog.created_at >= since).count()
    anomalies = db.query(InferenceLog).filter(InferenceLog.anomaly_detected.is_(True), InferenceLog.created_at >= since).count()
    return {
        "period_days": days,
        "patients_total": patients,
        "alerts": alerts,
        "critical_alerts": critical,
        "resolved_alerts": resolved,
        "inferences": inferences,
        "anomalies": anomalies,
        "anomaly_rate": round(anomalies / max(inferences, 1) * 100, 2),
        "generated_at": datetime.utcnow().replace(tzinfo=None).isoformat(),
    }
