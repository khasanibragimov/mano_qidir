import pytest

from apps.documents.services.normalize import normalize, tokenize


@pytest.mark.parametrize("variant", ["oʻzbek", "o'zbek", "o’zbek", "o‘zbek", "o`zbek", "oʼzbek", "o´zbek", "O‘ZBEK", "ўзбек"])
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
