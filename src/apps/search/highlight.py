"""So'rovga mos so'zlarni <mark> bilan ajratish. Natija — xavfsiz (escape qilingan) HTML."""

import re
from html import escape

from apps.documents.services.normalize import STOPWORDS, normalize, tokenize

SNIPPET_CHARS = 300
STEM = 5  # so'z o'zagi sifatida birinchi 5 harf olinadi
_WORD = re.compile(r"[^\W_]+(?:['ʻʼ‘’`´][^\W_]+)*")


def make_snippet(text: str, query: str, size: int = SNIPPET_CHARS) -> str:
    stems = {token[:STEM] for token in tokenize(normalize(query)) if len(token) >= 3 and token not in STOPWORDS}
    matches = [m.span() for m in _WORD.finditer(text) if _is_match(m.group(), stems)]
    start, end = _best_window(text, matches, size)

    parts, position = [], start
    for left, right in matches:
        if start <= left and right <= end:
            parts += [escape(text[position:left]), "<mark>", escape(text[left:right]), "</mark>"]
            position = right
    parts.append(escape(text[position:end]))
    return ("… " if start > 0 else "") + "".join(parts).strip() + (" …" if end < len(text) else "")


def _is_match(word: str, stems: set[str]) -> bool:
    word = normalize(word)
    # 3 harfli so'z ("ish") "ishonch"ga ham mos kelmasligi uchun to'liq solishtiriladi
    return any(word == stem if len(stem) < 4 else word.startswith(stem) for stem in stems)


def _best_window(text: str, matches: list[tuple[int, int]], size: int) -> tuple[int, int]:
    if len(text) <= size:
        return 0, len(text)
    start = 0
    if matches:
        best = max(matches, key=lambda m: sum(m[0] <= left and right <= m[0] + size - 60 for left, right in matches))
        start = min(max(best[0] - 60, 0), len(text) - size)
    end = start + size
    # So'z o'rtasidan kesilmasin
    if start > 0:
        start = text.find(" ", start) + 1 or start
    if end < len(text):
        space = text.rfind(" ", start, end)
        end = space if space > start else end
    return start, end
