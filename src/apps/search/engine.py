"""Gibrid qidiruv: embedding + BM25 → RRF → reranker. Indeks xotirada saqlanadi."""

import logging
import threading
from dataclasses import dataclass, field

import numpy as np
from django.conf import settings
from rank_bm25 import BM25Okapi

from apps.documents.models import Chunk, Document, IndexState
from apps.documents.services.normalize import keyword_tokens, normalize

from . import embeddings, reranker
from .scoring import cosine_percent, logit_percent, rrf

logger = logging.getLogger(__name__)

LOW_SCORE = 10  # bundan past foizli natija "kam o'xshash" deb belgilanadi


@dataclass(frozen=True)
class Result:
    chunk: Chunk
    score: int  # 0–100

    @property
    def low(self) -> bool:
        return self.score < LOW_SCORE


@dataclass(frozen=True)
class _Index:
    """Bazaning bitta versiyasiga mos, o'zgarmas indeks. Qatorlar hamma massivda bir xil tartibda."""

    version: int = -1
    chunk_ids: list[int] = field(default_factory=list)
    document_ids: np.ndarray = field(default_factory=lambda: np.empty(0, dtype=np.int64))
    matrix: np.ndarray = field(default_factory=lambda: np.empty((0, 0), dtype=np.float32))
    bm25: BM25Okapi | None = None

    @classmethod
    def load(cls, version: int) -> "_Index":
        rows = list(
            Chunk.objects.filter(document__status=Document.Status.READY).values_list(
                "id", "document_id", "text_norm", "embedding"
            )
        )
        if not rows:
            return cls(version=version)
        return cls(
            version=version,
            chunk_ids=[row[0] for row in rows],
            document_ids=np.array([row[1] for row in rows]),
            matrix=np.frombuffer(b"".join(row[3] for row in rows), dtype=np.float32).reshape(len(rows), -1),
            bm25=BM25Okapi([keyword_tokens(row[2]) for row in rows]),
        )


class SearchEngine:
    def __init__(self):
        self._index = _Index()
        self._lock = threading.Lock()

    def _current_index(self) -> _Index:
        with self._lock:
            # Versiya yuklashdan oldin o'qiladi: shu orada o'zgarsa, keyingi qidiruvda yana yuklanadi
            version = IndexState.current()
            if self._index.version != version:
                self._index = _Index.load(version)
            return self._index

    def search(
        self,
        query: str,
        document_ids: list[int] | None = None,
        use_bm25: bool = True,
        use_reranker: bool | None = None,
        rrf_order: bool = False,
    ) -> list[Result]:
        """`use_*` va `rrf_order` faqat scripts/evaluate.py da usullarni taqqoslash uchun o'zgartiriladi."""
        if use_reranker is None:
            use_reranker = settings.RERANKER_ENABLED
        index = self._current_index()
        rows = np.arange(len(index.chunk_ids))
        if document_ids is not None:
            rows = rows[np.isin(index.document_ids, document_ids)]
        query_norm = normalize(query)
        if not len(rows) or not query_norm:
            return []

        cosine = index.matrix @ embeddings.encode_query(query_norm)
        rankings = [_top(cosine, rows)]
        if use_bm25:
            bm25_scores = index.bm25.get_scores(keyword_tokens(query_norm))
            rankings.append(_top(bm25_scores, rows[bm25_scores[rows] > 0]))
        fused = rrf(rankings, k=settings.RRF_K)[: settings.RERANK_TOP_K]

        # Bo'lak shu orada o'chirilgan bo'lishi mumkin, shuning uchun mavjudlari olinadi
        chunks = Chunk.objects.select_related("document").in_bulk([index.chunk_ids[row] for row in fused])
        found = [(row, chunks[index.chunk_ids[row]]) for row in fused if index.chunk_ids[row] in chunks]
        if not found:
            return []

        if use_reranker:
            raw = reranker.rerank_logits(query_norm, [chunk.text_norm for _, chunk in found])
            to_percent = logit_percent
        else:
            raw = np.array([cosine[row] for row, _ in found])
            to_percent = cosine_percent
        order = range(len(found)) if rrf_order else np.argsort(-raw, kind="stable")
        return _unique_pages([Result(found[i][1], to_percent(float(raw[i]))) for i in order])


def _top(scores: np.ndarray, rows: np.ndarray) -> list[int]:
    """`rows` ichidan bali eng yuqori qatorlar, kamayish tartibida."""
    order = np.argsort(-scores[rows], kind="stable")[: settings.RETRIEVE_TOP_K]
    return rows[order].tolist()


def _unique_pages(results: list[Result]) -> list[Result]:
    """Ustma-ust tushgan bo'laklar sababli bitta sahifa bir necha marta chiqmasligi uchun eng yaxshisi qoladi."""
    best: dict[tuple[int, int], Result] = {}
    for result in results:
        best.setdefault((result.chunk.document_id, result.chunk.page), result)
    return list(best.values())[: settings.RESULTS_TOP_K]


search_engine = SearchEngine()


def preload() -> None:
    """Modellarni oldindan yuklaydi, birinchi qidiruv buni kutib qolmasligi uchun."""
    embeddings.encode_query("tayyorlik")
    if settings.RERANKER_ENABLED:
        reranker.get_reranker()
    logger.info("Modellar tayyor")
