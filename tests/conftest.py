import pymupdf
import pytest


@pytest.fixture(autouse=True)
def media_root(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


@pytest.fixture
def make_pdf():
    """Har bir matn alohida sahifa bo'ladigan PDF baytlarini qaytaradi."""

    def _make(pages, **save_kwargs):
        doc = pymupdf.open()
        for text in pages:
            page = doc.new_page()
            if text:
                page.insert_htmlbox(pymupdf.Rect(50, 50, 550, 800), text)
        return doc.tobytes(**save_kwargs)

    return _make


@pytest.fixture
def fake_models(monkeypatch):
    import fakes

    from apps.search import embeddings, reranker

    monkeypatch.setattr(embeddings, "encode_passages", fakes.encode_passages)
    monkeypatch.setattr(embeddings, "encode_query", fakes.encode_query)
    monkeypatch.setattr(reranker, "rerank_logits", fakes.rerank_logits)


@pytest.fixture
def add_document(db, fake_models, make_pdf):
    """Hujjatni yuklab, to'liq indekslab beradi."""
    import hashlib

    from django.core.files.base import ContentFile

    from apps.documents.models import Document
    from apps.documents.services.indexer import index_document

    def _add(name, pages):
        data = make_pdf(pages)
        document = Document.objects.create(
            file=ContentFile(data, name=name), original_name=name, sha256=hashlib.sha256(data).hexdigest()
        )
        index_document(document)
        document.refresh_from_db()
        return document

    return _add
