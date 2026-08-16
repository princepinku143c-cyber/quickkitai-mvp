#!/usr/bin/env python3
"""
QuickKitAI Fast TTS — generates Hindi voice (MadhurNeural).
Usage:
  python3 tts_fast.py "text" [rate] [out_path]
  python3 tts_fast.py -f textfile.txt [+60%] [out.ogg]
Rate accepts edge-tts style (+60%) OR multiplier (1.10x / 1.5x).
Always outputs .ogg for Telegram voice bubble.
"""
import asyncio, sys, os, re
import edge_tts

VOICE = "hi-IN-MadhurNeural"
DEFAULT_RATE = "+0%"  # Natural speed (user wants actual, not fast/slow)
OUT_DIR = os.path.join(os.path.dirname(__file__), "audio_cache")

def normalize_rate(rate: str) -> str:
    """Convert '1.10x' -> '+10%', '2x' -> '+100%', or pass through '+60%'."""
    if rate.startswith("+"):
        return rate
    m = re.match(r"^(\d+(?:\.\d+)?)x$", rate.strip().lower())
    if m:
        mult = float(m.group(1))
        pct = int(round((mult - 1) * 100))
        return f"+{pct}%" if pct >= 0 else f"{pct}%"
    return rate

async def main():
    args = sys.argv[1:]
    # Parse: -f file [rate] [out] OR text [rate] [out]
    if args and args[0] == "-f" and len(args) > 1:
        with open(args[1]) as f:
            text = f.read()
        rate = normalize_rate(args[2]) if len(args) > 2 else DEFAULT_RATE
        out = args[3] if len(args) > 3 else os.path.join(OUT_DIR, "tts_out.ogg")
    else:
        text = args[0] if args else "टेस्ट"
        rate = normalize_rate(args[1]) if len(args) > 1 else DEFAULT_RATE
        out = args[2] if len(args) > 2 else os.path.join(OUT_DIR, "tts_out.ogg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    comm = edge_tts.Communicate(text, VOICE, rate=rate)
    await comm.save(out)
    print(out)

if __name__ == "__main__":
    asyncio.run(main())