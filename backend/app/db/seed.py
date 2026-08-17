"""Deterministic demo dataset: users, patients, devices, models, alerts,
inference logs, integrations, notifications and audit entries.

Run standalone:  python -m app.db.seed --count 120 --reset
"""
import argparse
import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.security import encrypt_secret, hash_password
from app.db.session import SessionLocal, init_db
from app.models.alert import Alert, AlertEvent
from app.models.audit import AuditLog
from app.models.device import EdgeDevice
from app.models.inference import InferenceLog
from app.models.integration import Integration
from app.models.model import EdgeModel
from app.models.notification import Notification
from app.models.patient import Patient
from app.models.research import ResearchExperiment, TrainingRun
from app.models.simulation import SimulationRun
from app.models.user import User
from app.models.vitals import VitalsReading

FIRST_NAMES = [
    "Aarav", "Priya", "Rohan", "Ananya", "Vikram", "Sneha", "Arjun", "Meera", "Karthik", "Divya",
    "Rahul", "Pooja", "Sanjay", "Kavita", "Nikhil", "Ritu", "Aditya", "Neha", "Varun", "Shreya",
    "James", "Emma", "Liam", "Olivia", "Noah", "Ava", "Ethan", "Sophia", "Lucas", "Mia",
    "Daniel", "Isabella", "Henry", "Amelia", "Jack", "Charlotte", "Owen", "Grace", "Leo", "Zoe",
]
LAST_NAMES = [
    "Sharma", "Patel", "Iyer", "Reddy", "Gupta", "Mehta", "Desai", "Nair", "Kulkarni", "Joshi",
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Wilson", "Moore",
    "Chen", "Kim", "Nguyen", "Kumar", "Singh", "Das", "Bose", "Rao", "Menon", "Agarwal",
]
WARDS = ["ICU-1", "ICU-2", "CCU", "MED-WARD", "SURG-WARD", "PED-WARD"]
ROOMS = ["A", "B", "C", "D", "E"]
DEVICE_TYPES = ["wearable_band", "bedside_monitor", "ecg_patch", "pulse_oximeter"]
HW_MODELS = ["EdgeBand-2000", "VitalWatch-900", "PulseCore-Mini", "CardioPatch-1"]

ANOMALY_TYPES = [
    "bradycardia", "tachycardia", "hypoxia", "hyperthermia", "hypothermia",
    "arrhythmia", "irregular_ecg", "device_failure", "sensor_failure", "low_battery",
    "disconnection", "respiratory_failure",
]
SEVERITIES = ["low", "medium", "high", "critical"]
STATUSES = ["open", "acknowledged", "escalated", "resolved"]
PROVIDERS = [
    "openai", "gemini", "groq", "deepseek", "openrouter", "ollama",
    "fhir", "hl7", "mqtt", "twilio", "firebase", "email", "sms", "webhook",
]
ARCHITECTURES = ["tiny_cnn", "tiny_lstm", "autoencoder", "isolation_forest", "ensemble"]
CONDITIONS = ["Hypertension", "Type 2 Diabetes", "COPD", "Post-MI", "Atrial Fibrillation",
              "Asthma", "Chronic Kidney Disease", "Heart Failure", "Sepsis Risk", "Post-Surgical"]
MEDICATIONS = ["Metoprolol", "Lisinopril", "Metformin", "Salbutamol", "Warfarin", "Aspirin",
               "Furosemide", "Amiodarone", "Insulin", "Atorvastatin"]
ALLERGIES_POOL = ["Penicillin", "Sulfa drugs", "Latex", "Codeine", "Iodine", "None", "None", "None"]


def _rng(seed_base: int) -> random.Random:
    return random.Random(seed_base)


def seed_users(db: Session) -> dict[str, User]:
    pw = hash_password("EdgeCare@123")
    users = {
        "admin": User(username="admin", email="admin@edgecare.hospital", full_name="Dr. Arjun Mehta",
                      role="admin", department="Administration", title="Chief Medical Information Officer", password_hash=pw, is_superuser=True),
        "doctor": User(username="doctor", email="doctor@edgecare.hospital", full_name="Dr. Meera Krishnan",
                       role="doctor", department="Cardiology", title="Senior Consultant", password_hash=pw),
        "nurse": User(username="nurse", email="nurse@edgecare.hospital", full_name="Priya Nair",
                      role="nurse", department="ICU", title="Charge Nurse", password_hash=pw),
        "researcher": User(username="researcher", email="researcher@edgecare.hospital", full_name="Dr. Vikram Iyer",
                           role="researcher", department="Research & Innovation", title="ML Research Lead", password_hash=pw),
        "bioeng": User(username="bioeng", email="bioeng@edgecare.hospital", full_name="Rohan Desai",
                       role="biomedical_engineer", department="Biomedical Engineering", title="Lead BioMed Engineer", password_hash=pw),
        "patient": User(username="patient", email="patient@edgecare.hospital", full_name="Sneha Patel",
                        role="patient", department=None, title="Patient", password_hash=pw),
    }
    db.add_all(users.values())

    doctor_names = [("Dr. Kavita Rao", "Cardiology"), ("Dr. Sanjay Kulkarni", "Pulmonology"),
                    ("Dr. Aditya Bose", "Neurology"), ("Dr. Neha Agarwal", "Nephrology"),
                    ("Dr. Daniel Wilson", "Surgery"), ("Dr. Emma Garcia", "Pediatrics")]
    nurses = [("Ritu Menon", "ICU-1"), ("Nikhil Singh", "ICU-2"), ("Divya Sharma", "CCU"),
              ("Leo Thomas", "MED-WARD"), ("Grace Davis", "SURG-WARD"), ("Jack Miller", "PED-WARD")]
    for i, (name, dept) in enumerate(doctor_names):
        users[f"doc{i}"] = User(username=f"doctor{i+1}", email=f"doctor{i+1}@edgecare.hospital",
                                full_name=name, role="doctor", department=dept,
                                title="Consultant", password_hash=pw)
    for i, (name, dept) in enumerate(nurses):
        users[f"nurse{i}"] = User(username=f"nurse{i+1}", email=f"nurse{i+1}@edgecare.hospital",
                                  full_name=name, role="nurse", department=dept,
                                  title="Staff Nurse", password_hash=pw)
    db.add_all([users[k] for k in users if k.startswith("doc") or k.startswith("nurse")])
    db.flush()
    return users


def seed_patients(db: Session, users: dict, count: int) -> list[Patient]:
    rng = _rng(7)
    doctors = [u for k, u in users.items() if u.role == "doctor"]
    nurses = [u for k, u in users.items() if u.role == "nurse"]
    patients = []
    for i in range(1, count + 1):
        status = rng.choices(
            ["critical", "high_risk", "stable", "recovering", "stable", "stable", "high_risk"],
            weights=[8, 14, 34, 20, 34, 34, 14] if i % 7 != 0 else [30, 25, 20, 15, 5, 5, 0],
        )[0]
        dob = datetime(1960 + rng.randint(0, 55), rng.randint(1, 12), rng.randint(1, 28)).date()
        admitted = datetime.utcnow() - timedelta(days=rng.randint(0, 14), hours=rng.randint(0, 20))
        patient = Patient(
            mrn=f"EC{rng.randint(10_000_000, 99_999_999)}",
            first_name=rng.choice(FIRST_NAMES),
            last_name=rng.choice(LAST_NAMES),
            gender=rng.choice(["male", "female"]),
            date_of_birth=dob,
            blood_type=rng.choice(["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]),
            height_cm=round(rng.uniform(150, 190), 1),
            weight_kg=round(rng.uniform(45, 110), 1),
            allergies=rng.sample(ALLERGIES_POOL, rng.randint(0, 2)),
            conditions=rng.sample(CONDITIONS, rng.randint(1, 3)),
            medications=rng.sample(MEDICATIONS, rng.randint(1, 4)),
            ward=rng.choice(WARDS),
            room=f"{rng.choice(ROOMS)}-{rng.randint(1, 30):02d}",
            bed=f"{rng.randint(1, 4):02d}",
            status=status,
            risk_score=round(rng.uniform(0.05, 0.95), 3),
            primary_doctor_id=rng.choice(doctors).id,
            nurse_id=rng.choice(nurses).id,
            admitted_at=admitted,
            notes=rng.choice([None, None, "Monitor hourly.", "Allergic to contrast dye.", "NPO after midnight."]),
        )
        patients.append(patient)
    db.add_all(patients)
    db.flush()
    return patients


def seed_devices(db: Session, patients: list[Patient]) -> list[EdgeDevice]:
    rng = _rng(13)
    devices = []
    for idx, patient in enumerate(patients[:]):
        d = EdgeDevice(
            device_id=f"EDG-{rng.randint(1000, 9999)}-{idx:04d}",
            name=f"{patient.first_name}'s Monitor",
            device_type=rng.choice(DEVICE_TYPES),
            hardware_model=rng.choice(HW_MODELS),
            firmware_version=f"{rng.randint(1, 3)}.{rng.randint(0, 9)}.{rng.randint(0, 9)}",
            ip_address=f"10.0.{rng.randint(1, 254)}.{rng.randint(1, 254)}",
            mac_address=":".join(f"{rng.randint(0, 255):02X}" for _ in range(6)),
            location=f"{patient.ward} {patient.room}",
            battery_percent=round(rng.uniform(18, 100), 1),
            signal_strength=rng.randint(-78, -38),
            cpu_usage=round(rng.uniform(2, 45), 1),
            memory_usage=round(rng.uniform(10, 65), 1),
            temperature=round(rng.uniform(34, 42), 1),
            power_mw=round(rng.uniform(25, 160), 1),
            edge_status="online",
            is_connected=True,
            last_seen=datetime.utcnow() - timedelta(seconds=rng.randint(0, 40)),
            mqtt_topic=f"edgecare/devices/{patient.id}/vitals",
            patient_id=patient.id,
            assigned_model_id=rng.randint(1, 5),
        )
        devices.append(d)
    # A few offline / low battery devices
    for d in devices[::25]:
        d.edge_status = "low_battery"
        d.battery_percent = round(rng.uniform(6, 14), 1)
    for d in devices[::31]:
        d.is_connected = False
        d.edge_status = "offline"
        d.last_seen = datetime.utcnow() - timedelta(minutes=rng.randint(30, 300))
    db.add_all(devices)
    db.flush()
    return devices


def seed_models(db: Session, user: User) -> list[EdgeModel]:
    rng = _rng(19)
    profiles = {
        "tiny_cnn": (0.932, 4.1, 210, 0.42, 42, 320),
        "tiny_lstm": (0.918, 6.3, 320, 0.85, 55, 480),
        "autoencoder": (0.951, 3.2, 150, 0.28, 38, 260),
        "isolation_forest": (0.906, 2.4, 90, 0.05, 22, 140),
        "ensemble": (0.964, 9.8, 640, 1.40, 88, 900),
    }
    models = []
    for i, arch in enumerate(ARCHITECTURES):
        acc, lat, size, params, power, mem = profiles[arch]
        models.append(EdgeModel(
            name=f"{arch.replace('_', ' ').title()} Edge v{i + 1}.0",
            slug=arch,
            version=f"1.{i}.0",
            framework=rng.choice(["tflite", "onnx"]),
            architecture=arch,
            description=f"Lightweight {arch} for on-device anomaly detection.",
            input_channels=8,
            window_size=128,
            accuracy=round(acc + rng.uniform(-0.01, 0.01), 3),
            precision=round(acc + rng.uniform(0, 0.03), 3),
            recall=round(acc - rng.uniform(0.01, 0.03), 3),
            f1_score=round(acc + rng.uniform(0, 0.015), 3),
            roc_auc=round(min(0.99, acc + 0.03), 3),
            latency_ms=round(lat + rng.uniform(-0.4, 0.4), 2),
            size_kb=size,
            params_millions=params,
            power_mw=power,
            memory_kb=mem,
            status="deployed" if i in (0, 2, 4) else "validated",
            deployed_at=datetime.utcnow() - timedelta(days=rng.randint(2, 40)) if i in (0, 2, 4) else None,
            deployed_device_count=rng.randint(8, 40),
            created_by=user.id,
        ))
    db.add_all(models)
    db.flush()
    return models


def seed_alerts(db: Session, patients: list[Patient], days: int = 14) -> list[Alert]:
    rng = _rng(23)
    alerts = []
    for i in range(90):
        patient = rng.choice(patients)
        created = datetime.utcnow() - timedelta(days=rng.uniform(0, days), hours=rng.uniform(0, 24))
        severity = rng.choices(SEVERITIES, weights=[15, 35, 30, 20])[0]
        status = "resolved" if rng.random() < 0.7 else rng.choice(["open", "acknowledged", "escalated"])
        alert_type = rng.choice(ANOMALY_TYPES)
        resolved_at = created + timedelta(minutes=rng.randint(2, 120)) if status == "resolved" else None
        alert = Alert(
            patient_id=patient.id,
            device_id=patient.devices[0].device_id if patient.devices else None,
            alert_type=alert_type,
            severity=severity,
            status=status,
            source=rng.choice(["edge", "edge", "edge", "cloud"]),
            message=f"{alert_type.replace('_', ' ').title()} detected for {patient.first_name} {patient.last_name}",
            recommended_action=f"Recommended action for {alert_type}: notify clinical team immediately.",
            confidence=round(rng.uniform(0.72, 0.99), 3),
            risk_score=round(rng.uniform(0.3, 0.97), 3),
            escalation_level=rng.randint(0, 2),
            acknowledged_at=created + timedelta(minutes=rng.randint(1, 10)) if status in ("acknowledged", "escalated", "resolved") else None,
            escalated_at=created + timedelta(minutes=rng.randint(11, 20)) if status == "escalated" else None,
            resolved_at=resolved_at,
            resolution_note=rng.choice([None, "Patient stabilized.", "Vitals returned to normal.", "Device recalibrated."]),
            created_at=created,
        )
        alerts.append(alert)
    db.add_all(alerts)
    db.flush()
    for alert in alerts:
        ev = AlertEvent(alert_id=alert.id, action="created", actor_name="Edge Engine", note="Anomaly raised on-device", created_at=alert.created_at)
        db.add(ev)
        if alert.acknowledged_at:
            db.add(AlertEvent(alert_id=alert.id, action="acknowledged", actor_name="Dr. Meera Krishnan", created_at=alert.acknowledged_at))
        if alert.resolved_at:
            db.add(AlertEvent(alert_id=alert.id, action="resolved", actor_name="Dr. Meera Krishnan", created_at=alert.resolved_at))
    db.flush()
    return alerts


def seed_inferences(db: Session, patients: list[Patient], models: list[EdgeModel], hours: int = 24) -> None:
    rng = _rng(29)
    logs = []
    now = datetime.utcnow()
    step = 2  # seconds per inference sample
    total = int(hours * 3600 / step)
    for i in range(total):
        patient = patients[i % len(patients)]
        model = models[i % len(models)]
        anomaly = rng.random() < 0.04
        risk = round(rng.uniform(0.02, 0.6) + (0.5 if anomaly else 0), 3)
        logs.append(InferenceLog(
            patient_id=patient.id,
            device_id=patient.devices[0].device_id if patient.devices else None,
            model_id=model.id,
            model_name=model.name,
            input_signature={"window_size": 128, "channels": 8},
            anomaly_detected=anomaly,
            anomaly_type=rng.choice(ANOMALY_TYPES) if anomaly else None,
            confidence=round(rng.uniform(0.7, 0.99), 3) if anomaly else round(rng.uniform(0.55, 0.9), 3),
            risk_score=min(0.99, risk),
            decision="critical" if anomaly and rng.random() < 0.3 else ("warning" if anomaly else "normal"),
            latency_ms=round(rng.uniform(1.5, 9.5), 2),
            cpu_usage=round(rng.uniform(2, 40), 1),
            power_mw=round(rng.uniform(20, 90), 1),
            memory_kb=round(rng.uniform(120, 900), 0),
            edge_executed=rng.random() < 0.97,
            created_at=now - timedelta(seconds=total * step - i * step),
        ))
        if len(logs) >= 3000:
            break
    db.add_all(logs)
    db.flush()


def seed_vitals(db: Session, patients: list[Patient], minutes: int = 30) -> None:
    rng = _rng(31)
    now = datetime.utcnow()
    rows = []
    for patient in patients:
        base_hr = rng.choice([62, 68, 74, 80, 88])
        base_spo2 = rng.choice([96, 97, 98])
        base_temp = rng.uniform(36.4, 37.4)
        base_resp = rng.choice([13, 15, 17, 19])
        for i in range(minutes):
            critical = patient.status == "critical"
            hr = base_hr + rng.uniform(-4, 4) + (18 if critical else 0)
            spo2 = min(100, base_spo2 + rng.uniform(-1.5, 0.5) - (6 if critical else 0))
            rows.append(VitalsReading(
                patient_id=patient.id,
                device_id=patient.devices[0].device_id if patient.devices else None,
                hr=round(hr, 1),
                spo2=round(spo2, 1),
                temperature=round(base_temp + rng.uniform(-0.15, 0.15) + (1.2 if critical else 0), 1),
                respiration=round(base_resp + rng.uniform(-1, 1), 1),
                systolic=round(120 + rng.uniform(-8, 8) + (25 if critical else 0), 0),
                diastolic=round(78 + rng.uniform(-6, 6) + (12 if critical else 0), 0),
                stress_index=round(rng.uniform(15, 40) + (35 if critical else 0), 0),
                ecg_hrv=round(rng.uniform(30, 90), 1),
                risk_score=round(rng.uniform(0.05, 0.85), 3),
                anomaly=rng.random() < (0.35 if critical else 0.03),
                measured_at=now - timedelta(minutes=minutes - i),
            ))
        if len(rows) >= 4000:
            break
    db.add_all(rows)
    db.flush()


def seed_integrations(db: Session) -> None:
    statuses = {"openai": "connected", "gemini": "connected", "groq": "configured", "deepseek": "configured",
                "openrouter": "configured", "ollama": "connected", "fhir": "connected", "hl7": "connected",
                "mqtt": "connected", "twilio": "disabled", "firebase": "disabled", "email": "configured",
                "sms": "disabled", "webhook": "configured"}
    configs = {"ollama": {"base_url": "http://localhost:11434", "model": "llama3"},
               "openai": {"model": "gpt-4o-mini"}, "gemini": {"model": "gemini-1.5-flash"},
               "webhook": {"url": "https://hooks.example.com/edgecare"}}
    for i, provider in enumerate(PROVIDERS):
        db.add(Integration(
            name=f"{provider.upper()} Integration",
            provider=provider,
            status=statuses.get(provider, "disabled"),
            encrypted_key=encrypt_secret(f"sk-demo-{provider}-{i}"),
            endpoint=f"https://api.{provider}.example/v1" if provider not in ("ollama", "mqtt") else None,
            config=configs.get(provider, {}),
            latency_ms=round(120 + i * 37.3, 1),
            last_checked_at=datetime.utcnow() - timedelta(minutes=i * 7),
            health={"latency_ms": round(120 + i * 37.3, 1), "uptime_pct": 99.2 - i * 0.4},
            is_healthy=statuses.get(provider) == "connected",
        ))
    db.flush()


def seed_research(db: Session, user: User) -> None:
    rng = _rng(37)
    exp = ResearchExperiment(
        name="Lightweight Model Benchmark on Synthetic ICU Vitals",
        description="Benchmarking Tiny CNN, Tiny LSTM, Autoencoder and Isolation Forest "
                    "for edge anomaly detection on 50k synthetic windows.",
        status="completed",
        hypothesis="Autoencoder achieves best F1 on ECG anomaly windows at the lowest latency.",
        dataset="synthetic_icu_vitals_50k",
        created_by=user.id,
    )
    db.add(exp)
    db.flush()
    for i, arch in enumerate(ARCHITECTURES):
        run = TrainingRun(
            experiment_id=exp.id,
            model_name=f"{arch} v1.0",
            architecture=arch,
            epochs=30,
            batch_size=64,
            learning_rate=0.001,
            dataset_size=50000,
            validation_split=0.2,
            train_loss=round(0.12 - i * 0.01, 4),
            val_loss=round(0.15 - i * 0.008, 4),
            accuracy=round(0.9 + rng.uniform(0, 0.06), 4),
            precision=round(0.9 + rng.uniform(0, 0.05), 4),
            recall=round(0.88 + rng.uniform(0, 0.06), 4),
            f1_score=round(0.9 + rng.uniform(0, 0.05), 4),
            roc_auc=round(0.94 + rng.uniform(0, 0.04), 4),
            confusion_matrix=[[38000, 900], [1100, 10000]],
            epoch_metrics=[{"epoch": e, "train_loss": round(0.5 / (e + 1) + 0.05, 4),
                            "val_loss": round(0.55 / (e + 1) + 0.06, 4), "accuracy": round(min(0.96, 0.4 + e * 0.02), 4)}
                           for e in range(1, 31)],
            duration_s=round(180 + i * 90, 1),
            status="completed",
            started_at=datetime.utcnow() - timedelta(hours=5 - i),
            completed_at=datetime.utcnow() - timedelta(hours=4 - i),
        )
        db.add(run)
    db.flush()


def seed_ops(db: Session, user: User, alerts: list[Alert]) -> None:
    for i in range(40):
        db.add(Notification(
            user_id=user.id if i % 3 else None,
            title=alerts[i % len(alerts)].alert_type.replace("_", " ").title() + " alert",
            message=alerts[i % len(alerts)].message,
            level=alerts[i % len(alerts)].severity if alerts[i % len(alerts)].severity in ("info", "success", "warning", "critical") else "warning",
            category="alert",
            action_url=f"/alerts/{alerts[i % len(alerts)].id}",
            read=i % 2 == 0,
            created_at=datetime.utcnow() - timedelta(minutes=i * 17),
        ))
    for i in range(60):
        db.add(AuditLog(
            actor_name="Dr. Meera Krishnan" if i % 3 else "System",
            actor_role="doctor" if i % 3 else "system",
            action=["alert.acknowledge", "patient.update", "model.deploy", "user.login", "simulation.create"][i % 5],
            resource_type=["alert", "patient", "model", "auth", "simulation"][i % 5],
            resource_id=str(alerts[i % len(alerts)].id) if i % 5 == 0 else None,
            details={"seed": True},
            outcome="success",
            created_at=datetime.utcnow() - timedelta(minutes=i * 9),
        ))
    db.add(SimulationRun(
        scenario="cardiac_arrest",
        name="Cardiac Arrest Drill",
        status="completed",
        duration_s=60.0,
        params={"intensity": "high"},
        result={"patient_id": 1, "samples": 60, "alerts_raised": 3},
        started_at=datetime.utcnow() - timedelta(hours=3),
        completed_at=datetime.utcnow() - timedelta(hours=3, minutes=-1),
        created_by=user.id,
    ))
    db.flush()


def seed_database(db: Session, patient_count: int = 120) -> None:
    users = seed_users(db)
    patients = seed_patients(db, users, patient_count)
    devices = seed_devices(db, patients)
    models = seed_models(db, users["researcher"])
    alerts = seed_alerts(db, patients)
    seed_inferences(db, patients, models, hours=6)
    seed_vitals(db, patients[:40], minutes=30)
    seed_integrations(db)
    seed_research(db, users["researcher"])
    seed_ops(db, users["nurse"], alerts)
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="EdgeCare demo seed")
    parser.add_argument("--count", type=int, default=120)
    parser.add_argument("--reset", action="store_true", help="drop & recreate tables first")
    args = parser.parse_args()

    if args.reset:
        from app.db.base import Base
        from app.db.session import _engine

        Base.metadata.drop_all(bind=_engine)
    init_db()
    with SessionLocal() as db:
        from app.models.user import User

        if db.query(User).count() > 0 and not args.reset:
            print("Database already seeded. Use --reset to reseed.")
            return
        seed_database(db, patient_count=args.count)
        print(f"Seeded {args.count} patients + supporting data.")


if __name__ == "__main__":
    main()
