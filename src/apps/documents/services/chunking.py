"""Har bir sahifani alohida, ustma-ust tushadigan bo'laklarga ajratish."""

from dataclasses import dataclass

from django.conf import settings

_SENTENCE_END = (".", "!", "?", "…", ";")


@dataclass(frozen=True)
class PageChunk:
    page: int
    order: int
    text: str


def chunk_pages(pages: list[str], size: int | None = None, overlap: int | None = None) -> list[PageChunk]:
    size = size or settings.CHUNK_WORDS
    overlap = settings.CHUNK_OVERLAP if overlap is None else overlap
    return [
        PageChunk(page=number, order=order, text=text)
        for number, page in enumerate(pages, start=1)
        for order, text in enumerate(chunk_text(page, size, overlap, settings.CHUNK_MIN_WORDS))
    ]


def chunk_text(text: str, size: int, overlap: int, min_words: int = 30) -> list[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        if len(words) - end < min_words:
            end = len(words)  # qisqa qoldiq alohida bo'lak bo'lmaydi
        else:
            end = _sentence_boundary(words, end, window=min(size // 5, size - overlap - 1))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap
    return chunks


def _sentence_boundary(words: list[str], end: int, window: int) -> int:
    """`end` dan ko'pi bilan `window` so'z orqada gap tugagan bo'lsa, chegarani o'sha yerga suradi."""
    for position in range(end, end - window, -1):
        if words[position - 1].endswith(_SENTENCE_END):
            return position
    return end
