"""Bounded local RAG: canonical questions, curated evidence, no patient records."""
import json
import threading
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import URLError
from app.services import knowledge_service as kb

VERSION = "research-rag-v0.1"
MODELS = {"fast": "phi3:latest", "deep": "llama3:8b-instruct-q4_0"}
URL = "http://127.0.0.1:11434/api/chat"
LOCK = threading.Lock()
EXTRA = [
    ("Explain correlation and causation in healthcare machine learning", ("scenario", "shap"), (
        "What is the difference between correlation and causation?",
        "Explain correlation vs causation", "Correlation and causation",
        "Explain the difference between correlation and causation in healthcare machine learning")),
    ("Why can the cardiovascular model output increase when fictional BMI decreases?", ("scenario", "target", "shap"), (
        "Why did the model output increase when BMI decreased?",
        "Why did cardiovascular output increase when BMI decreased?",
        "Why does lowering BMI increase the model output?")),
    ("How do ROC-AUC and precision differ?", ("roc", "precision"), (
        "Compare ROC-AUC and precision", "ROC-AUC vs precision")),
    ("Can MedPredict X predict future disease risk?", ("target", "nhanes"), (
        "Can this predict future risk?", "Does MedPredict X diagnose disease?")),
    ("How do sensitivity and specificity differ?", ("sensitivity", "specificity"), (
        "Compare sensitivity and specificity", "Sensitivity vs specificity")),
]
TOPIC_BY_ID = {t[0]: t for t in kb.TOPICS}
EXTRA_INDEX = {kb.normalize(q): (title, ids) for title, ids, aliases in EXTRA for q in (title, *aliases)}
GENERAL = {"roc": "ROC-AUC measures ranking discrimination, not inference speed. A value of 0.5 corresponds to chance-level ranking; it does not establish good calibration or clinical utility.",
           "scenario": "Correlation describes statistical association; causation means a change in one factor produces a change in another under defined conditions. Association alone does not establish causation. Changing a single fictional feature while holding correlated features fixed may produce counterintuitive or unrealistic combinations. Cross-sectional associations, confounding and reverse causality are possible explanations, not established causes of a particular result."}
WARNING = "Experimental educational AI. Generated text can be wrong even with evidence. Not diagnosis, future risk, treatment advice or causal inference."

def supported_questions():
    return [t[2] for t in kb.TOPICS] + [t[0] for t in EXTRA]

def retrieve(question):
    # Match full normalized question, never send arbitrary user text to the model.
    key = kb.normalize(question)
    if key in EXTRA_INDEX:
        title, ids = EXTRA_INDEX[key]
    elif key in kb.INDEX:
        t = kb.INDEX[key]
        title, ids = t[2], (t[0],)
    else:
        return None
    evidence = []
    for i, tid in enumerate(ids, 1):
        topic = TOPIC_BY_ID[tid]
        evidence.append({"id": f"E{i}", "title": topic[2],
                         "text": topic[4] + (" " + GENERAL[tid] if tid in GENERAL else ""),
                         "sources": [{"title": kb.SOURCES[s][0], "url": kb.SOURCES[s][1],
                                      "reviewed": kb.REVIEWED} for s in topic[5]]})
    return title, evidence

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def generate(model, title, evidence):
    if model not in MODELS.values():
        raise ValueError("Unapproved model")
    content = "\n".join(f"[{e['id']}] {e['text']}" for e in evidence)
    payload = {"model": model, "stream": False, "keep_alive": "30s",
               "options": {"temperature": 0.1, "num_ctx": 2048, "num_predict": 200},
               "messages": [
                   {"role": "system", "content": "You are an educational research assistant. Use only the supplied evidence. Explain in simple English. Never diagnose, give treatment advice or predict future risk. Do not infer causation. If evidence is insufficient say so. Cite supplied evidence IDs such as [E1] only; never invent references. Be concise."},
                   {"role": "user", "content": f"Evidence:\n{content}\n\nCanonical question: {title}"}]}
    req = Request(URL, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    # Loopback only, bypass environment proxy and refuse redirects.
    with build_opener(ProxyHandler({}), NoRedirect()).open(req, timeout=120) as response:
        raw = response.read(256_001)
    if len(raw) > 256_000:
        raise ValueError("Response too large")
    result = json.loads(raw)
    answer = result["message"]["content"]
    if not isinstance(answer, str) or not answer.strip() or len(answer) > 8000 or result.get("done") is not True:
        raise ValueError("Invalid model response")
    return answer.strip()

def ask(question, mode="fast", generator=None):
    if mode not in MODELS:
        raise ValueError("Unknown mode")
    base = {"version": VERSION, "model": MODELS[mode], "warning": WARNING, "evidence": []}
    found = retrieve(question)
    if found is None:
        return {**base, "status": "unsupported", "answer": "No supported question matched. Choose a suggested research question. Do not enter personal health data."}
    title, evidence = found
    base["evidence"] = evidence
    if not LOCK.acquire(blocking=False):
        return {**base, "status": "fallback", "answer": "Another generation is running. Read the curated evidence below or retry."}
    try:
        answer = (generator or generate)(MODELS[mode], title, evidence)
        return {**base, "status": "generated", "answer": answer}
    except (OSError, ValueError, KeyError, TypeError, URLError):
        return {**base, "status": "fallback", "answer": "Local generation unavailable. The curated evidence below is still available. Check Ollama and retry."}
    finally:
        LOCK.release()
