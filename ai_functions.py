"""
Groq helpers: voice transcription and shift-end safety narrative.

Uses GROQ_API_KEY from environment / .env (loaded by callers via dotenv in database or here).
"""

from __future__ import annotations

import os
import tempfile

from groq import Groq
from dotenv import load_dotenv

load_dotenv()

def _get_groq_client() -> Groq:
    key = (os.getenv("GROQ_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("GROQ_API_KEY missing; set it in .env or the environment.")
    return Groq(api_key=key)

def transcribe_audio(audio_bytes: bytes) -> str:
    """
    Write WAV bytes to a temp file, upload to Groq Whisper, return plain-text transcription.
    Empty string on any failure.
    """
    if not audio_bytes:
        return ""
    tmp_path: str | None = None
    try:
        client = _get_groq_client()
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        with open(tmp_path, "rb") as file:
            transcription = client.audio.transcriptions.create(
              file=(tmp_path, file.read()),
              model="whisper-large-v3",
              response_format="text"
            )
        return transcription.strip()
    except Exception as e:
        print(f"Transcription error: {e}")
        return ""
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

def generate_shift_report(text: list[str]) -> str:
    """
    Build a three-point shift-end safety memo from a list of observation description strings using Groq.
    """
    descriptions = [s.strip() for s in text if s and str(s).strip()]
    if not descriptions:
        return "No observation descriptions were provided for this shift."

    try:
        client = _get_groq_client()
        bundle = "\n".join(f"- {d}" for d in descriptions)
        prompt = (
            "You are an Industrial Engineering Shift Manager writing the end-of-shift safety handoff. "
            "Using ONLY the bullet observations below, produce exactly three crisp bullet points "
            "(numbered 1–3 or hyphen bullets). Cover: (1) dominant risks or themes, "
            "(2) any urgent exposure still open, (3) one concrete action for the incoming shift. "
            "Do not invent incidents that are not hinted at in the text. Keep a professional tone.\n\n"
            f"OBSERVATIONS:\n{bundle}"
        )
        
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.5,
            max_tokens=500,
        )
        out = completion.choices[0].message.content or ""
        if not out.strip():
            return "The model returned an empty summary. Try again shortly."
        return out.strip()
    except Exception as e:
        print(f"Report generation error: {e}")
        return "Shift report could not be generated (AI or network issue). Please retry."
