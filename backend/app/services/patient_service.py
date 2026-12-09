from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.patient import Patient
from app.schemas.patient import PatientCreate

class PatientConflict(Exception):
    pass

def commit_patient(database: Session, patient: Patient) -> Patient:
    try:
        database.commit()
    except IntegrityError as error:
        database.rollback()
        # PostgreSQL unique violation; SQLite branch supports local test runs.
        if getattr(error.orig, "sqlstate", None) == "23505" or getattr(error.orig, "sqlite_errorname", None) == "SQLITE_CONSTRAINT_UNIQUE":
            raise PatientConflict("A patient with this email or phone number already exists") from error
        raise
    database.refresh(patient)
    return patient

def create_patient(database: Session, patient_data: PatientCreate) -> Patient:
    patient = Patient(**patient_data.model_dump())
    database.add(patient)
    return commit_patient(database, patient)

def get_all_patients(database: Session, offset: int = 0, limit: int = 50) -> list[Patient]:
    return list(database.scalars(select(Patient).order_by(Patient.id.desc()).offset(offset).limit(limit)))

def update_patient(database: Session, patient: Patient, data: PatientCreate) -> Patient:
    for name, value in data.model_dump().items():
        setattr(patient, name, value)
    return commit_patient(database, patient)
