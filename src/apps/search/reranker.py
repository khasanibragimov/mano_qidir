"""Cross-encoder reranker: so'rov va parchani birga o'qib, moslik bahosini (logit) beradi.

Qidiruv vaqtining deyarli hammasi shu yerda o'tadi, shuning uchun model int8 ga kvantlangan ONNX
variantida ishlaydi va juftliklar yadrolar bo'yicha parallel baholanadi.
"""

import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property
from pathlib import Path

import numpy as np
from django.conf import settings

from .model_files import RERANKER_WEIGHTS, local_path

logger = logging.getLogger(__name__)


class Reranker:
    def __init__(self):
        import onnxruntime
        from tokenizers import Tokenizer

        logger.info("Reranker yuklanmoqda: %s", settings.RERANKER_MODEL)
        path = Path(local_path(settings.RERANKER_MODEL))
        self._tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        self._tokenizer.enable_truncation(settings.RERANK_MAX_TOKENS, strategy="only_second")
        self._tokenizer.no_padding()

        # Har juftlik bitta yadroda, juftliklar esa parallel: bitta ishni yadrolarga bo'lishdan tezroq
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 1
        self._session = onnxruntime.InferenceSession(
            str(path / RERANKER_WEIGHTS), options, providers=["CPUExecutionProvider"]
        )

    @cached_property
    def _pool(self) -> ThreadPoolExecutor:
        # macOS'da sched_getaffinity yo'q
        cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
        return ThreadPoolExecutor(max_workers=cores, thread_name_prefix="rerank")

    def logits(self, query: str, passages: list[str]) -> np.ndarray:
        encoded = self._tokenizer.encode_batch([(query, passage) for passage in passages])
        return np.fromiter(self._pool.map(self._score, encoded), dtype=np.float32, count=len(encoded))

    def _score(self, encoding) -> float:
        inputs = {
            "input_ids": np.array([encoding.ids], dtype=np.int64),
            "attention_mask": np.array([encoding.attention_mask], dtype=np.int64),
        }
        return self._session.run(None, inputs)[0].item()


_instance: Reranker | None = None
_lock = threading.Lock()


def get_reranker() -> Reranker:
    global _instance
    with _lock:
        if _instance is None:
            _instance = Reranker()
    return _instance


def rerank_logits(query: str, passages: list[str]) -> np.ndarray:
    return get_reranker().logits(query, passages)
