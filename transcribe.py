#!/usr/bin/env python3
"""
QuickKitAI Fast Voice Transcription
Uses faster-whisper backend (CTranslate2 + AV).
Fast + lightweight. No API keys required.
"""
import sys
import json
from pathlib import Path
from faster_whisper import WhisperModel

MODEL_SIZE = "tiny"
_model = None

def get_model():
    global _model
    if _model is None:
        _model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    return _model

def transcribe(audio_path: str, language: str = "en") -> dict:
    try:
        model = get_model()
        segments, info = model.transcribe(
            audio_path,
            beam_size=5,
            language=language if language else None,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
        )
        texts = []
        lang = info.language or language or "en"
        for seg in segments:
            if seg.text.strip():
                texts.append(seg.text.strip())
        return {
            "status": "success",
            "text": " ".join(texts),
            "language": lang,
            "segments": len(texts),
            "model": f"faster-whisper-{MODEL_SIZE}",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python transcribe.py <audio_file> [language]")
        sys.exit(1)
    path = sys.argv[1]
    lang = sys.argv[2] if len(sys.argv) > 2 else "en"
    out = transcribe(path, lang)
    print(json.dumps(out, ensure_ascii=False))
