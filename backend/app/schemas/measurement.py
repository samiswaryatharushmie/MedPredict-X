from datetime import datetime, timezone
from typing import Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Kind = Literal["fasting_glucose", "random_glucose", "hba1c", "weight", "systolic_bp", "diastolic_bp"]
# Input sanity bounds, not clinical reference ranges or diagnostic cutoffs.
BOUNDS = {"fasting_glucose": ("mg/dL", 1, 2000), "random_glucose": ("mg/dL", 1, 2000),
          "hba1c": ("%", 0.1, 30), "weight": ("kg", 0.1, 700),
          "systolic_bp": ("mmHg", 1, 400), "diastolic_bp": ("mmHg", 1, 400)}

class MeasurementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Kind
    value: float = Field(allow_inf_nan=False)
    unit: str
    measured_at: AwareDatetime

    @model_validator(mode="after")
    def validate_measurement(self):
        unit, lower, upper = BOUNDS[self.kind]
        if self.unit != unit or not lower <= self.value <= upper:
            raise ValueError(f"Expected {unit} and a value between {lower} and {upper}")
        if self.measured_at > datetime.now(timezone.utc):
            raise ValueError("Measurement time cannot be in the future")
        return self

class MeasurementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    patient_id: int
    kind: Kind
    value: float
    unit: str
    measured_at: datetime
    created_at: datetime
