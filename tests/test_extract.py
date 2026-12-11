import shutil

import pytest

from apps.documents.services import extract
from apps.documents.services.extract import ExtractError, clean_pages, extract_pages


def write(tmp_path, data):
    path = tmp_path / "x.pdf"
    path.write_bytes(data)
    return path


def test_matn_sahifa_boyicha_ajraladi(tmp_path, make_pdf):
    pages = extract_pages(write(tmp_path, make_pdf(["Birinchi sahifa matni", "", "Uchinchi sahifa oʻzbekcha"])))
    assert len(pages) == 3
    assert "Birinchi" in pages[0] and pages[1] == "" and "oʻzbekcha" in pages[2]


def test_buzuq_pdf(tmp_path):
    with pytest.raises(ExtractError, match="PDF ochilmadi"):
        extract_pages(write(tmp_path, b"%PDF-1.4 buzuq"))


def test_parolli_pdf(tmp_path, make_pdf):
    import pymupdf

    data = make_pdf(["sir"], encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="1", owner_pw="2")
    with pytest.raises(ExtractError, match="parol"):
        extract_pages(write(tmp_path, data))


def test_bogin_kochishi_birlashadi():
    assert clean_pages(["ish haqini hisob-\nlash tartibi"]) == ["ish haqini hisoblash tartibi"]
    assert clean_pages(["O‘RQ-\n637-son qonun"]) == ["O‘RQ- 637-son qonun"]


def test_takroriy_sarlavha_va_sahifa_raqami_tozalanadi():
    pages = [f"Mehnat kodeksi\nMatn {w} haqida\n{n}" for n, w in enumerate(["bir", "ikki", "uch", "tort"], 1)]
    assert clean_pages(pages) == ["Matn bir haqida", "Matn ikki haqida", "Matn uch haqida", "Matn tort haqida"]


def test_bir_xil_sahifalar_butunlay_ochib_ketmaydi():
    assert clean_pages(["Bir xil matn"] * 5) == ["Bir xil matn"] * 5


def test_matni_yoq_sahifa_ocr_ga_yuboriladi(tmp_path, make_pdf, settings, monkeypatch):
    settings.OCR_ENABLED = True
    monkeypatch.setattr(extract, "_ocr_page", lambda page: "OCR orqali o'qilgan matn")
    pages = extract_pages(write(tmp_path, make_pdf(["Bu sahifada yetarlicha oddiy matn bor", ""])))
    assert "oddiy matn" in pages[0] and pages[1] == "OCR orqali o'qilgan matn"


def test_ocr_ochirilgan(tmp_path, make_pdf, settings, monkeypatch):
    settings.OCR_ENABLED = False
    monkeypatch.setattr(extract, "_ocr_page", lambda page: pytest.fail("OCR chaqirilmasligi kerak"))
    assert extract_pages(write(tmp_path, make_pdf([""]))) == [""]


@pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract o'rnatilmagan")
def test_haqiqiy_ocr(tmp_path, make_pdf):
    import pymupdf

    src = pymupdf.open(stream=make_pdf(["<p style='font-size:24px'>Mehnat shartnomasi tuziladi</p>"]))
    scan = pymupdf.open()
    scan.new_page().insert_image(pymupdf.Rect(0, 0, 595, 842), pixmap=src[0].get_pixmap(dpi=200))
    assert "Mehnat" in extract_pages(write(tmp_path, scan.tobytes()))[0]
