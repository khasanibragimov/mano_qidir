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
