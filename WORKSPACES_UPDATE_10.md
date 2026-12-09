# MedPredict X — Update 10: Role-separated workspaces

Requires installed Updates 01, 05–09 and the locally trained Update 04 models. No new libraries or training. Fictional records only; this is not a clinical product.

## Install
1. Stop Angular and FastAPI. Back up your current source (including any local customizations) and PostgreSQL database privately, e.g. via pgAdmin Backup. Never publish `.env` or backup files.
2. Merge this archive into the MedPredict-X root. It replaces five backend files and three Angular source files, adds one migration and one test. Existing accounts, patient records and research history are not intentionally changed. Preserve your own changes when merging.
3. From the project root, `cd backend`. Run `./venv/Scripts/python.exe -m alembic current` (expected b7c1e56a209d) and `./venv/Scripts/python.exe -m alembic heads` (expected c82d10f6a341). Stop if unexpected. If already at c82d10f6a341, skip upgrade. Otherwise run `./venv/Scripts/python.exe -m alembic upgrade head`, then `./venv/Scripts/python.exe -m alembic current` (expected c82d10f6a341).
4. Run `./venv/Scripts/python.exe -m unittest discover -s tests -p test_roles_api.py -v` in a fresh process. Expected one passing test covering multiple permission checks. It uses temporary SQLite and mocked model computation, never local patient data. Then start `./venv/Scripts/python.exe -m uvicorn app.main:app --reload`.
5. From a second terminal at the root, `cd frontend-x`, then `npm run build`, and if successful `npm start -- --host 127.0.0.1 --port 4200`.

## Browser verification
Sign in as existing administrator. Select Researcher accounts, enter an unused fictional username (e.g. demo_researcher) and a private 12–128 character password. Create researcher. Sign out and sign in with that account. Research laboratory, model analytics and knowledge are available; patient directory and researcher account creation are absent. Run a fictional assessment and confirm history contains only this user's runs. Sign out. An existing patient account can access its own profile and measurements and knowledge, not research tools; create a fictional patient account through an existing demo profile if needed. The admin role retains prior permissions, with research history scoped to the current account.

## Engineering notes
New PostgreSQL migration replaces only the named role/association CHECK constraint. Downgrade refuses if researcher accounts exist. SQLite migration is supported only when users is empty, for disposable tests, to avoid dropping referenced account records. No live PostgreSQL migration or full Angular compilation was performed in the packaging environment. Backend role test, legacy backend smoke test, knowledge tests, TypeScript source checks against stubs, API mock test and PostgreSQL DDL generation via Alembic operations passed. Doctor portal, user deactivation/reset for researchers, audit logs, clinical authorization workflows and independent model validation are not included. Researcher account creation is administrator-only; no public registration. The knowledge assistant remains retrieval-based. Do not use real patient data.
