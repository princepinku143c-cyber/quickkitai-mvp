#!/usr/bin/env python3
"""
On-demand STT - runs, transcribes, exits.
Zero idle memory usage.
"""
import sys, json, os
from faster_whisper import WhisperModel

def main():
    if len(sys.argv) < 2:
        print("Usage: python stt_once.py <audio_file> [language]")
        sys.exit(1)
    
    path = sys.argv[1]
    lang = sys.argv[2] if len(sys.argv) > 2 else "en"
    
    if not os.path.exists(path):
        print(json.dumps({"error": "File not found"}, ensure_ascii=False))
        sys.exit(1)
    
    try:
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments, info = model.transcribe(path, beam_size=5, language=lang if lang else None, vad_filter=True)
        
        texts = []
        segment_info = []
        for seg in segments:
            if seg.text.strip():
                texts.append(seg.text.strip())
                segment_info.append({
                    "start": round(seg.start, 1),
                    "end": round(seg.end, 1),
                    "text": seg.text.strip()
                })
        
        result = {
            "status": "success",
            "text": " ".join(texts),
            "language": info.language or lang or "en",
            "segments": len(texts),
            "duration": round(info.duration, 1) if info.duration else 0,
            "model": "faster-whisper-tiny-on-demand"
        }
        
        print(json.dumps(result, ensure_ascii=False))
        
    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e), "traceback": __import__('traceback').format_exc()}, ensure_ascii=False))
        sys.exit(1)

if __name__ == "__main__":
    main()
