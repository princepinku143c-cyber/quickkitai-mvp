#!/usr/bin/env python3
"""
QuickKitAI Free STT Service
- Uses OpenAI Whisper tiny model (no API key needed)
- Language: Hindi + English mixed
- Input: .ogg/.wav/.mp3 audio file path
- Output: transcribed text
"""
import whisper
import sys
import json
import os

MODEL = None

def get_model():
    global MODEL
    if MODEL is None:
        MODEL = whisper.load_model("tiny")
    return MODEL

def transcribe(audio_path: str, language: str = "hi") -> dict:
    try:
        model = get_model()
        result = model.transcribe(audio_path, language=language, fp16=False)
        return {
            "status": "success",
            "text": result.get("text", "").strip(),
            "language": language,
            "model": "whisper-tiny-free"
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "/opt/data/profiles/swarm/audio_cache/audio_132b27bbf26f.ogg"
    res = transcribe(path)
    print(json.dumps(res, ensure_ascii=False))
