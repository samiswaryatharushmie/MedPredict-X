# MedPredict X — Backend update 01

**Scope:** local, synthetic-data research prototype. Not a medical diagnostic tool or production-ready healthcare service.

## Install on Windows

1. Stop Uvicorn and make a backup of your original MedPredict-X folder (keep it private). If the PostgreSQL database contains anything important, back it up using pgAdmin as well. Do not upload the backup.
2. Extract this ZIP into a temporary directory. Copy its contents (`backend`, `main.py`, `.gitignore`, this guide) into the existing `MedPredict-X` root. Accept folder merges and file replacements. Do NOT delete or replace your entire backend directory. Your existing `backend/.env`, `backend/venv`, `backend/alembic.ini`, first migration and patient model are not included in this patch and must stay in place. No new Python dependencies are required beyond the uploaded requirements, which include httpx.
3. The old `backend/main.py` and root `main.py` are intentionally replaced by safe launchers, and `backend/app/main.py` is now the new API itself. The old Angular frontend and ML scripts are untouched; they still call legacy prediction and chat endpoints that are deliberately unavailable. Do not run them as a medical application. Keep old code only in your private backup for reference.
4. In a new PowerShell terminal at your project root:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m alembic current
python -m alembic heads
```

Expected before upgrade: current `ed59252c7685 (head)` or `ed59252c7685` (after installing patch it is no longer head); heads `9a4e61b23c10 (head)`. If current is unexpected, stop and check database/config. If already `9a4e61b23c10 (head)`, no further migration is needed.

```powershell
python -m alembic upgrade head
python -m alembic current
python -m alembic check
```

Expected: `9a4e61b23c10 (head)` and no new upgrade operations. Do not generate another migration, run downgrade, or stamp a revision to fix errors. If anything fails, send the error without credentials. New tables: `users`, `auth_sessions`, `measurements`. Existing `patients` table is not dropped or modified by the new migration.

5. Create your local administrator interactively (choose a new, unique password of at least 12 characters; password input is hidden; do not share it):

```powershell
python -m app.create_admin
python -m uvicorn app.main:app --reload --host 127.0.0.1
```

Open http://127.0.0.1:8000/docs and http://127.0.0.1:8000/health. Keep the server on loopback only. No default account or password is provided. If username already exists, the command does not reset it.

## Verify via Swagger

- `POST /auth/login`: enter the admin username and password. Copy the `access_token` value privately. Click Swagger's **Authorize** button, paste the token itself (without `Bearer `), and authorize. Never share tokens or passwords in screenshots.
- `POST /patients`: use fictional data below; expected HTTP 201. Repeat to confirm 409 for duplicate email.

```json
{
  "first_name": "Demo",
  "last_name": "Patient",
  "gender": "Unspecified",
  "date_of_birth": "1990-01-01",
  "phone": null,
  "email": "demo@example.com",
  "height_cm": 170,
  "weight_kg": 65
}
```

- `GET /patients`: check the new record and copy its ID. `GET /patients/{patient_id}` retrieves it. `PUT /patients/{patient_id}` replaces the full profile. Delete is allowed only for records without linked accounts or measurements. Do not delete actual records.
- `POST /auth/accounts`: supply a new fictional patient's username, unique password (12+ characters) and patient_id from above. Admins provision accounts; no public signup or role assignment endpoint is enabled.
- `POST /patients/{patient_id}/measurements`: use the example below and the actual ID. `GET /patients/{patient_id}/measurements` returns dated entries, optionally filtered by kind.

```json
{
  "kind": "fasting_glucose",
  "value": 105,
  "unit": "mg/dL",
  "measured_at": "2026-01-01T08:00:00+05:30"
}
```

- Sign out using `POST /auth/logout`. Login as the fictional patient, authorize with the new token. The patient can read their own profile and read/add their own measurements, but cannot list all patients, modify profiles, create accounts or access another patient's records. The previous token is revoked on logout; tokens expire after eight hours by default.

## Automated verification

In a separate terminal from `backend` with the environment activated:

```powershell
python -m unittest discover -s tests -v
```

This test uses a temporary SQLite database, not your PostgreSQL database. It runs the original migration, inserts a fictional patient, upgrades, verifies record retention, checks schema/model agreement, and exercises API permissions, login, logout, expiry, validation, patient CRUD and measurement endpoints. It registers a test-only SQLite `now()` function to support your original PostgreSQL migration. SQLite does not verify PostgreSQL-specific behavior such as timestamp handling, locking or concurrent transactions.

Tested in the generation environment: Python 3.13, FastAPI 0.128.2, SQLAlchemy 2.0.50, Pydantic 2.13.5, Alembic 1.18.4 and HTTPX 0.28.1. Result: one integration workflow passed; Alembic reported no new upgrade operations against the temporary schema. Both migrations emitted PostgreSQL DDL successfully using Alembic's offline operations context. No live PostgreSQL server or your exact Windows environment was available; local verification above remains necessary.

## Privacy and next steps

Your original upload contained `.git`, cache files, a SQLite database, old model artifacts and legacy ML scripts with password assignments. None are redistributed in this patch. Rotate any credentials previously exposed; remove hardcoded passwords from legacy scripts before any new push. Check tracked files with `git ls-files`, and `git status --short` before staging. `.gitignore` does not untrack files already committed. Never upload `.env`, databases, tokens, real patient records or private backups.

This backend uses salted PBKDF2 password hashes, opaque random bearer sessions stored as SHA-256 digests, expiry and logout, scoped access, input validation, restricted CORS, and disabled SQL parameter logging. It is not a complete production security solution: rate limiting, account recovery, audit trail, lifecycle/retention controls, HTTPS, threat review and broader security testing remain necessary. Use fictional data only. Measurements are user-entered observations, not diagnoses. The bounds in validation are input sanity checks, not medical reference ranges. The older ML model is not loaded or evaluated here. Next package: reproducible diabetes research pipeline, data leakage checks, model comparison, calibration and individual explanations. Frontend integration follows.
