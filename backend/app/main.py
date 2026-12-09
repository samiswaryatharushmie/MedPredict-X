from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import settings
from app.database.db import engine
from app.routers import auth, measurement, patient, research, knowledge

app = FastAPI(title=f"{settings.APP_NAME} API", version=settings.APP_VERSION,
              description="Local research prototype. Use fictional data only; not a medical diagnostic system.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],
                   allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])

@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Do not echo submitted passwords or sensitive measurement data.
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]})

@app.middleware("http")
async def no_cache(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response

@app.get("/")
def root():
    return {"message": "Welcome to MedPredict X API", "mode": "research prototype"}

@app.get("/health")
@app.get("/api/health", include_in_schema=False)
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable") from None
    return {"status": "Database Connected Successfully"}

app.include_router(auth.router)
app.include_router(patient.router)
app.include_router(measurement.router)

app.include_router(research.router)

app.include_router(knowledge.router)
