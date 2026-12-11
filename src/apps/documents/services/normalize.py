"""Matn va so'rovni yagona ko'rinishga keltirish: kichik lotin harflari va bitta turdagi apostrof."""

import re
import unicodedata

_APOSTROPHES = dict.fromkeys(map(ord, "ʻʼʹ‘’‛`´′＇"), "'")

_CYRILLIC = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i",
    "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "'", "ы": "i", "ь": "",
    "э": "e", "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h",
}  # fmt: skip
_CYRILLIC_TABLE = str.maketrans(_CYRILLIC)

# So'z boshida va unlidan keyin kirill "е" harfi "ye" deb o'qiladi: ер → yer, поезд → poyezd
_YE = re.compile(r"(?<![^\W\d_])е|(?<=[аеёиоуўэюя])е")


def normalize(text: str) -> str:
    text = text.translate(_APOSTROPHES)  # NFKC dan oldin: u "´" ni bo'shliq + aksentga ajratadi
    text = unicodedata.normalize("NFKC", text).lower()
    text = _YE.sub("ye", text).translate(_CYRILLIC_TABLE)
    return re.sub(r"\s+", " ", text).strip()


_TOKEN = re.compile(r"[^\W_]+(?:'[^\W_]+)*")


def tokenize(normalized: str) -> list[str]:
    return _TOKEN.findall(normalized)


# Ma'no bermaydigan, deyarli har sahifada uchraydigan so'zlar: BM25 ularga qarab adashmasligi uchun
_STOPWORDS = frozenset(
    "va yoki yoxud hamda ham bilan uchun bu shu u o'sha ushbu esa agar lekin ammo bo'lsa bo'ladi bo'lgan bo'lishi "
    "qilish qilib qiladi mumkin kerak lozim qanday qanaqa qancha qachon qayer qayerda qaysi necha nima nega kim "
    "kimga nimaga bormi bo'ladimi mumkinmi kerakmi har bir hech haqida to'g'risida bo'yicha kabi".split()
)
_STEM = 6  # o'zbek tili qo'shimchali: "hisoblash"/"hisoblanadi" → "hisobl"


def keyword_tokens(normalized: str) -> list[str]:
    """BM25 uchun so'zlar: yordamchi so'zlarsiz, o'zak o'rniga birinchi 6 harf."""
    return [token[:_STEM] for token in tokenize(normalized) if token not in _STOPWORDS]
