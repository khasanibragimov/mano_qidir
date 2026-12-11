import pytest

from apps.documents.models import Document

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fresh_engine(monkeypatch):
    from apps.search import engine

    monkeypatch.setattr(engine, "search_engine", engine.SearchEngine())


def search(client, q, **params):
    response = client.get("/api/search/", {"q": q, **params})
    assert response.status_code == 200, response.content
    return response.json()["results"]


def test_sinonim_boyicha_topadi(client, add_document):
    doc = add_document("kodeks.pdf", ["Sayyohlik va madaniyat rivoji", "Xodimga maosh hisoblash tartibi", "Yer qonuni"])
    first = search(client, "ish haqi")[0]
    assert (first["document_id"], first["file_name"], first["page"]) == (doc.pk, "kodeks.pdf", 2)
    assert first["open_url"].endswith(".pdf#page=2")
    assert 0 <= first["score"] <= 100


def test_foiz_kamayib_boradi_va_kam_oxshash_belgilanadi(client, add_document):
    add_document("a.pdf", [f"mehnat shartnoma {'boshqa ' * n}" for n in range(1, 6)] + ["umuman aloqasiz narsa"])
    results = search(client, "mehnat shartnoma")
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)
    assert all(r["low"] == (r["score"] < 10) for r in results) and results[-1]["low"]


def test_kopi_bilan_10_ta_va_sahifa_takrorlanmaydi(client, add_document):
    add_document("a.pdf", [f"mehnat haqida {n} sahifa matni" for n in range(15)])
    results = search(client, "mehnat")
    assert len(results) == 10
    assert len({r["page"] for r in results}) == 10


def test_kirill_sorov(client, add_document):
    add_document("a.pdf", ["Yer qonuni haqida", "Mehnat shartnomasi haqida"])
    assert search(client, "меҳнат шартномаси")[0]["page"] == 2


def test_hujjat_filtri(client, add_document):
    add_document("a.pdf", ["mehnat shartnomasi birinchi"])
    b = add_document("b.pdf", ["mehnat shartnomasi ikkinchi"])
    assert {r["document_id"] for r in search(client, "mehnat", docs=str(b.pk))} == {b.pk}
    assert len(search(client, "mehnat")) == 2


def test_ochirilgan_hujjat_chiqmaydi_va_yangisi_korinadi(client, add_document):
    doc = add_document("a.pdf", ["mehnat shartnomasi birinchi"])
    assert search(client, "mehnat")
    doc.delete()
    assert search(client, "mehnat") == []
    add_document("b.pdf", ["mehnat shartnomasi boshqa"])
    assert search(client, "mehnat")[0]["file_name"] == "b.pdf"


def test_tayyor_bolmagan_hujjat_qidirilmaydi(client, add_document):
    add_document("a.pdf", ["mehnat shartnomasi birinchi"])
    Document.objects.update(status="processing")
    assert search(client, "mehnat") == []


def test_rerankersiz_rejim(client, add_document, settings):
    settings.RERANKER_ENABLED = False
    add_document("a.pdf", ["Yer qonuni haqida", "Mehnat shartnomasi haqida"])
    assert search(client, "mehnat shartnomasi")[0]["page"] == 2


@pytest.mark.parametrize("params", [{}, {"q": "   "}, {"q": "a" * 501}, {"q": "ish", "docs": "1,x"}])
def test_notogri_sorov(client, params):
    response = client.get("/api/search/", params)
    assert response.status_code == 400 and response.json()["error"]


def test_bosh_baza(client, fake_models):
    assert search(client, "mehnat") == []


@pytest.mark.model
def test_haqiqiy_model_bilan_sinonim(client, make_pdf, django_db_blocker):
    """Reja misoli: "ish haqi" so'rovi "maosh hisoblash" sahifasini 1-o'ringa chiqaradi."""
    from django.core.files.base import ContentFile

    from apps.documents.services.indexer import index_document

    pages = [
        "Toshkent shahri Oʻzbekistonning poytaxti boʻlib, u yerda koʻplab muzeylar joylashgan.",
        "Xodimlarning maoshi har oyda ishlangan kunlar soniga qarab hisoblab chiqiladi va kartaga oʻtkaziladi.",
        "Yozda havo harorati qirq darajagacha koʻtariladi, yogʻingarchilik deyarli boʻlmaydi.",
    ]
    doc = Document.objects.create(file=ContentFile(make_pdf(pages), name="a.pdf"), original_name="a.pdf", sha256="x")
    index_document(doc)
    doc.refresh_from_db()
    assert doc.status == "ready", doc.error
    results = search(client, "ish haqi qanday hisoblanadi")
    assert results[0]["page"] == 2
    assert results[0]["score"] > results[1]["score"]
