# backend/one_b/process_pdfs.py
import pdfplumber, json, re, spacy, nltk, logging, time
from nltk.corpus import wordnet
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import List, Dict, Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

try:
    nlp = spacy.load("en_core_web_sm")
except Exception as e:
    logger.error(f"Failed to load spaCy model: {e}")
    raise
try:
    nltk.download("wordnet", quiet=True)
except Exception as e:
    logger.warning(f"NLTK WordNet download failed: {e}")

def generate_keywords(task: str, persona: str, use_wordnet=False) -> List[str]:
    task_doc = nlp(task); persona_doc = nlp(persona)
    keywords = set()
    for token in task_doc:
        if token.pos_ in ["NOUN", "VERB", "ADJ"] and not token.is_stop:
            keywords.add(token.lemma_.lower())
    for ent in task_doc.ents:
        keywords.add(ent.text.lower())
    for token in persona_doc:
        if token.pos_ in ["NOUN", "ADJ"] and not token.is_stop:
            keywords.add(token.lemma_.lower())
    if use_wordnet:
        try:
            synonyms = set()
            for keyword in list(keywords):
                for syn in wordnet.synsets(keyword):
                    for lemma in syn.lemmas():  # ← fixed
                        synonyms.add(lemma.name().lower().replace("_", " "))
            keywords.update({s for s in synonyms if len(s) > 2})
        except Exception as e:
            logger.warning(f"WordNet synonym extraction failed: {e}")
    return [k for k in keywords if len(k) > 2]

def extract_text(pdf_path: Path) -> List[Dict[str, Any]]:
    if not pdf_path.exists():
        logger.warning(f"Missing PDF: {pdf_path}"); return []
    sections = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                lines = text.split("\n")
                current = {"filename": pdf_path.name, "title": "Untitled Section", "text": "", "page_number": page.page_number}
                for line in lines:
                    if line.isupper() or (len(line.strip()) < 50 and line.strip()):
                        if current["text"]:
                            sections.append(current)
                            current = {"filename": pdf_path.name, "title": line.strip(), "text": "", "page_number": page.page_number}
                        else:
                            current["title"] = line.strip()
                    else:
                        current["text"] += line + " "
                if current["text"]:
                    sections.append(current)
    except Exception as e:
        logger.error(f"Error processing {pdf_path}: {e}")
    return sections

def filter_and_rank_sections(sections: List[Dict[str, Any]], task: str, keywords: List[str]):
    logger.info(f"Filtering {len(sections)} sections with {len(keywords)} keywords")
    filtered = []
    for s in sections:
        matches = sum(1 for kw in keywords if re.search(re.escape(kw), s["text"], re.IGNORECASE))
        if matches > 0:
            s["keyword_matches"] = matches
            filtered.append(s)
    if not filtered:
        return []
    task_doc = nlp(task)
    ranked = []
    max_keywords = max(1, len(keywords))
    for s in filtered:
        if s["keyword_matches"] / max_keywords > 0.5:
            combined = s["keyword_matches"] / max_keywords
        else:
            sdoc = nlp(s["text"][:300])
            spacy_score = task_doc.similarity(sdoc) if sdoc.has_vector else 0.0
            combined = 0.5 * spacy_score + 0.5 * (s["keyword_matches"]/max_keywords)
        ranked.append({"section": s, "score": combined})
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked[:5]

def process_collection(collection_dir: Path, output_dir: Path, use_wordnet=False):
    input_json_path = collection_dir / "challenge1b_input.json"
    if not input_json_path.exists():
        logger.warning(f"Skip {collection_dir}: challenge1b_input.json not found")
        return
    with open(input_json_path) as f:
        input_data = json.load(f)
    task = input_data["job_to_be_done"]["task"]
    persona = input_data["persona"]["role"]
    keywords = generate_keywords(task, persona, use_wordnet=use_wordnet)
    pdf_paths = [collection_dir / "PDFs" / d["filename"] for d in input_data["documents"] if (collection_dir / "PDFs" / d["filename"]).exists()]
    with ThreadPoolExecutor(max_workers=2) as ex:
        all_sections = list(ex.map(extract_text, pdf_paths))
    sections = [s for page_sections in all_sections for s in page_sections]
    ranked = filter_and_rank_sections(sections, task, keywords)
    output = {
        "metadata": {
            "input_documents": [p.name for p in pdf_paths],
            "persona": persona, "job_to_be_done": task,
            "processing_timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%f")
        },
        "extracted_sections": [
            {"document": r["section"]["filename"], "section_title": r["section"]["title"],
             "importance_rank": i+1, "page_number": r["section"]["page_number"]}
            for i, r in enumerate(ranked)
        ],
        "subsection_analysis": [
            {"document": r["section"]["filename"], "refined_text": r["section"]["text"][:500],
             "page_number": r["section"]["page_number"]}
            for r in ranked
        ]
    }
    collection_output = output_dir / collection_dir.name
    collection_output.mkdir(exist_ok=True)
    with open(collection_output / "challenge1b_output.json", "w") as f:
        json.dump(output, f, indent=2)


def extract_sections_for_pdfs(pdf_paths: List[Path]) -> List[Dict[str, Any]]:
    with ThreadPoolExecutor(max_workers=2) as ex:
        all_sections = list(ex.map(extract_text, pdf_paths))
    return [s for page_sections in all_sections for s in page_sections]
