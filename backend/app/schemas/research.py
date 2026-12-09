from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator

Domain = Literal['glycemic', 'hypertension', 'renal', 'cardiovascular']
Mode = Literal['basic', 'lifestyle', 'metabolic']
BASIC = ('age', 'sex_code', 'bmi', 'waist_cm')
LIFESTYLE = BASIC + ('smoking_code', 'sitting_minutes', 'sleep_hours')
FEATURES = {'basic': BASIC, 'lifestyle': LIFESTYLE, 'metabolic': LIFESTYLE + ('systolic', 'diastolic', 'total_cholesterol', 'hdl_cholesterol')}

DOMAIN_FEATURES = {
    'glycemic': FEATURES,
    'hypertension': {**FEATURES, 'metabolic': LIFESTYLE + ('total_cholesterol', 'hdl_cholesterol', 'hba1c')},
    'renal': {**FEATURES, 'metabolic': LIFESTYLE + ('systolic', 'diastolic', 'hba1c', 'total_cholesterol', 'hdl_cholesterol')},
    'cardiovascular': {**FEATURES, 'metabolic': LIFESTYLE + ('systolic', 'diastolic', 'hba1c', 'total_cholesterol', 'hdl_cholesterol')},
}
DOMAIN_INFO = {
    'glycemic': ('Glycemic intelligence', 'Single measured HbA1c >=6.5% in selected adults aged 20+ without reported diabetes (includes borderline).'),
    'hypertension': ('Blood pressure intelligence', 'Mean measured SBP >=130 or DBP >=80 mmHg in selected adults aged 20+ without reported hypertension.'),
    'renal': ('Renal intelligence', 'Single-visit eGFR <60 mL/min/1.73 m² or uACR >=30 mg/g in selected adults aged 20+ without reported weak/failing kidneys; not confirmed CKD.'),
    'cardiovascular': ('Cardiovascular intelligence', 'Reported history of heart failure, coronary heart disease, angina, heart attack or stroke in selected adults aged 20+.'),
}

class ResearchRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    domain: Domain = 'glycemic'
    mode: Mode
    fictional_data: Literal[True]
    features: dict[str, FiniteFloat] = Field(max_length=12)

    @model_validator(mode='after')
    def check_features(self):
        f = self.features
        if set(f) != set(DOMAIN_FEATURES[self.domain][self.mode]):
            raise ValueError('Supply exactly the listed features for this mode')
        if f['age'] < 20 or f['age'] != int(f['age']) or f['sex_code'] not in (1, 2):
            raise ValueError('Age must be a whole number at least 20; sex_code must be 1 or 2')
        if 'smoking_code' in f and f['smoking_code'] not in (0, 1, 2):
            raise ValueError('smoking_code must be 0, 1 or 2')
        if ('systolic' in f and f['systolic'] <= f['diastolic']) or ('hdl_cholesterol' in f and f['hdl_cholesterol'] > f['total_cholesterol']):
            raise ValueError('Invalid blood pressure or cholesterol pair')
        return self

class ResearchResult(BaseModel):
    target: str
    model: str
    baseline_probability: FiniteFloat = Field(ge=0, le=1)
    probability: FiniteFloat = Field(ge=0, le=1)
    contributions: dict[str, FiniteFloat]
    additivity_error: FiniteFloat
    warning: str
    artifact_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    versions: dict[str, str]

class ResearchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    domain: Domain = 'glycemic'
    mode: Mode
    artifact_sha256: str
    features: dict[str, float]
    result: ResearchResult
    created_at: datetime

SCENARIO_FIELDS = {'bmi', 'waist_cm', 'sitting_minutes', 'sleep_hours', 'systolic', 'diastolic', 'total_cholesterol', 'hdl_cholesterol', 'hba1c'}

class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    baseline: ResearchRequest
    feature: str
    alternative_value: FiniteFloat

    @model_validator(mode='after')
    def check_alternative(self):
        if self.feature not in SCENARIO_FIELDS or self.feature not in self.baseline.features:
            raise ValueError('Select an available numeric scenario feature')
        if self.alternative_value == self.baseline.features[self.feature]:
            raise ValueError('Alternative must differ from baseline')
        self.alternative()
        return self

    def alternative(self):
        return ResearchRequest(domain=self.baseline.domain, mode=self.baseline.mode, fictional_data=True,
                               features={**self.baseline.features, self.feature: self.alternative_value})

class ScenarioResponse(BaseModel):
    domain: Domain = 'glycemic'
    mode: Mode
    feature: str
    baseline_value: FiniteFloat
    alternative_value: FiniteFloat
    baseline_probability: FiniteFloat = Field(ge=0, le=1)
    alternative_probability: FiniteFloat = Field(ge=0, le=1)
    delta: FiniteFloat
    model: str
    target: str
    artifact_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    elapsed_ms: FiniteFloat = Field(ge=0)
    warning: str
