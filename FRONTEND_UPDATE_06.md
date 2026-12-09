# MedPredict X — Frontend Update 06

## Install without replacing the legacy frontend
This package adds `frontend-x/` alongside `frontend/`. Keep the existing backend, ML environments, models, and PostgreSQL database. No migration or backend code change is required. Update 05 must already be installed and its research checker passing.

1. Extract the ZIP and copy `frontend-x/` and this guide into the MedPredict-X project root. Do not copy into `backend/` or the old `frontend/`.
2. Keep FastAPI running in terminal 1: from the backend directory, `python -m uvicorn app.main:app --reload`.
3. Open a new VS Code PowerShell terminal at the project root. `cd frontend-x` (if in backend instead, `cd ..\frontend-x`).
4. `node -v` and `npm -v`. The project reuses the Angular 21.2 dependency lockfile from your original frontend. Node must meet the locked dependency requirements; Node 22.12+ in the 22.x line or Node 24 LTS is appropriate.
5. `npm ci` (requires network access). No global Angular CLI needed.
6. `npm run test:api` then `npm run build`.
7. `npm start -- --host 127.0.0.1 --port 4200`.
8. Open http://127.0.0.1:4200. Stop any old Angular server using port 4200 first. The backend already allows the localhost:4200 and 127.0.0.1:4200 origins. Do not change the CORS configuration just to make other ports work.

## Manual acceptance checks
- Sign in using your existing administrator account. Never screenshot passwords or tokens. No Swagger token copying is needed. A page reload signs you out locally; server sessions still expire normally. Sign out explicitly when possible.
- Overview: reference counts and navigation appear.
- Patient records: open the existing fictional test profile, optionally create another fictional profile and edit it. Record a second measurement of the same type to see a trend. Measurements are paginated; the chart only shows the currently loaded page with equal spacing per observation.
- Optionally create a patient login from a selected fictional profile; sign out and sign in as the patient. Verify that only the linked record and its measurements are accessible and research navigation is not present. Backend access control remains authoritative.
- Sign in as administrator again; open Research laboratory. Choose each engine, confirm fictional inputs, run the assessment. Check contributions and saved history. Do not enter real health data. Backend validates exact features and development ranges; errors appear in the interface.
- Model analytics: static Update 04 reference results, explicitly exploratory, not local live metrics. Compare the values with the existing local research report.
- Sign out; confirm sign-in screen returns. If the server is offline during logout, the browser token is cleared but server revocation cannot be guaranteed until expiry or administrative revocation.

## Scope and limitations
No medical diagnosis, future risk, treatment recommendations, clinical alerts, RAG assistant or actual patient assessment. Research runs are deliberately not linked to patient records. No new dependencies beyond the existing frontend lockfile. Local API address is fixed at 127.0.0.1:8000. Production deployment, independent evaluation, additional security and accessibility review are still needed. Use only fictional records. Reference analytics are a static snapshot, not a live model evaluation; the existing ML report contains more metrics and provenance.

## Checks performed before packaging
TypeScript strict check of the source against minimal Angular declaration stubs; standalone API client compiled with TypeScript and its mocked login, bearer header, logout and HTTP 401 checks passed. Backend request/response contracts were reviewed against Update 05 source. Angular dependencies could not be downloaded in the generation environment (npm DNS/network failure), so the real Angular build, template compilation, and browser-to-PostgreSQL integration are NOT verified yet. Run the local build and manual checks before publishing.
