from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class DiabetesInput(BaseModel):
    glucose: float = Field(..., ge=30, le=500, description="Plasma glucose (mg/dL)")
    blood_pressure: float = Field(..., ge=20, le=200, description="Diastolic blood pressure (mm Hg)")
    bmi: float = Field(..., ge=10, le=80, description="Body Mass Index (kg/m²)")
    age: int = Field(..., ge=18, le=115, description="Age in years")
    insulin: float = Field(..., ge=1, le=1000, description="2-Hr serum insulin (µU/mL)")
    diabetes_pedigree_function: float = Field(..., ge=0.01, le=3.5, description="Diabetes pedigree function")
    patient_user_id: Optional[int] = Field(None, description="Optional target patient ID for authorized doctors/admins")


class HeartDiseaseInput(BaseModel):
    age: int = Field(..., ge=18, le=115, description="Age in years")
    gender: Literal[0, 1] = Field(..., description="Biological sex (1=Male, 0=Female)")
    cholesterol: float = Field(..., ge=60, le=700, description="Serum cholesterol (mg/dL)")
    resting_bp: float = Field(..., ge=60, le=250, description="Resting blood pressure (mm Hg)")
    max_heart_rate: float = Field(..., ge=40, le=230, description="Maximum heart rate achieved (bpm)")
    chest_pain_type: Literal[0, 1, 2, 3] = Field(
        ...,
        description="Chest pain type (0=Typical Angina, 1=Atypical Angina, 2=Non-anginal, 3=Asymptomatic)",
    )
    fasting_blood_sugar: Literal[0, 1] = Field(..., description="Fasting blood sugar > 120 mg/dL (1=Yes, 0=No)")
    patient_user_id: Optional[int] = None


class KidneyDiseaseInput(BaseModel):
    blood_pressure: float = Field(..., ge=30, le=220, description="Blood pressure (mm Hg)")
    blood_glucose: float = Field(..., ge=30, le=600, description="Random blood glucose (mg/dL)")
    serum_creatinine: float = Field(..., ge=0.1, le=30.0, description="Serum creatinine (mg/dL)")
    blood_urea: float = Field(..., ge=2, le=500, description="Blood urea (mg/dL)")
    hemoglobin: float = Field(..., ge=2.0, le=22.0, description="Hemoglobin (g/dL)")
    albumin: Literal[0, 1, 2, 3, 4, 5] = Field(..., description="Urine albumin level (0–5)")
    patient_user_id: Optional[int] = None


class FullHealthAssessmentInput(BaseModel):
    diabetes: DiabetesInput
    heart_disease: HeartDiseaseInput
    kidney_disease: KidneyDiseaseInput
    patient_user_id: Optional[int] = None


class FeatureContribution(BaseModel):
    feature: str
    label: str
    value: float
    unit: str
    normal_range: str
    contribution: float
    direction: Literal["increases_risk", "decreases_risk", "neutral"]


class ExplainabilityPayload(BaseModel):
    method: str
    base_value: float
    prediction_probability: float
    summary: str
    disclaimer: str
    contributions: List[FeatureContribution]


class PredictionResponse(BaseModel):
    id: int
    patient_user_id: int
    patient_name: Optional[str] = None
    disease_type: str
    model_name: str
    input_parameters: Dict[str, Any]
    risk_probability: float
    risk_percentage: float
    risk_level: Literal["Low", "Moderate", "High"]
    prediction_label: int
    disclaimer: str
    shap_explanation: ExplainabilityPayload
    lime_explanation: ExplainabilityPayload
    recommendations: List[str]
    created_at: datetime


class AssistantMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    prediction_id: Optional[int] = None
    conversation_history: Optional[List[Dict[str, str]]] = None


class AssistantMessageResponse(BaseModel):
    reply: str
    referenced_prediction_id: Optional[int] = None
    suggested_questions: List[str]
    disclaimer: str
