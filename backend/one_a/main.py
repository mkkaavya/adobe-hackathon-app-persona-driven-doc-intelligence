# backend/one_a/main.py
import fitz # type: ignore
import os, json, re
from typing import Tuple, Set, Dict, Any, List

def is_valid_heading(text: str) -> bool:
    text_clean = text.strip()
    if len(text_clean) < 3 or re.fullmatch(r"[-\s]+", text_clean):
        return False
    punct_ratio = len(re.findall(r"[^\w\s]", text_clean)) / max(len(text_clean), 1)
    if punct_ratio > 0.4:
        return False
    if re.search(r"\d{3,}.*\b(TN|TX|NY|CA|FL|OH|NC|MI|IL|GA)\b.*\d{5}", text_clean.upper()):
        return False
    if text_clean.isupper() and len(text_clean.split()) > 6:
        return False
    if re.search(r"(www\.|http[s]?://)", text_clean.lower()):
        return False
    return True

def extract_title_from_first_page(doc: fitz.Document) -> Tuple[str, Set[str]]:
    try:
        first_page = doc.load_page(0)
        blocks = first_page.get_text("dict")["blocks"]
        spans = []
        for block in blocks:
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span["text"].strip()
                    if len(text) > 2 and re.search(r"\w", text):
                        spans.append((span["size"], text))
        if not spans:
            return "", set()
        spans.sort(key=lambda x: -x[0])
        top_size = spans[0][0]
        title_lines, title_texts = [], set()
        for size, text in spans:
            if abs(size - top_size) <= 1 and is_valid_heading(text) and len(text.split()) >= 3:
                title_lines.append(text.strip())
                title_texts.add(text.strip())
            if len(title_lines) >= 2:
                break
        full_title = "  ".join(title_lines).strip()
        return full_title if full_title else "", title_texts
    except Exception:
        return "", set()

def detect_heading_level(text: str, font_size: float):
    if font_size >= 16: return "H1"
    if 14 <= font_size < 16: return "H2"
    return None

def extract_outline_for_pdf(pdf_path: str) -> Dict[str, Any]:
    doc = fitz.open(pdf_path)
    title, title_texts = extract_title_from_first_page(doc)
    headings, seen_headings, heading_frequency = [], set(), {}
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        blocks = page.get_text("dict")["blocks"]
        line_buffer, prev_font_size, prev_y1 = [], None, None
        for block in blocks:
            for line in block.get("lines", []):
                line_text = " ".join(sp["text"].strip() for sp in line.get("spans", []) if sp["text"].strip())
                if not line_text or line_text.strip() in title_texts:
                    continue
                span0 = line["spans"][0]
                font_size = round(span0["size"])
                y0, y1 = span0["bbox"][1], span0["bbox"][3]
                if prev_font_size == font_size and prev_y1 is not None and abs(y0 - prev_y1) < 8:
                    line_buffer.append(line_text); prev_y1 = y1; continue
                if line_buffer:
                    full_text = " ".join(line_buffer).strip()
                    normalized = full_text.lower()
                    heading_frequency[normalized] = heading_frequency.get(normalized, 0) + 1
                    if heading_frequency[normalized] <= 3 and normalized not in seen_headings:
                        level = detect_heading_level(full_text, prev_font_size)
                        if level and is_valid_heading(full_text):
                            headings.append({"level": level, "text": full_text + " ", "page": page_num})
                            seen_headings.add(normalized)
                    line_buffer = []
                line_buffer = [line_text]
                prev_font_size = font_size
                prev_y1 = y1
        if line_buffer:
            full_text = " ".join(line_buffer).strip()
            normalized = full_text.lower()
            heading_frequency[normalized] = heading_frequency.get(normalized, 0) + 1
            if heading_frequency[normalized] <= 3 and normalized not in seen_headings:
                level = detect_heading_level(full_text, prev_font_size)
                if level and is_valid_heading(full_text):
                    headings.append({"level": level, "text": full_text + " ", "page": page_num})
                    seen_headings.add(normalized)
    return {"title": title, "outline": headings}

def run_1a_on_dir(input_dir: str, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    for filename in os.listdir(input_dir):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(input_dir, filename)
            data = extract_outline_for_pdf(pdf_path)
            out = os.path.join(output_dir, filename.replace(".pdf", ".json"))
            with open(out, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
