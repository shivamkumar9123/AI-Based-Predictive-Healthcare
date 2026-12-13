# MediPredict AI — Authentication & Registration Fix Report

**Date**: 2026-12-13  
**Project Directory**: `/Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system`  
**Status**: **PASS** — Registration, login, JWT authentication, RBAC, and SQLite/DB persistence verified end-to-end across automated tests and live browser UI (`http://127.0.0.1:5173` -> `http://127.0.0.1:8010`).

---

## 1. Root Cause of Registration Failure

1. **Backend Port Conflict (`8000`)**: Port `8000` on `127.0.0.1` was already occupied by an unrelated process (`PID 52242`: `/Users/shivamkumar/paypal-ai-assistant/venv/bin/python venv/bin/uvicorn`). Consequently, MediPredict AI's FastAPI backend failed to bind to port `8000` (`[Errno 48] error while attempting to bind on address ('127.0.0.1', 8000): address already in use`).
2. **Vite Proxy Misrouting & Generic Error Masking**: `frontend/vite.config.js` proxied `/api` requests to `http://localhost:8000`, so `POST /api/v1/auth/register` from the React app hit the unrelated `paypal-ai-assistant` server instead of MediPredict AI. Because that server returned a non-MediPredict `404`/`405` response without a FastAPI string `detail`, `RegisterPage.jsx` fell back to the generic `"Registration failed"` message.
3. **Secondary Validation / Error-Handling Gaps Identified & Fixed**:
   - FastAPI `422` validation errors return `detail` as an array of objects, which `RegisterPage.jsx` and `LoginPage.jsx` previously did not format safely.
   - `api.js` cleared `localStorage` and triggered unauthorized logout on any `401` outside `/login` without checking whether the request was a public auth endpoint (`/auth/login`, `/auth/register`) or carried an Authorization token.
   - `backend/routes/auth.py` lacked explicit `IntegrityError` and `SQLAlchemyError` transaction rollback handling, and `auth_schemas.py` did not enforce letter+digit password complexity on the backend.

---

## 2. Backend Port Issue Resolution

- Inspected port owners via `lsof` and `ps` without terminating the unrelated `paypal-ai-assistant` service on port `8000`.
- Reconfigured the MediPredict AI backend to run on port **`8010`** (`http://127.0.0.1:8010`).
- Updated `frontend/vite.config.js` to proxy `/api` and `/eda-plots` to `process.env.VITE_BACKEND_URL || 'http://127.0.0.1:8010'`.
- Verified live backend endpoints directly and through the Vite proxy:
  - `GET http://127.0.0.1:8010/health` -> `200 OK`
  - `GET http://127.0.0.1:8010/docs` -> `200 OK` (Swagger UI)
  - Vite (`http://127.0.0.1:5173/api/v1/...`) -> successfully proxied to FastAPI on `8010`.

---

## 3. Files Modified

- [`frontend/vite.config.js`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/frontend/vite.config.js) — Switched default proxy target to `process.env.VITE_BACKEND_URL || 'http://127.0.0.1:8010'`.
- [`frontend/src/services/api.js`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/frontend/src/services/api.js) — Added `extractApiError()` for network/proxy/422-array/503/409/401 messages and scoped 401 session-expiration handling to authenticated non-auth requests.
- [`frontend/src/context/AuthContext.jsx`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/frontend/src/context/AuthContext.jsx) — Only clear stored session on `/auth/me` `401` responses (not transient network/503 failures).
- [`frontend/src/pages/RegisterPage.jsx`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/frontend/src/pages/RegisterPage.jsx) — Added client-side checks for missing fields, name length, email format, password strength (letter + number, min 8 chars), password match, and `extractApiError()` reporting.
- [`frontend/src/pages/LoginPage.jsx`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/frontend/src/pages/LoginPage.jsx) — Replaced raw error fallback with `extractApiError()`.
- [`backend/routes/auth.py`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/backend/routes/auth.py) — Atomic `db.flush()` + `db.commit()` for user + `PatientProfile`, plus explicit `IntegrityError` (`409`) and `SQLAlchemyError` (`503`) handling.
- [`backend/schemas/auth_schemas.py`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/backend/schemas/auth_schemas.py) — Added Pydantic validators for non-empty `full_name` and letter+digit `password` complexity while restricting self-registration `role` to `patient | doctor`.
- [`backend/config.py`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/backend/config.py), [`.env.example`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/.env.example), [`README.md`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/README.md) — Added `5174` CORS origin and documented port `8010` + `VITE_BACKEND_URL`.
- [`backend/tests/test_api_and_ml.py`](file:///Users/shivamkumar/.gemini/antigravity/scratch/predictive-healthcare-system/backend/tests/test_api_and_ml.py) — Added `test_registration_validation_and_role_escalation`.

---

## 4. Database Issues & Verification

- **Issue Observed & Hardened**: Previously `register_user` executed two separate `db.commit()` calls (`User` then `PatientProfile`), creating a partial-commit window if `PatientProfile` insertion failed; refactored to `db.flush()` + single atomic `db.commit()` with rollback on `IntegrityError`/`SQLAlchemyError`.
- **Direct DB Verification** (`backend/predictive_healthcare.db`):
  - Registered `db_persist_1797137213@test.com` via `POST /api/v1/auth/register` (`201 Created`, `id=4`).
  - Verified row directly in SQLite (`users` row `4`, `role='patient'`, salted `$2b$` bcrypt hash) and matching `patient_profiles` row (`profile_id=2, user_id=4`).
  - Restarted the `uvicorn` backend process (`task-347`) and confirmed `db_persist_1797137213@test.com` still existed and logged in (`200 OK`) via the Vite proxy after restart.

---

## 5. Registration Test Results

| Test Case | Environment | Actual Result | Status |
| :--- | :--- | :--- | :---: |
| Weak password (`password`) | Live Browser (`http://127.0.0.1:5173/register`) & `pytest` | UI displayed `"Weak password: use at least 8 characters including both a letter and a number."`; API returned `422` | **PASS** |
| Password mismatch | Live Browser | UI displayed `"Passwords do not match."` | **PASS** |
| Invalid email (`not-an-email`) | `pytest` | API returned `422` | **PASS** |
| Role escalation (`role="admin"`) | `pytest` | API rejected with `422` | **PASS** |
| Duplicate email (`patient@medipredict.ai`, `DUPCHECK@test.com`) | Live Browser, HTTPX, & `pytest` | Returned `409 Conflict` (`"An account with this email already exists"`) displayed in UI alert + toast | **PASS** |
| Valid registration (`Live Browser Patient`) | Live Browser (`http://127.0.0.1:5173/register`) | `POST /api/v1/auth/register` returned `201`, toast `"Account created successfully!"`, redirected to `/dashboard` | **PASS** |

---

## 6. Login Test Results

| Test Case | Environment | Actual Result | Status |
| :--- | :--- | :--- | :---: |
| Wrong password (`WrongPassword`) | Live Browser (`/login`) & `pytest` | `401 Unauthorized`; UI displayed `"Invalid email or password"` without clearing unrelated state or crashing | **PASS** |
| Newly registered patient login (`live_browser_auth_check@test.com`) | Live Browser (`/login`) | `200 OK`, welcome toast shown, redirected to `/dashboard` with persisted prediction | **PASS** |
| Post-restart patient login (`db_persist_1797137213@test.com`) | Vite Proxy (`:5173` -> `:8010`) | `200 OK`, `/auth/me` returned `200 OK` | **PASS** |
| Logout & protected route guard | Live Browser (`/dashboard` logged out) | Redirected cleanly to `/login` | **PASS** |

---

## 7. JWT Test Results

| Test Case | Environment | Actual Result | Status |
| :--- | :--- | :--- | :---: |
| Valid HS256 JWT issuance & `Authorization: Bearer` header | `pytest`, HTTPX, Live Browser | `200 OK` on `/auth/me` and protected prediction routes | **PASS** |
| Missing JWT | `pytest` | `401 Unauthorized` (`"Authentication required"`) | **PASS** |
| Invalid / tampered JWT | `pytest` | `401 Unauthorized` (`"Invalid authentication token"`) | **PASS** |
| Expired JWT | `pytest` | `401 Unauthorized` (`"Session token has expired"`) | **PASS** |
| Deactivated user JWT revocation | `pytest` | `401 Unauthorized` (`"User account not active"`) immediately after admin deactivation | **PASS** |

---

## 8. RBAC Test Results

| Role & Scenario | Environment | Actual Result | Status |
| :--- | :--- | :--- | :---: |
| **Patient**: Dashboard, Diabetes ML prediction (`92.6% High Risk`), SHAP chart, blocked from `/admin/*` & `/patients/authorized-patients` | Live Browser & Vite Proxy HTTPX | Dashboard & ML prediction succeeded (`200`); admin/doctor endpoints returned `403` | **PASS** |
| **Doctor**: Login (`doctor@medipredict.ai`), `/doctor` portal, views authorized `Alex Rivera`, blocked (`403`) from unauthorized patients & `/admin/users` | Live Browser, Vite Proxy HTTPX, & `pytest` | Authorized patient loaded; unauthorized patient (`id=4`) & admin endpoints returned `403` | **PASS** |
| **Admin**: Login (`admin@medipredict.ai`), `/admin` console, Registered Accounts (`5`) & Audit Logs loaded | Live Browser, Vite Proxy HTTPX, & `pytest` | `200 OK` with live DB accounts and audit trail | **PASS** |

---

## 9. Automated Tooling & Remaining Issues

- **Automated Backend Suite (`pytest -v`)**: **4 passed** (`test_health_and_cors`, `test_jwt_security_and_sqli_protection`, `test_registration_validation_and_role_escalation`, `test_auth_rbac_predictions_reports_assistant_and_persistence` in `22.94s`).
- **Frontend Production Build (`npm run build`)**: **PASS** (`2071` modules transformed in `2.42s`).
- **Remaining Issues**:
  - Port `8000` on this host remains occupied by an unrelated `paypal-ai-assistant` service (`PID 52242`), so MediPredict AI is configured to run on port **`8010`** locally (`VITE_BACKEND_URL=http://127.0.0.1:8010`).
