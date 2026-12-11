"""Matn → vektor. Model jarayonda bir marta, birinchi murojaatda yuklanadi."""

import logging
import threading
from functools import cache

import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)

BATCH_SIZE = 32
# Tokenizer'lar bir nechta oqimdan bir vaqtda chaqirilishga mo'ljallanmagan
_lock = threading.RLock()


@cache
def _load_embedder():
    from sentence_transformers import SentenceTransformer

    logger.info("Embedding modeli yuklanmoqda: %s", settings.EMBEDDING_MODEL)
    return SentenceTransformer(settings.EMBEDDING_MODEL, device=settings.DEVICE)


def _encode(texts: list[str]) -> np.ndarray:
    with _lock:
        vectors = _load_embedder().encode(
            texts, batch_size=BATCH_SIZE, normalize_embeddings=True, show_progress_bar=False
        )
    return np.asarray(vectors, dtype=np.float32)


def encode_passages(texts: list[str], on_progress=None) -> np.ndarray:
    """e5 modeli hujjat bo'laklari uchun "passage: " prefiksini talab qiladi."""
    batches = []
    for start in range(0, len(texts), BATCH_SIZE):
        batches.append(_encode([f"passage: {text}" for text in texts[start : start + BATCH_SIZE]]))
        if on_progress:
            on_progress(min(start + BATCH_SIZE, len(texts)), len(texts))
    return np.vstack(batches)


def encode_query(text: str) -> np.ndarray:
    """e5 modeli so'rov uchun "query: " prefiksini talab qiladi."""
    return _encode([f"query: {text}"])[0]
