"""Bitta hujjatni to'liq indekslash: matn → bo'laklar → embedding → baza."""

import logging

from django.db import transaction
from django.utils import timezone

from apps.search import embeddings

from ..models import Chunk, Document, IndexState
from .chunking import chunk_pages
from .extract import ExtractError, extract_pages
from .normalize import normalize

logger = logging.getLogger(__name__)

EXTRACT_SHARE = 30  # progressning shuncha foizi matn ajratishga, qolgani embeddingga to'g'ri keladi


def index_document(document: Document) -> None:
    update = Document.objects.filter(pk=document.pk).update  # o'chirilgan hujjatni qayta yaratib qo'ymaydi
    update(status=Document.Status.PROCESSING, progress=0, error="")
    try:
        _index(document, update)
    except ExtractError as exc:
        update(status=Document.Status.FAILED, error=str(exc))
    except Exception:
        logger.exception("Hujjatni indekslab bo'lmadi: %s", document)
        update(status=Document.Status.FAILED, error="Kutilmagan xatolik yuz berdi. Faylni qayta yuklab ko'ring")


def _index(document: Document, update) -> None:
    pages = extract_pages(
        document.file.path, on_progress=lambda done, total: update(progress=EXTRACT_SHARE * done // total)
    )
    page_chunks = chunk_pages(pages)
    if not page_chunks:
        raise ExtractError("Matn topilmadi (skanerlangan bo'lishi mumkin)")

    texts = [normalize(chunk.text) for chunk in page_chunks]
    vectors = embeddings.encode_passages(
        texts,
        on_progress=lambda done, total: update(progress=EXTRACT_SHARE + (99 - EXTRACT_SHARE) * done // total),
    )

    with transaction.atomic():
        still_exists = update(
            status=Document.Status.READY, progress=100, page_count=len(pages), indexed_at=timezone.now()
        )
        if not still_exists:
            return
        Chunk.objects.filter(document_id=document.pk).delete()
        Chunk.objects.bulk_create(
            [
                Chunk(
                    document_id=document.pk,
                    page=chunk.page,
                    order=chunk.order,
                    text=chunk.text,
                    text_norm=text,
                    embedding=vector.tobytes(),
                )
                for chunk, text, vector in zip(page_chunks, texts, vectors, strict=True)
            ],
            batch_size=500,
        )
        IndexState.bump()
