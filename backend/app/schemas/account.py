from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

class Login(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: SecretStr = Field(min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.lower()

class AccountCreate(Login):
    password: SecretStr = Field(min_length=12, max_length=128)
    patient_id: int = Field(gt=0)

class ResearcherCreate(Login):
    password: SecretStr = Field(min_length=12, max_length=128)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: Literal["admin", "patient", "researcher"]
    patient_id: int | None

class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserResponse
