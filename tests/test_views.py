from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.documents.models import Chunk, Document, IndexState

pytestmark = pytest.mark.django_db


def upload(client, *files):
    return client.post("/documents/upload/", {"files": list(files)})


def pdf(name, data):
    return SimpleUploadedFile(name, data, content_type="application/pdf")


def test_bir_nechta_pdf_yuklanadi(client, make_pdf):
    response = upload(client, pdf("a.pdf", make_pdf(["bir"])), pdf("b.pdf", make_pdf(["ikki"])))
    assert response.status_code == 201
    assert Document.objects.filter(status="pending").count() == 2
    rows = client.get("/api/documents/").json()["documents"]
    assert {row["name"] for row in rows} == {"a.pdf", "b.pdf"}
    assert rows[0]["status_label"] == "Kutilmoqda"


@pytest.mark.parametrize("name,data", [("a.txt", b"%PDF-1.4"), ("a.pdf", b"salom"), ("a.pdf", b"")])
def test_pdf_bolmagan_fayl_rad_etiladi(client, name, data):
    response = upload(client, pdf(name, data))
    assert response.status_code == 400
    assert response.json()["errors"][0]["name"] == name
    assert not Document.objects.exists()


def test_yaroqsiz_fayl_yaroqlisiga_xalal_bermaydi(client, make_pdf):
    response = upload(client, pdf("x.txt", b"x"), pdf("a.pdf", make_pdf(["bir"])))
    assert response.status_code == 201
    assert len(response.json()["errors"]) == 1
    assert Document.objects.count() == 1


def test_katta_fayl_rad_etiladi(client, settings):
    settings.MAX_UPLOAD_MB = 0
    assert upload(client, pdf("a.pdf", b"%PDF-1.4")).status_code == 400


def test_fayl_tanlanmagan(client):
    assert client.post("/documents/upload/").status_code == 400


def test_dublikat_ikki_marta_yuklanmaydi(client, make_pdf):
    data = make_pdf(["bir"])
    upload(client, pdf("a.pdf", data))
    response = upload(client, pdf("nusxa.pdf", data))
    assert response.status_code == 400
    assert "avval yuklangan" in response.json()["errors"][0]["error"]
    assert Document.objects.count() == 1


def test_xato_bolgan_hujjat_qayta_yuklansa_navbatga_qaytadi(client, make_pdf):
    data = make_pdf(["bir"])
    upload(client, pdf("a.pdf", data))
    Document.objects.update(status="failed", error="x")
    assert upload(client, pdf("a.pdf", data)).status_code == 201
    doc = Document.objects.get()
    assert (doc.status, doc.error) == ("pending", "")


def test_ochirish_bolaklar_fayl_va_indeksni_yangilaydi(client, make_pdf, django_capture_on_commit_callbacks):
    upload(client, pdf("a.pdf", make_pdf(["bir"])))
    doc = Document.objects.get()
    Chunk.objects.create(document=doc, page=1, order=0, text="a", text_norm="a", embedding=b"")
    path, version = Path(doc.file.path), IndexState.current()
    assert path.exists()
    with django_capture_on_commit_callbacks(execute=True):
        assert client.post(f"/documents/{doc.pk}/delete/").status_code == 200
    assert not Document.objects.exists() and not Chunk.objects.exists()
    assert not path.exists()
    assert IndexState.current() == version + 1


def test_ochirish_get_bilan_ishlamaydi(client):
    assert client.get("/documents/1/delete/").status_code == 405
    assert client.post("/documents/1/delete/").status_code == 404


def test_csrf_tokensiz_yuklab_bolmaydi(make_pdf):
    from django.test import Client

    assert upload(Client(enforce_csrf_checks=True), pdf("a.pdf", make_pdf(["bir"]))).status_code == 403


def test_media_fayl_ochiladi(client, make_pdf):
    upload(client, pdf("Mehnat kodeksi (o‘zb).pdf", make_pdf(["bir"])))
    response = client.get(Document.objects.get().file.url)
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"


def test_asosiy_sahifa(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "ma'no bo'yicha qidiruv" in response.content.decode()
    assert "csrftoken" in response.cookies
