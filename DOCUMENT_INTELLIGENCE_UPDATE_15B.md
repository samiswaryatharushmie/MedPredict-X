# MedPredict X — Update 15B: Research Document Intelligence

Requires Update 15A and a working backend and frontend-x. This is an experimental local, public-research-only feature. It does not diagnose, estimate future risk, or provide treatment advice.

## Install on Windows

1. Stop FastAPI and Angular (Ctrl+C in each running server terminal). Back up local work and merge this ZIP into the existing MedPredict-X root, preserving all other files. The update replaces the knowledge router and component integration files from 15A. If you customized these files, compare and merge instead.
2. In PowerShell, run `cd "$HOME\Desktop\My projects\MedPredict-X\backend"`.
3. Install the new dependency: `.\venv\Scripts\python.exe -m pip install -r requirements-documents.txt`.
4. Run `.\venv\Scripts\python.exe -m unittest discover -s tests -p test_document_assistant.py -v` (5 tests). Run `.\venv\Scripts\python.exe -m unittest discover -s tests -p test_research_assistant.py -v` (4 tests) separately, then `.\venv\Scripts\python.exe -m unittest discover -s tests -p test_knowledge_api.py -v` (4 tests). Each test module uses its own disposable SQLite DB; do not combine them in one process.
5. Ensure PostgreSQL and Ollama are running. Start FastAPI using `.\venv\Scripts\python.exe -m uvicorn app.main:app --reload`.
6. In a separate terminal, run `cd "$HOME\Desktop\My projects\MedPredict-X\frontend-x"`, then `npm run build`. If successful, run `npm start -- --host 127.0.0.1 --port 4200`.
7. Sign in as a researcher or administrator. Open Knowledge assistant and scroll to Explore a research paper. Use `docs/document_intelligence_demo.txt` as the first file, enter `study limitations`, confirm the public-data checkbox, then Find evidence. Enable optional AI generation and search again. Check the retrieved passages against the source. Try `astronomy telescope` to verify abstention on no lexical overlap. Then test a trusted public text-based PDF you have permission to use.

## Architecture

File selected in browser -> bounded authenticated JSON request (base64) -> local UTF-8 decode or isolated PDF parser subprocess -> 110-word chunks with 20-word overlap (max 1200 characters per chunk) -> BM25 lexical ranking -> up to three passages -> optional local Ollama answer. PDF page numbers are 1-based. Passage IDs are stable for identical extraction/chunking, not external bibliographic citations. SHA-256 identifies document bytes. No document content is persisted by this feature; the browser sends the selected file again for each question. No new database tables, embeddings, or external network calls are added. Evidence-only search works without Ollama. Both AI modes share the 15A generation lock.

## Limits and safety

Public, non-sensitive, trusted documents only; the confirmation is not a personal-information detector. One file, maximum 2 MiB, 40 PDF pages, 100,000 extracted characters, 240-character question. Text PDFs only, not encrypted or scanned; complex layout, figures and tables may be extracted inaccurately. PDF parsing runs in a subprocess with a 15-second timeout but no hard memory sandbox; this is not suitable for untrusted uploads or public deployment. The model can be vulnerable to instructions in a document despite its system prompt. Citation-ID checks confirm only that displayed IDs exist, not that claims are supported. Optional generation can time out or fall back. Keyword overlap is not a guarantee of relevance or semantic comprehension. No persistent document library, OCR, cross-document analysis, conversation history or streaming. No changes to ML models or existing research records.

## Verification

Reference environment: Python 3.13, pypdf 5.9.0. Five document tests (including actual PDF extraction and API access control), four 15A tests, and four curated-library tests passed separately. Model generation mocked in tests. TypeScript transpilation syntax checks passed. Full Angular build could not be performed because required npm dependencies were not cached. Windows, PostgreSQL live use and real Ollama answers remain to be checked on the user's machine. No clinical or production security validation.

## Git

If 15A is not yet committed, verify and commit those seven files separately before applying this update if possible. Do not stage local data, credentials, databases, model binaries or legacy code. Review staged diff and secret scan before any push.
