"""Smart Skill: voice_pipeline.

Interface-only STT/TTS skill. Placeholders avoid heavy model downloads.
"""
from __future__ import annotations

import os
from typing import Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class VoicePipelineSkill(SmartSkill):
    metadata = SkillMetadata(
        name="voice_pipeline",
        version="2.0.0",
        description="Interface-only STT + TTS placeholders",
        capabilities=["stt", "tts", "voice"],
    )

    def transcribe(self, audio_path: str, language: Optional[str] = None) -> SkillResult:
        """Placeholder transcription returning duration-ish metadata."""
        def _op() -> Dict[str, Any]:
            path = str(audio_path)
            duration_ms = 0.0
            if os.path.isfile(path):
                try:
                    size = os.path.getsize(path)
                    duration_ms = float(size) / 16000.0 * 1000.0
                except Exception:
                    duration_ms = 0.0
            return {
                "text": f"{' '.join(path.split(os.sep))}",
                "language": language,
                "duration_ms": round(duration_ms, 3),
                "placeholder": True,
            }

        return self._execute_with_retry("transcribe", _op)

    def synthesize(self, text: str, output_path: Optional[str] = None) -> SkillResult:
        """Placeholder synthesis returning the requested output metadata."""
        def _op() -> Dict[str, Any]:
            out = str(output_path) if output_path else ""
            return {
                "text": str(text)[:120],
                "output_path": out or "output.wav",
                "placeholder": True,
            }

        return self._execute_with_retry("synthesize", _op)
