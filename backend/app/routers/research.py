from typing import Annotated
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select
from app.core.security import ResearchUser, DatabaseSession
from app.models.research import ResearchRun
from app.schemas.research import DOMAIN_FEATURES, DOMAIN_INFO, Domain, ResearchRequest, ResearchResponse, ScenarioRequest, ScenarioResponse
from app.services import research_service

router = APIRouter(prefix='/research', tags=['Experimental research — fictional data only'])

@router.get('/models')
def models(admin: ResearchUser, domain: Domain = 'glycemic'):
    return {'purpose': DOMAIN_INFO[domain][1] + ' Not diagnosis or future risk', 'domain': domain, 'domains': DOMAIN_INFO,
            'modes': DOMAIN_FEATURES[domain], 'codes': {'sex_code': {'1': 'Male', '2': 'Female'}, 'smoking_code': {'0': 'Fewer than 100 lifetime cigarettes', '1': 'Former established smoker', '2': 'Current established smoker'}},
            'units': {'waist_cm': 'cm', 'bmi': 'kg/m²', 'sitting_minutes': 'minutes/day', 'sleep_hours': 'hours/night', 'systolic': 'mmHg', 'diastolic': 'mmHg', 'total_cholesterol': 'mg/dL', 'hdl_cholesterol': 'mg/dL', 'hba1c': '%'},
            'validation': 'Exploratory US survey evaluation; low precision; no clinical or Sri Lankan validation',
            'fictional_data_only': True}

@router.post('/runs', response_model=ResearchResponse, status_code=201)
def create_run(data: ResearchRequest, db: DatabaseSession, admin: ResearchUser):
    result = research_service.run_research(data)
    run = ResearchRun(user_id=admin.id, domain=data.domain, mode=data.mode, artifact_sha256=result.artifact_sha256,
                      features=data.features, result=result.model_dump())
    db.add(run)
    db.commit()
    db.refresh(run)
    return run

@router.get('/runs', response_model=list[ResearchResponse])
def list_runs(db: DatabaseSession, admin: ResearchUser, offset: Annotated[int, Query(ge=0)] = 0, limit: Annotated[int, Query(ge=1, le=100)] = 25):
    return list(db.scalars(select(ResearchRun).where(ResearchRun.user_id == admin.id).order_by(ResearchRun.id.desc()).offset(offset).limit(limit)))

@router.get('/runs/{run_id}', response_model=ResearchResponse)
def read_run(run_id: int, db: DatabaseSession, admin: ResearchUser):
    run = db.scalar(select(ResearchRun).where(ResearchRun.id == run_id, ResearchRun.user_id == admin.id))
    if run is None:
        raise HTTPException(404, 'Research run not found')
    return run


@router.post('/scenarios', response_model=ScenarioResponse)
def compare_scenario(data: ScenarioRequest, admin: ResearchUser):
    # No write to the patient or research history tables.
    return research_service.run_scenario(data)

@router.get('/analytics/{domain}')
def analytics(domain: Domain, admin: ResearchUser):
    return research_service.analytics(domain)
