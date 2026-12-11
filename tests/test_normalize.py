import pytest

from apps.documents.services.normalize import keyword_tokens, normalize, tokenize


@pytest.mark.parametrize(
    "variant", ["oʻzbek", "o'zbek", "o’zbek", "o‘zbek", "o`zbek", "oʼzbek", "o´zbek", "O‘ZBEK", "ўзбек"]
)
def test_apostrof_variantlari(variant):
    assert normalize(variant) == "o'zbek"


@pytest.mark.parametrize(
    "cyrillic,latin",
    [
        ("иш ҳақи", "ish haqi"),
        ("ўқиш", "o'qish"),
        ("Ғазал", "g'azal"),
        ("чет эл", "chet el"),
        ("ер", "yer"),
        ("поезд", "poyezd"),
        ("мен кетдим", "men ketdim"),
        ("жамият", "jamiyat"),
        ("ёш юрт", "yosh yurt"),
        ("цирк", "tsirk"),
        ("маъно", "ma'no"),
        ("МЕҲНАТ ШАРТНОМАСИ", "mehnat shartnomasi"),
    ],
)
def test_kirill_lotinga(cyrillic, latin):
    assert normalize(cyrillic) == latin


def test_boshliqlar_va_ligaturalar():
    assert normalize("  ish \n\t haqi ﬁ ") == "ish haqi fi"


def test_tokenize():
    assert tokenize(normalize("O‘qish — 12-modda, ma'no!")) == ["o'qish", "12", "modda", "ma'no"]


def test_keyword_tokens_ozak_va_yordamchi_sozlar():
    # Qo'shimchalar farq qilsa ham bir xil o'zak chiqadi, savol/yordamchi so'zlar tashlanadi
    assert keyword_tokens("ish haqi qanday hisoblanadi") == ["ish", "haqi", "hisobl"]
    assert keyword_tokens("hisoblash va 12-modda uchun") == ["hisobl", "12", "modda"]
    assert keyword_tokens("qanday qilib") == []
