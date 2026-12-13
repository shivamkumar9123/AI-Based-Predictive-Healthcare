from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import get_settings
from backend.database import Base, SessionLocal, engine, ensure_schema_columns
from backend.models.db_models import DoctorPatientAuthorization, PatientProfile, User
from backend.routes import (
    assistant,
    auth,
    diabetes,
    heart_disease,
    kidney_disease,
    patients,
    predictions,
    reports,
)
from backend.utils.security import hash_password

settings = get_settings()


def _seed_initial_accounts():
    """Creates starter demo accounts with hashed passwords if DB is empty."""
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            return
        admin = User(
            email="admin@medipredict.ai",
            full_name="Dr. Elena Vance (System Admin)",
            hashed_password=hash_password("Admin@12345"),
            role="admin",
            is_verified=True,
            is_active=True,
        )
        doctor = User(
            email="doctor@medipredict.ai",
            full_name="Dr. Marcus Chen, MD",
            hashed_password=hash_password("Doctor@12345"),
            role="doctor",
            is_verified=True,
            is_active=True,
        )
        patient = User(
            email="patient@medipredict.ai",
            full_name="Alex Rivera",
            hashed_password=hash_password("Patient@12345"),
            role="patient",
            is_verified=True,
            is_active=True,
        )
        db.add_all([admin, doctor, patient])
        db.commit()
        db.refresh(doctor)
        db.refresh(patient)

        profile = PatientProfile(
            user_id=patient.id,
            age=44,
            gender="Male",
            blood_group="O+",
            height_cm=176.0,
            weight_kg=82.0,
            allergies="None reported",
            medical_history_notes="Annual preventive screening baseline.",
        )
        auth_link = DoctorPatientAuthorization(
            doctor_id=doctor.id,
            patient_user_id=patient.id,
            is_authorized=True,
            granted_by_user_id=patient.id,
            notes="Initial primary care authorization",
        )
        db.add_all([profile, auth_link])
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_schema_columns(engine)
    _seed_initial_accounts()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Production-style AI-Based Predictive Healthcare System with FastAPI JWT Auth & RBAC, "
        "real ML models (Diabetes, Heart Disease, Chronic Kidney Disease), SHAP & LIME Explainability, "
        "PDF reports, and AI Healthcare Assistant."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

settings.EDA_PLOTS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/eda-plots", StaticFiles(directory=str(settings.EDA_PLOTS_DIR)), name="eda-plots")

prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(patients.router, prefix=prefix)
app.include_router(diabetes.router, prefix=prefix)
app.include_router(heart_disease.router, prefix=prefix)
app.include_router(kidney_disease.router, prefix=prefix)
app.include_router(predictions.router, prefix=prefix)
app.include_router(reports.router, prefix=prefix)
app.include_router(assistant.router, prefix=prefix)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": settings.APP_NAME, "auth_provider": "jwt"}
