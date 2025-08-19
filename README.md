Persona-Driven Document Intelligence Web App
Overview

This web application allows users to interact with documents in a persona-driven way. Users can select or enter a persona and get relevant insights, highlights, or text from documents.

Key features include:

Interactive web interface for persona input and instant results.

Adobe PDF Embed API (AdobeDC) support for full document viewing.

Gemini 2.5 Flash integration for AI-driven reasoning on document relevance.

Google Text-to-Speech (gTTS) support for audio playback of relevant content.

Expandable library to store and analyze multiple PDFs.

Predefined persona-based outputs for rapid demonstration.


Project Directory Structure

persona-app/
│
├─ backend/
│   ├─ app.py                    # FastAPI backend code
│   ├─ requirements.txt          # Python dependencies
│   ├─ .env                      # Environment variables (e.g., ADOBE_EMBED_CLIENT_ID)
│   └─ services/                 # Optional: backend service modules
│       ├─ indexer.py            # Placeholder for indexing/query logic
│       ├─ tts.py                # Placeholder for gTTS text-to-speech logic
│       └─ gemini_client.py      # Placeholder for Gemini 2.5 integration
│
├─ frontend/
│   ├─ static/
│   │   ├─ index.html            # Main web interface
│   │   ├─ app.js                # JavaScript for persona input, API calls, PDF preview
│   │   └─ styles.css            # Custom CSS for styling
│
├─ data/
│   ├─ library/                  # Uploaded library PDFs
│   ├─ current/                  # Currently uploaded PDF for analysis
│   ├─ output/                   # Optional: processed outputs (1a, 1b results)
│   └─ audio/                    # Generated audio files from gTTS
│
├─ Dockerfile                    # Docker configuration for the app
└─ README.md                     # Project documentation

STEPS TO RUN 
Run Locally (without Docker)

Install dependencies
This installs all Python packages required by the backend (FastAPI, gTTS, etc.):

pip install -r persona-app/backend/requirements.txt


Run FastAPI server
Starts the backend server with auto-reload on code changes, listening on 127.0.0.1:8000:

uvicorn persona-app/backend/app:app --reload --host 127.0.0.1 --port 8000


--reload → automatically reloads the server when code changes.

--host 127.0.0.1 → accessible only from your machine.

--port 8000 → port for HTTP requests.

Open the frontend
Visit in your browser:

http://127.0.0.1:8000


You can now upload PDFs, enter persona, and see results.

Run with Docker (Containerized)

Build the Docker image
Packages your app and dependencies into a container:

docker build -t persona-app persona-app/


-t persona-app → names the image.

persona-app/ → folder containing Dockerfile.

Run the Docker container
Starts the app in an isolated container and maps port 8000 to your host:

docker run -p 8000:8000 --env-file persona-app/backend/.env persona-app


-p 8000:8000 → maps container port 8000 to host port 8000.

--env-file backend/.env → passes environment variables like ADOBE_EMBED_CLIENT_ID.

persona-app → the image to run.

Open the frontend

http://localhost:8000


Works exactly like local run, but now the app is fully containerized.

Optional Docker Tips

Stop container:

docker ps         # list running containers
docker stop <CONTAINER_ID>


Run with persistent volumes (for library PDFs and output data):

docker run -p 8000:8000 -v $(pwd)/data:/app/data --env-file backend/.env persona-app


This keeps uploaded files outside the container so they aren’t lost on restart.