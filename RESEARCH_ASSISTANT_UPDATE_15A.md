# MedPredict X — Update 15A: bounded local RAG preview

This incremental update is based on the original Update 14 and Update 09 packages.
Back up any edited versions of the five existing/new application files before merging.
The six code/template/test files and this README are the only files in the archive.
No migration, retraining, new Python/Node dependency, or additional model download is required.

## What is included

- Existing deterministic `/knowledge/topics` and `/knowledge/ask` remain unchanged.
- Authenticated admin/researcher-only `/knowledge/research/questions` and `/knowledge/research/ask`.
- Retrieval from 13 versioned educational topics plus five multi-topic research questions.
- Exact normalized question/alias matching, deliberately not unrestricted semantic search.
- Local Ollama chat generation using Phi-3 by default or Llama 3 optionally.
- One concurrent generation per backend process, 2048 context, 200 output tokens, 120-second socket timeout, 30-second model keep-alive.
- Reference excerpts and their original links displayed separately from unverified generated text.
- Evidence-only fallback on busy or unavailable model; no generation on unsupported questions.
- No patient data access, raw user question forwarding, external model requests, or persistent chat storage. Local Ollama still receives curated evidence and canonical question.
- User-provided text is sent to the local FastAPI server for matching; never enter real health data.

## Installation

Stop backend and frontend with Ctrl+C. Merge the archive contents into the project root.
From a PowerShell terminal:
```
cd "$HOME\Desktop\My projects\MedPredict-X\backend"
.\venv\Scripts\python.exe -m unittest discover -s tests -p test_research_assistant.py -v
.\venv\Scripts\python.exe -m unittest discover -s tests -p test_knowledge_api.py -v
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
Run each command separately; tests intentionally use disposable SQLite, not the live PostgreSQL DB.
In another terminal:
```
cd "$HOME\Desktop\My projects\MedPredict-X\frontend-x"
npm run build
npm start -- --host 127.0.0.1 --port 4200
```
Ensure PostgreSQL and Ollama are running. Sign in as admin or researcher, open Knowledge assistant and scroll to Research assistant. Select Fast, confirm no personal data, and ask:
- Explain ROC-AUC
- Why did the model output increase when BMI decreased?
- Can MedPredict X predict future disease risk?
- What is the weather today? (expected unsupported, no model generation)

Try the first question with Detailed mode if desired. Patient users retain the original educational library only.

## Verification

In a reconstructed project using previous packages and the original base source:
4 new API/service tests and 4 existing knowledge tests passed with SQLite and mocked generation.
TypeScript transpilation of the changed component passed (syntax only).
Live Ollama generation through the new route, Windows/PostgreSQL and full Angular build are pending user verification.
The installed model can still produce unsupported or inaccurate statements. Source references are retrieved, not claim-verified.
This first release is intentionally restricted to curated questions: document upload, general semantic search, actual experiment retrieval, conversational memory, persistent chat history and response streaming are not included. No clinical or scientific model validation is implied.

Ollama API reference: https://github.com/ollama/ollama/blob/main/docs/api.md
