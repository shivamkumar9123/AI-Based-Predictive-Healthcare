from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class PatientProfileUpdate(BaseModel):
    age: Optional[int] = Field(None, ge=1, le=120)
    gender: Optional[str] = Field(None, max_length=32)
    phone: Optional[str] = Field(None, max_length=64)
    blood_group: Optional[str] = Field(None, max_length=16)
    height_cm: Optional[float] = Field(None, ge=40, le=260)
    weight_kg: Optional[float] = Field(None, ge=10, le=350)
    allergies: Optional[str] = Field(None, max_length=1000)
    medical_history_notes: Optional[str] = Field(None, max_length=3000)


class PatientProfileResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: str
    age: Optional[int] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    blood_group: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    allergies: Optional[str] = None
    medical_history_notes: Optional[str] = None
    updated_at: datetime


class AuthorizationCreate(BaseModel):
    doctor_id: int
    patient_user_id: Optional[int] = None
    is_authorized: bool = True
    notes: Optional[str] = Field(None, max_length=255)


class AuthorizationResponse(BaseModel):
    id: int
    doctor_id: int
    doctor_name: str
    doctor_email: str
    patient_user_id: int
    patient_name: str
    patient_email: str
    is_authorized: bool
    notes: Optional[str] = None
    created_at: datetime
