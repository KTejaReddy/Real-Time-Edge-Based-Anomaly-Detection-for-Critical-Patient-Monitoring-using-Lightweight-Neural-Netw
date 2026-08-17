"""Patient helpers: MRN generation."""
import random

from sqlalchemy.orm import Session

from app.models.patient import Patient


def generate_mrn(db: Session) -> str:
    while True:
        mrn = f"EC{random.randint(10_000_000, 99_999_999)}"
        exists = db.query(Patient).filter(Patient.mrn == mrn).first()
        if not exists:
            return mrn
