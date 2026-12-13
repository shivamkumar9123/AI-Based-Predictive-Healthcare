from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.config import get_settings
from backend.database import Base, get_db
from backend.main import app
from backend.models.db_models import OTPVerification, User
from backend.utils.security import hash_password

TEST_DB_PATH = Path(__file__).resolve().parent / "test_healthcare.db"
SQLALCHEMY_DATABASE_URL = f"sqlite:///{TEST_DB_PATH}"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
settings = get_settings()


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module")
def client():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db

    db = TestingSessionLocal()
    admin = User(
        email="admin_test@medipredict.ai",
        full_name="Admin Test",
        hashed_password=hash_password("AdminPass123!"),
        role="admin",
        is_verified=True,
        is_active=True,
    )
    db.add(admin)
    db.commit()
    db.close()

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _register_and_verify(client, email: str, full_name: str, password: str, role: str = "patient") -> tuple[str, int]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password, "role": role},
    )
    assert reg.status_code == 201, reg.text
    otp_code = reg.json()["dev_otp"]
    assert len(otp_code) == 6
    ver = client.post("/api/v1/auth/verify-otp", json={"email": email, "otp": otp_code})
    assert ver.status_code == 200, ver.text
    return ver.json()["access_token"], ver.json()["user"]["id"]


def test_health_and_cors(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
    assert resp.json()["auth_provider"] == "jwt"

    cors_ok = client.options(
        "/api/v1/auth/login",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert cors_ok.status_code == 200
    assert cors_ok.headers.get("access-control-allow-origin") == "http://localhost:5173"

    cors_bad = client.options(
        "/api/v1/auth/login",
        headers={"Origin": "https://evil.attacker.example", "Access-Control-Request-Method": "POST"},
    )
    assert cors_bad.headers.get("access-control-allow-origin") != "https://evil.attacker.example"


def test_jwt_security_and_sqli_protection(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers=_auth_header("not.a.valid.jwt")).status_code == 401

    expired_payload = {
        "sub": "1",
        "email": "admin_test@medipredict.ai",
        "role": "admin",
        "iat": int((datetime.now(timezone.utc) - timedelta(hours=3)).timestamp()),
        "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
    }
    expired_tok = jwt.encode(expired_payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    exp_resp = client.get("/api/v1/auth/me", headers=_auth_header(expired_tok))
    assert exp_resp.status_code == 401
    assert "expired" in exp_resp.json()["detail"].lower()

    sqli_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin_test@medipredict.ai", "password": "' OR '1'='1"},
    )
    assert sqli_login.status_code == 401


def test_otp_registration_brute_force_expiry_password_reset_and_logout(client):
    # Validation checks
    assert client.post(
        "/api/v1/auth/register",
        json={"email": "weak@test.com", "full_name": "Weak", "password": "passwordonly", "role": "patient"},
    ).status_code == 422
    assert client.post(
        "/api/v1/auth/register",
        json={"email": "hacker@test.com", "full_name": "Admin Escalate", "password": "Password123", "role": "admin"},
    ).status_code == 422

    # Register unverified account
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "otpuser@test.com", "full_name": "OTP User", "password": "Password123!", "role": "patient"},
    )
    assert reg.status_code == 201
    assert reg.json()["requires_verification"] is True

    # Duplicate email conflict
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "OTPUSER@test.com", "full_name": "OTP User 2", "password": "Password123!", "role": "patient"},
    )
    assert dup.status_code == 409

    # Login blocked before OTP verification (403 EMAIL_NOT_VERIFIED)
    blocked_login = client.post(
        "/api/v1/auth/login",
        json={"email": "otpuser@test.com", "password": "Password123!"},
    )
    assert blocked_login.status_code == 403
    assert blocked_login.json()["detail"]["code"] == "EMAIL_NOT_VERIFIED"
    fresh_otp = blocked_login.json()["detail"]["dev_otp"]

    # Wrong OTP attempt tracking (max 5 attempts)
    for attempt_no in range(5):
        bad = client.post("/api/v1/auth/verify-otp", json={"email": "otpuser@test.com", "otp": "000000"})
        assert bad.status_code == 400
    # After 5 failed attempts, OTP is invalidated -> request fails
    exhausted = client.post("/api/v1/auth/verify-otp", json={"email": "otpuser@test.com", "otp": fresh_otp})
    assert exhausted.status_code == 400

    # Resend new OTP and verify successfully
    resend = client.post("/api/v1/auth/resend-otp", json={"email": "otpuser@test.com", "purpose": "email_verification"})
    assert resend.status_code == 200
    new_otp = resend.json()["dev_otp"]

    verified = client.post("/api/v1/auth/verify-otp", json={"email": "otpuser@test.com", "otp": new_otp})
    assert verified.status_code == 200
    tok = verified.json()["access_token"]
    assert verified.json()["user"]["is_verified"] is True
    assert client.get("/api/v1/auth/me", headers=_auth_header(tok)).status_code == 200

    # Logout revokes JWT jti on backend
    assert client.post("/api/v1/auth/logout", headers=_auth_header(tok)).status_code == 200
    assert client.get("/api/v1/auth/me", headers=_auth_header(tok)).status_code == 401

    # Forgot password + Reset password via OTP
    fp = client.post("/api/v1/auth/forgot-password", json={"email": "otpuser@test.com"})
    assert fp.status_code == 200
    reset_otp = fp.json()["dev_otp"]
    rp = client.post(
        "/api/v1/auth/reset-password",
        json={"email": "otpuser@test.com", "otp": reset_otp, "new_password": "NewPassword456!"},
    )
    assert rp.status_code == 200

    # Login with new password succeeds; old password fails
    assert client.post("/api/v1/auth/login", json={"email": "otpuser@test.com", "password": "Password123!"}).status_code == 401
    new_login = client.post("/api/v1/auth/login", json={"email": "otpuser@test.com", "password": "NewPassword456!"})
    assert new_login.status_code == 200


def test_auth_rbac_predictions_reports_assistant_and_persistence(client):
    p1_token, p1_id = _register_and_verify(client, "p1@test.com", "Patient One", "Password123!", "patient")
    p2_token, _ = _register_and_verify(client, "p2@test.com", "Patient Two", "Password123!", "patient")
    doc_token, doc_id = _register_and_verify(client, "doc@test.com", "Doctor Test", "Password123!", "doctor")

    prof_upd = client.put(
        "/api/v1/patients/profile",
        headers=_auth_header(p1_token),
        json={"age": 48, "gender": "Female", "blood_group": "A+", "height_cm": 165, "weight_kg": 70},
    )
    assert prof_upd.status_code == 200

    pred_d = client.post(
        "/api/v1/diabetes/predict",
        headers=_auth_header(p1_token),
        json={"glucose": 172, "blood_pressure": 86, "bmi": 34.5, "age": 52, "insulin": 195, "diabetes_pedigree_function": 0.72},
    )
    assert pred_d.status_code == 200
    pred_id = pred_d.json()["id"]
    assert len(pred_d.json()["shap_explanation"]["contributions"]) == 6
    assert len(pred_d.json()["lime_explanation"]["contributions"]) == 6

    pred_h = client.post(
        "/api/v1/heart-disease/predict",
        headers=_auth_header(p1_token),
        json={"age": 60, "gender": 1, "cholesterol": 265, "resting_bp": 144, "max_heart_rate": 124, "chest_pain_type": 3, "fasting_blood_sugar": 1},
    )
    assert pred_h.status_code == 200

    pred_k = client.post(
        "/api/v1/kidney-disease/predict",
        headers=_auth_header(p1_token),
        json={"blood_pressure": 88, "blood_glucose": 190, "serum_creatinine": 2.9, "blood_urea": 75, "hemoglobin": 10.1, "albumin": 3},
    )
    assert pred_k.status_code == 200

    assert client.get(f"/api/v1/predictions/{pred_id}", headers=_auth_header(p2_token)).status_code == 403
    assert client.get(f"/api/v1/predictions/{pred_id}", headers=_auth_header(doc_token)).status_code == 403

    grant = client.post(
        "/api/v1/patients/authorizations",
        headers=_auth_header(p1_token),
        json={"doctor_id": doc_id, "is_authorized": True, "notes": "Cardiology consult"},
    )
    assert grant.status_code == 200
    assert client.get(f"/api/v1/predictions/{pred_id}", headers=_auth_header(doc_token)).status_code == 200

    pdf_resp = client.get(f"/api/v1/reports/{pred_id}/pdf", headers=_auth_header(p1_token))
    assert pdf_resp.status_code == 200 and pdf_resp.content.startswith(b"%PDF")

    a_diag = client.post(
        "/api/v1/assistant/chat",
        headers=_auth_header(p1_token),
        json={"message": "Do I have diabetes?"},
    )
    assert a_diag.status_code == 200 and "cannot diagnose" in a_diag.json()["reply"].lower()

    assert client.get("/api/v1/patients/admin/users", headers=_auth_header(p1_token)).status_code == 403
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin_test@medipredict.ai", "password": "AdminPass123!"},
    )
    admin_token = admin_login.json()["access_token"]
    assert client.get("/api/v1/patients/admin/users", headers=_auth_header(admin_token)).status_code == 200
    assert client.patch(
        f"/api/v1/patients/admin/users/{p1_id}/role",
        headers=_auth_header(admin_token),
        json={"role": "doctor"},
    ).status_code == 200

    fresh_db = TestingSessionLocal()
    persisted = fresh_db.query(User).filter(User.id == p1_id).first()
    assert persisted is not None and persisted.role == "doctor" and len(persisted.predictions) == 3
    fresh_db.close()
