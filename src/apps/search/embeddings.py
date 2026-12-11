"""ML modellar: har biri jarayonda bir marta yuklanadi. Og'ir importlar faqat kerak bo'lganda bajariladi."""

import logging
import threading
from functools import cache

import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)

BATCH_SIZE = 32
RERANK_BATCH_SIZE = 8
# Tokenizer'lar bir nechta oqimdan bir vaqtda chaqirilishga mo'ljallanmagan
_lock = threading.RLock()


@cache
def _load_embedder():
    from sentence_transformers import SentenceTransformer

    logger.info("Embedding modeli yuklanmoqda: %s", settings.EMBEDDING_MODEL)
    return SentenceTransformer(settings.EMBEDDING_MODEL, device=settings.DEVICE)


@cache
def _load_reranker():
    from sentence_transformers import CrossEncoder

    logger.info("Reranker yuklanmoqda: %s", settings.RERANKER_MODEL)
    return CrossEncoder(settings.RERANKER_MODEL, max_length=settings.RERANK_MAX_TOKENS, device=settings.DEVICE)


def preload() -> None:
    with _lock:
        _load_embedder()
        if settings.RERANKER_ENABLED:
            _load_reranker()
    logger.info("Modellar tayyor")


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


def rerank_logits(query: str, passages: list[str]) -> np.ndarray:
    """Cross-encoder bahosi. Identity: sigmoid kutubxonada emas, scoring.py da bir marta qo'llanadi."""
    from torch.nn import Identity

    with _lock:
        scores = _load_reranker().predict(
            [(query, passage) for passage in passages],
            batch_size=RERANK_BATCH_SIZE,
            activation_fn=Identity(),
            show_progress_bar=False,
        )
    return np.asarray(scores, dtype=np.float32)
