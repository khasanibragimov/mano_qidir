import pytest

from apps.search.scoring import cosine_percent, logit_percent, rrf


def test_rrf_ikkala_royxatda_borini_yuqoriga_chiqaradi():
    assert rrf([[1, 2, 3], [4, 2, 5]], k=60)[0] == 2


def test_rrf_tartibi_va_qiymati():
    assert rrf([[7, 8], []], k=60) == [7, 8]
    assert rrf([[], []], k=60) == []


@pytest.mark.parametrize("logit,expected", [(0, 50), (-1000, 0), (1000, 100), (2.2, 90)])
def test_sigmoid_foizi(logit, expected):
    assert logit_percent(logit) == expected


@pytest.mark.parametrize("cosine,expected", [(0.5, 0), (0.70, 0), (0.825, 50), (0.95, 100), (1.0, 100)])
def test_cosine_foizi(cosine, expected):
    assert cosine_percent(cosine) == expected
