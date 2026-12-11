import pytest

from apps.documents.management.commands.run_indexer import Command
from apps.documents.models import Chunk, Document, IndexState
from apps.documents.services import indexer

pytestmark = pytest.mark.django_db


def test_hujjat_tayyor_boladi(add_document):
    before = IndexState.current()
    doc = add_document("a.pdf", ["Birinchi sahifadagi matn", "Ikkinchi sahifadagi oʻqish"])
    assert (doc.status, doc.page_count, doc.progress) == ("ready", 2, 100)
    assert doc.indexed_at
    assert list(doc.chunks.values_list("page", flat=True)) == [1, 2]
    second = doc.chunks.get(page=2)
    assert "oʻqish" in second.text and "o'qish" in second.text_norm
    assert len(second.embedding) == 256 * 4
    assert IndexState.current() == before + 1


def test_matnsiz_pdf_xato(add_document, settings):
    settings.OCR_ENABLED = False
    doc = add_document("a.pdf", ["", ""])
    assert doc.status == "failed" and "Matn topilmadi" in doc.error


def test_kutilmagan_xato(add_document, monkeypatch):
    monkeypatch.setattr(indexer, "extract_pages", lambda *a, **k: 1 / 0)
    doc = add_document("a.pdf", ["matn"])
    assert doc.status == "failed" and "division" not in doc.error and doc.error


def test_indekslash_paytida_ochirilgan_hujjat_qayta_tirilmaydi(add_document, monkeypatch):
    original = indexer.chunk_pages

    def delete_then_chunk(pages):
        Document.objects.all().delete()
        return original(pages)

    monkeypatch.setattr(indexer, "chunk_pages", delete_then_chunk)
    with pytest.raises(Document.DoesNotExist):
        add_document("a.pdf", ["Bu sahifada matn bor"])
    assert not Chunk.objects.exists()


def test_worker_navbatdagilarni_bajaradi_va_uzilganini_tiklaydi(add_document):
    doc = add_document("a.pdf", ["Bu sahifada matn bor"])
    Document.objects.update(status="processing")
    command = Command()
    command.recover_interrupted()
    assert Document.objects.get().status == "pending"
    assert command.process_next() is True
    doc.refresh_from_db()
    assert doc.status == "ready" and doc.chunks.count() == 1
    assert command.process_next() is False
