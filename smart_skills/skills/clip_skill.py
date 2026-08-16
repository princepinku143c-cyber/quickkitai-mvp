"""Smart Skill: clip.

Hash-based vision/text embeddings for lightweight vision-language matching.
No CLIP weights are downloaded.
"""
from __future__ import annotations

import hashlib
import math
import os
from typing import Any, Dict, List, Optional, Union

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class CLIPSkill(SmartSkill):
    metadata = SkillMetadata(
        name="clip",
        version="2.0.0",
        description="Hash-based vision-language matching without model downloads",
        capabilities=["vision", "text-image", "embeddings"],
        dependencies=[],
    )

    def __init__(self) -> None:
        super().__init__()
        self._text_corpus: List[str] = []
        self._text_embeddings: List[List[float]] = []
        self._image_embeddings: List[Dict[str, Any]] = []

    def embed_text(self, text: str) -> SkillResult:
        """Create a deterministic hash-based text embedding."""
        def _op() -> Dict[str, Any]:
            raw = str(text).encode("utf-8")
            digest = hashlib.sha256(raw).digest()
            dim = 64
            values = [(digest[i % len(digest)] / 255.0) for i in range(dim)]
            norm = math.sqrt(sum(v * v for v in values)) or 1.0
            vector = [v / norm for v in values]
            self._text_embeddings.append(vector)
            self._text_corpus.append(str(text))
            return {"text": str(text), "dim": len(vector), "cached": len(self._text_embeddings)}

        return self._execute_with_retry("embed_text", _op)

    def embed_image(self, image_path_or_bytes: Union[str, bytes]) -> SkillResult:
        """Create a deterministic hash-based image embedding from path or bytes."""
        def _op() -> Dict[str, Any]:
            if isinstance(image_path_or_bytes, bytes):
                raw = bytes(image_path_or_bytes)
            else:
                path = str(image_path_or_bytes)
                if os.path.isfile(path):
                    with open(path, "rb") as f:
                        raw = f.read(8192)
                else:
                    raw = path.encode("utf-8")
            digest = hashlib.sha256(raw).digest()
            dim = 64
            values = [(digest[i % len(digest)] / 255.0) for i in range(dim)]
            norm = math.sqrt(sum(v * v for v in values)) or 1.0
            vector = [v / norm for v in values]
            item = {"source": str(image_path_or_bytes), "vector": vector, "dim": len(vector)}
            self._image_embeddings.append(item)
            return item

        return self._execute_with_retry("embed_image", _op)

    def match(self, text: str, image_embeddings: List[List[float]], top_k: int = 3) -> SkillResult:
        """Score text embedding against provided image embedding vectors."""

        def _op() -> Dict[str, Any]:
            if not self._text_embeddings:
                self.embed_text(text)
                text_vector = self._text_embeddings[-1]
            else:
                text_vector = self._text_embeddings[-1]
            k = max(1, int(top_k))
            scored = []
            for idx, img in enumerate(list(image_embeddings)[:k]):
                score = sum(a * b for a, b in zip(text_vector, img)) if img else 0.0
                scored.append({"rank": idx + 1, "score": round(float(score), 6), "index": idx})
            scored.sort(key=lambda x: x["score"], reverse=True)
            return {"text": str(text)[:80], "matches": scored[:k]}

        return self._execute_with_retry("match", _op)
