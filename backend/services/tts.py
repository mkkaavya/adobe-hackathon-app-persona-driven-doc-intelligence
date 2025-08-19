import uuid
from pathlib import Path
from gtts import gTTS

# Base directory setup
BASE = Path(__file__).resolve().parents[1]
AUDIO_DIR = BASE / "data" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

def synthesize_to_mp3(text: str) -> str:
    """
    Convert text to speech (MP3) using gTTS (Google Translate TTS - free).
    Returns the relative path to the generated MP3 file.
    """
    # Limit text length (gTTS can break on very large text, so keep it safe)
    safe_text = text[:4500]

    # Generate TTS audio
    tts = gTTS(text=safe_text, lang="en", slow=False)

    # Generate unique filename
    name = f"{uuid.uuid4().hex}.mp3"
    path = AUDIO_DIR / name

    # Save audio file
    tts.save(str(path))

    return f"/audio/{name}"

# Example usage
if __name__ == "__main__":
    test_text = "Hello! This is free text-to-speech using gTTS instead of Google Cloud TTS."
    mp3_path = synthesize_to_mp3(test_text)
    print(f"Generated speech file at: {mp3_path}")
