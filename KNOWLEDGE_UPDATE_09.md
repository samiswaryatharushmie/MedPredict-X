# MedPredict X — Update 09: Evidence-grounded Knowledge Assistant

## Scope
Authenticated, deterministic educational question retrieval using a curated library of 13 topics and seven source pages. This is a retrieval-only baseline, not an LLM, semantic embedding search, generative RAG, or clinical chatbot. It accepts the listed questions and a small set of normalized aliases; unsupported questions receive an abstention. Source summaries were authored for this prototype and source links checked on 2026-12-05, not clinically reviewed. No external inference API, patient record access, question persistence, or new database tables. Questions are transmitted to the local API; do not enter real personal information. Access is available to both existing roles. No new dependencies.

## Installation
Stop both servers. Back up your source and database; merge the extracted ZIP into the project root, preserving any custom edits. Four existing files are replaced: `backend/app/main.py`, `frontend-x/src/app/app.ts`, `frontend-x/src/app/app.html`, `frontend-x/src/styles.css`. Six files are new including this guide. Built against Updates 05–08. No retraining or migrations required.

From the project root, in one PowerShell terminal:

```powershell
cd backend
.\venv\Scripts\python.exe -m unittest discover -s tests -p test_knowledge_api.py -v
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Run this test separately, not as part of combined test discovery; it uses an isolated SQLite database. In a second terminal from the project root:

```powershell
cd frontend-x
npm run build
npm start -- --host 127.0.0.1 --port 4200
```

Sign in at http://127.0.0.1:4200 and open Knowledge assistant. Choose “What is HbA1c?” and “What is precision?”; verify source references. Enter “What is the weather?” and verify an unsupported-topic response with no fabricated sources. No actual symptoms, personal measurements, names or medications. Sign out when finished.

## API
- GET /knowledge/topics: authenticated catalog and version.
- POST /knowledge/ask: authenticated; JSON `{"question":"What is HbA1c?"}`; 1–240 characters; extra fields rejected. Returns `status`, `title`, `answer`, `sources`, `version`. No model-generated medical advice.

## Validation and limitations
Four isolated knowledge tests passed (both roles, logout, all topics and sources, unsupported and malformed requests, aliases). Existing backend workflow regression passed on reconstructed source with original migration. Strict TypeScript checking against minimal Angular declarations and existing mocked API client test passed. Full Angular template compilation, browser integration and live PostgreSQL compatibility must still be verified locally. Source summaries have not undergone independent medical review; the coverage is small, English-only, and exact phrase matching can reject legitimate paraphrases. Sources are not fetched live. No independent clinical validation has been performed for MedPredict X.
