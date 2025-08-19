# backend/app.py
import os
from pathlib import Path
from typing import List
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from services import indexer
from services.gemini_client import explain_relevance
from services.tts import synthesize_to_mp3
from one_a.main import run_1a_on_dir

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
LIB = DATA / "library"
CUR = DATA / "current"
OUT = DATA / "output"
AUDIO = DATA / "audio"
STATIC = BASE.parent / "frontend" / "static"  

for d in (LIB, CUR, OUT, AUDIO):
    d.mkdir(parents=True, exist_ok=True)

load_dotenv(BASE / ".env")

# ------------------ App ------------------
app = FastAPI(title="Persona-Driven Doc Intelligence")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# ------------------ Static mounts ------------------
app.mount("/files/library", StaticFiles(directory=str(LIB)), name="library_files")
app.mount("/files/current", StaticFiles(directory=str(CUR)), name="current_files")
app.mount("/audio", StaticFiles(directory=str(AUDIO)), name="audio_files")
app.mount("/static", StaticFiles(directory=str(STATIC)), name="frontend_static")

# ------------------ Frontend route ------------------
@app.get("/")
def serve_frontend():
    return FileResponse(STATIC / "index.html")

# ------------------ Direct PDF viewing ------------------
@app.get("/view/{folder}/{filename}")
def view_pdf(folder: str, filename: str):
    """
    Serve PDFs for direct browser viewing.
    folder: 'library' or 'current'
    """
    if folder == "library":
        path = LIB / filename
    elif folder == "current":
        path = CUR / filename
    else:
        return JSONResponse({"error": "Invalid folder"}, status_code=400)

    if not path.exists():
        return JSONResponse({"error": "File not found"}, status_code=404)

    return FileResponse(path, media_type="application/pdf")

@app.get("/viewpdf/{folder}/{filename}", response_class=HTMLResponse)
def view_pdf_page(folder: str, filename: str):
    """
    Simple HTML page to embed PDF in an iframe.
    """
    pdf_url = f"/view/{folder}/{filename}"
    return f"""
    <html>
      <body>
        <h3>Viewing {filename}</h3>
        <iframe src="{pdf_url}" width="100%" height="800px"></iframe>
      </body>
    </html>
    """

# ------------------ API routes ------------------
@app.get("/api/config")
def get_config():
    adobe_client_id = os.environ.get("ADOBE_EMBED_CLIENT_ID", "")
    print(f"Adobe Client ID: {adobe_client_id}")
    return {"adobeClientId": adobe_client_id}

@app.post("/api/upload/library")
async def upload_library(files: List[UploadFile] = File(...)):
    saved = []
    print(f"Uploading library files: {[f.filename for f in files]}")
    for f in files:
        dest = LIB / f.filename
        with open(dest, "wb") as out:
            out.write(await f.read())
        saved.append(f.filename)
    run_1a_on_dir(str(LIB), str(OUT / "1a"))
    stats = indexer.build_index()
    return {"uploaded": saved, "indexed_sections": stats["count"]}

@app.post("/api/upload/current")
async def upload_current(file: UploadFile = File(...)):
    CUR.mkdir(exist_ok=True, parents=True)
    dest = CUR / file.filename
    with open(dest, "wb") as out:
        out.write(await file.read())
    url = f"/files/current/{file.filename}"
    return {"fileUrl": url, "fileName": file.filename}

@app.post("/api/query")
async def query_selection(text: str = Form(...), want_audio: bool = Form(True)):
    hits = indexer.query(text, top_k=5)

    for h in hits:
        try:
            h["why"] = explain_relevance(text, h)
        except Exception:
            h["why"] = ""

    audio_url = ""
    if want_audio and hits:
        try:
            audio_url = synthesize_to_mp3(
                hits[0]["why"] or f"Top result from {hits[0]['document']} page {hits[0]['page_number']}"
            )
        except Exception:
            audio_url = ""

    return {"results": hits, "audio_url": audio_url}
