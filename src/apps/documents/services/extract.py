"""PDF'dan matnni sahifa bo'yicha ajratib olish va tozalash."""

import io
import logging
import re
from collections import Counter

import pymupdf
import pytesseract
from django.conf import settings
from PIL import Image

logger = logging.getLogger(__name__)

MIN_PAGE_CHARS = 20  # bundan kam matnli sahifa skanerlangan deb hisoblanadi
OCR_LANGUAGES = "uzb+uzb_cyrl"
EDGE_LINES = 2  # sarlavha/kolontitul qidiriladigan yuqori va pastki qatorlar soni


class ExtractError(Exception):
    """Xabari foydalanuvchiga ko'rsatiladi."""


def extract_pages(path, on_progress=None) -> list[str]:
    """Har bir sahifaning tozalangan matni (indeks + 1 = sahifa raqami)."""
    try:
        document = pymupdf.open(path, filetype="pdf")
    except Exception as exc:
        raise ExtractError("PDF ochilmadi: fayl buzilgan bo'lishi mumkin") from exc

    with document:
        if document.needs_pass:
            raise ExtractError("PDF parol bilan himoyalangan")
        if not document.page_count:
            raise ExtractError("PDF ochilmadi: fayl buzilgan bo'lishi mumkin")
        pages = []
        for number, page in enumerate(document, start=1):
            text = page.get_text("text")
            if len(text.strip()) < MIN_PAGE_CHARS and settings.OCR_ENABLED:
                text = _ocr_page(page) or text
            pages.append(text)
            if on_progress:
                on_progress(number, document.page_count)
    return clean_pages(pages)


def _ocr_page(page) -> str:
    if not page.get_images() and not page.get_drawings():
        return ""  # chindan ham bo'sh sahifa
    image = Image.open(io.BytesIO(page.get_pixmap(dpi=300).tobytes("png")))
    try:
        return pytesseract.image_to_string(image, lang=OCR_LANGUAGES)
    except pytesseract.TesseractNotFoundError:
        logger.warning("Tesseract o'rnatilmagan, OCR o'tkazib yuborildi")
    except pytesseract.TesseractError as exc:
        logger.warning("OCR xatosi: %s", exc)
    return ""


def clean_pages(pages: list[str]) -> list[str]:
    split = [[line.strip() for line in page.replace("­", "").splitlines() if line.strip()] for page in pages]
    repeated = _repeated_edge_lines(split)
    return [_clean_page(lines, repeated) for lines in split]


def _line_key(line: str) -> str:
    return re.sub(r"\d+", "#", line.lower())


def _edges(lines: list[str]) -> set[int]:
    return {i for i in range(len(lines)) if i < EDGE_LINES or i >= len(lines) - EDGE_LINES}


def _repeated_edge_lines(pages: list[list[str]]) -> set[str]:
    """Sahifalarning yarmidan ko'pida chetda takrorlanadigan qatorlar (kolontitullar)."""
    if len(pages) < 4:
        return set()
    counts = Counter(key for lines in pages for key in {_line_key(lines[i]) for i in _edges(lines)})
    return {key for key, count in counts.items() if count > len(pages) / 2}


def _clean_page(lines: list[str], repeated: set[str]) -> str:
    edges = _edges(lines)
    kept = [
        line
        for i, line in enumerate(lines)
        if not (i in edges and (_line_key(line) in repeated or re.fullmatch(r"[-–—\s]*\d{1,4}[-–—\s]*", line)))
    ]
    text = "\n".join(kept or lines)
    text = re.sub(r"(?<=[^\W\d_])-\n(?=[^\W\d_])", _join_hyphen, text)
    return re.sub(r"\s+", " ", text).strip()


def _join_hyphen(match: re.Match) -> str:
    # Faqat kichik harf bilan davom etsa bo'g'in ko'chishi; "O'zbekiston-\nRossiya" o'z holicha qoladi
    return "" if match.string[match.end()].islower() else "-"
