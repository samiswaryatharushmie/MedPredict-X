from typing import Annotated
from fastapi import APIRouter, Query
from sqlalchemy import select
from app.core.security import CurrentUser, DatabaseSession, check_patient_access
from app.models.measurement import Measurement
from app.routers.patient import find_patient
from app.schemas.measurement import Kind, MeasurementCreate, MeasurementResponse

router = APIRouter(prefix="/patients/{patient_id}/measurements", tags=["Measurements"])

@router.post("", response_model=MeasurementResponse, status_code=201)
def add_measurement(patient_id: int, data: MeasurementCreate, db: DatabaseSession, user: CurrentUser):
    check_patient_access(user, patient_id)
    find_patient(db, patient_id)
    record = Measurement(patient_id=patient_id, **data.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@router.get("", response_model=list[MeasurementResponse])
def list_measurements(patient_id: int, db: DatabaseSession, user: CurrentUser,
                      kind: Kind | None = None, offset: Annotated[int, Query(ge=0)] = 0,
                      limit: Annotated[int, Query(ge=1, le=100)] = 50):
    check_patient_access(user, patient_id)
    find_patient(db, patient_id)
    query = select(Measurement).where(Measurement.patient_id == patient_id)
    if kind is not None:
        query = query.where(Measurement.kind == kind)
    return list(db.scalars(query.order_by(Measurement.measured_at.desc(), Measurement.id.desc()).offset(offset).limit(limit)))
