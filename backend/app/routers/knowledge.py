from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from app.core.security import CurrentUser
from app.services import knowledge_service as service

router = APIRouter(prefix='/knowledge', tags=['Educational knowledge library'])

class Question(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=240)

@router.get('/topics')
def topics(user: CurrentUser):
    return {'version': service.VERSION, 'topics': service.catalog()}

@router.post('/ask')
def ask(data: Question, user: CurrentUser):
    return service.retrieve(data.question)
