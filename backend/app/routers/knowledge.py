from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from app.core.security import CurrentUser, ResearchUser
from typing import Literal
from app.services import research_assistant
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

class ResearchQuestion(Question):
    mode: Literal["fast", "deep"] = "fast"
    fictional_only: Literal[True]

@router.get('/research/questions')
def research_questions(user: ResearchUser):
    return {'version': research_assistant.VERSION, 'questions': research_assistant.supported_questions()}

@router.post('/research/ask')
def research_ask(data: ResearchQuestion, user: ResearchUser):
    return research_assistant.ask(data.question, data.mode)

# Document requests are deliberately stateless and bounded before JSON parsing.
from fastapi import Request, HTTPException
from starlette.concurrency import run_in_threadpool
from pydantic import ValidationError
from app.services import document_assistant as documents

class DocumentQuestion(ResearchQuestion):
    file_type: Literal['pdf', 'txt']
    file_base64: str = Field(min_length=1, max_length=2796204)
    generate_answer: bool = False

@router.post('/documents/ask')
async def document_ask(request: Request, user: ResearchUser):
    body = bytearray()
    async for part in request.stream():
        if len(body) + len(part) > documents.MAX_BODY:
            raise HTTPException(413, 'Document request exceeds 3 MiB.')
        body.extend(part)
    try:
        data = DocumentQuestion.model_validate_json(bytes(body))
    except ValidationError:
        raise HTTPException(422, 'Invalid document request.') from None
    try:
        return await run_in_threadpool(documents.ask, data.file_base64, data.file_type, data.question, data.mode, data.generate_answer)
    except documents.DocumentError as exc:
        raise HTTPException(422, str(exc)) from None
