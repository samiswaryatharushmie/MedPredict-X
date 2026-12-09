from typing import Annotated
from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.security import AdminUser, CurrentUser, DatabaseSession, check_patient_access
from app.models.account import User
from app.models.measurement import Measurement
from app.models.patient import Patient
from app.schemas.patient import PatientCreate, PatientResponse
from app.services.patient_service import PatientConflict, create_patient, get_all_patients, update_patient

router = APIRouter(prefix="/patients", tags=["Patients"])

def find_patient(db, patient_id: int) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(404, "Patient not found")
    return patient

@router.post("", response_model=PatientResponse, status_code=201)
def register_patient(data: PatientCreate, db: DatabaseSession, admin: AdminUser):
    try:
        return create_patient(db, data)
    except PatientConflict as error:
        raise HTTPException(409, str(error)) from error

@router.get("", response_model=list[PatientResponse])
def list_patients(db: DatabaseSession, admin: AdminUser,
                  offset: Annotated[int, Query(ge=0)] = 0,
                  limit: Annotated[int, Query(ge=1, le=100)] = 50):
    return get_all_patients(db, offset, limit)

@router.get("/{patient_id}", response_model=PatientResponse)
def read_patient(patient_id: int, db: DatabaseSession, user: CurrentUser):
    check_patient_access(user, patient_id)
    return find_patient(db, patient_id)

@router.put("/{patient_id}", response_model=PatientResponse)
def replace_patient(patient_id: int, data: PatientCreate, db: DatabaseSession, admin: AdminUser):
    patient = find_patient(db, patient_id)
    try:
        return update_patient(db, patient, data)
    except PatientConflict as error:
        raise HTTPException(409, str(error)) from error

@router.delete("/{patient_id}", status_code=204)
def delete_patient(patient_id: int, db: DatabaseSession, admin: AdminUser):
    patient = find_patient(db, patient_id)
    if db.scalar(select(User.id).where(User.patient_id == patient_id)) is not None or db.scalar(select(Measurement.id).where(Measurement.patient_id == patient_id).limit(1)) is not None:
        raise HTTPException(409, "Patient has linked accounts or measurements; deletion is blocked")
    db.delete(patient)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Patient has linked records; deletion is blocked") from error
    return Response(status_code=204)
