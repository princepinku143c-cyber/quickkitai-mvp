#!/usr/bin/env python3
"""
QuickKitAI Optimized Voice Transcription — on demand, zero idle.
- Model: faster-whisper base (cleanest Roman Hinglish output)
- Bias prompt for Hinglish/real-estate conversations in Roman script
- JSON output with segments and confidence signals
"""
import sys, json, os
from faster_whisper import WhisperModel

PROMPT_HINGLISH = (
    "ROMAN Hinglish ONLY (English letters): arre bas sab set ho gaya suno maine "
    "Option A ka poora professional Manager Dashboard banaya hai. "
    "Speaker discusses real estate, budgets, property, leads, agents, CRM, dashboard, "
    "automation, n8n, Twenty CRM, Cloudflare, Docker, VPS, webhook, Telegram, voice, "
    "transcription, QuickKitAI, Prince Pinku. Output MUST be in Roman Hinglish only - "
    "NO Devanagari, NO Urdu/Arabic script. Example: 'arre bas sab set ho gaya suno "
    "maine Option A ka poora professional Manager Dashboard banaya hai' "
    "NOT 'ارے بس سب سیٹ ہو گیا سنو'. Keep as spoken naturally in Roman letters."
)

def transcribe(path: str) -> dict:
    model = WhisperModel("base", device="cpu", compute_type="int8")

    segments, info = model.transcribe(
        path,
        beam_size=10,
        language="en",  # Forces Latin script output
        initial_prompt=PROMPT_HINGLISH,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=300),
        repetition_penalty=1.05,
        no_repeat_ngram_size=3,
        condition_on_previous_text=True,
    )

    texts, segs = [], []
    total_duration = 0.0
    for seg in segments:
        txt = seg.text.strip()
        if txt:
            texts.append(txt)
            segs.append({
                "start": round(seg.start, 1),
                "end": round(seg.end, 1),
                "text": txt,
            })
            total_duration = max(total_duration, seg.end)

    joined = " ".join(texts).strip()
    ok = bool(joined) and len(joined.split()) >= 3
    return {
        "status": "success" if ok else "degraded",
        "text": joined,
        "language": info.language or "en",
        "segments": len(segs),
        "duration": round(total_duration, 1),
        "model": "faster-whisper-base-optimized",
        "segments_detail": segs[:20],
        "needs_retype": "repetitive" in joined.lower() or len(segs) == 0,
    }

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python stt_on_demand.py <audio_file>")
        sys.exit(1)
    p = sys.argv[1]
    if not os.path.exists(p):
        print(json.dumps({"error": "File not found"}, ensure_ascii=False))
        sys.exit(1)
    try:
        print(json.dumps(transcribe(p), ensure_ascii=False))
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": str(e),
            "traceback": __import__("traceback").format_exc(),
        }, ensure_ascii=False))
        sys.exit(1)