from __future__ import annotations
import os, json, joblib
from typing import List, Dict, Any
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from one_b.process_pdfs import extract_sections_for_pdfs

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"
LIB = DATA / "library"
OUT = DATA / "output"
OUT.mkdir(parents=True, exist_ok=True)

VEC_PATH = OUT / "vectorizer.pkl"
MAT_PATH = OUT / "matrix.pkl"
SECS_PATH = OUT / "sections.json"

def build_index():
    pdfs = [p for p in LIB.glob("*.pdf")]
    sections = extract_sections_for_pdfs(pdfs)
    # Keep short useful text only
    cleaned = []
    for s in sections:
        txt = (s.get("text") or "").strip()
        if len(txt) >= 40:
            cleaned.append({**s, "text": txt})
    if not cleaned:
        # Save empty index
        joblib.dump(None, VEC_PATH); joblib.dump(None, MAT_PATH); SECS_PATH.write_text("[]", encoding="utf-8")
        return {"count": 0}
    corpus = [s["text"] for s in cleaned]
    vectorizer = TfidfVectorizer(max_features=50000, ngram_range=(1,2))
    X = vectorizer.fit_transform(corpus)
    joblib.dump(vectorizer, VEC_PATH)
    joblib.dump(X, MAT_PATH)
    with open(SECS_PATH, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, ensure_ascii=False)
    return {"count": len(cleaned)}

def ensure_index():
    return VEC_PATH.exists() and MAT_PATH.exists() and SECS_PATH.exists()

def query(text: str, top_k: int = 5) -> List[Dict[str, Any]]:
    if not ensure_index():
        return []
    vectorizer = joblib.load(VEC_PATH)
    X = joblib.load(MAT_PATH)
    with open(SECS_PATH, "r", encoding="utf-8") as f:
        sections = json.load(f)
    qv = vectorizer.transform([text])
    sims = cosine_similarity(qv, X).ravel()
    order = sims.argsort()[::-1][:top_k]
    results = []
    for idx in order:
        s = sections[idx]
        results.append({
            "document": s["filename"],
            "section_title": s.get("title") or "Section",
            "page_number": s["page_number"],
            "score": float(sims[idx]),
            "snippet": s["text"][:400]
        })
    return results
