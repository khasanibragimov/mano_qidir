from apps.search.highlight import make_snippet


def test_ozak_boyicha_ajratadi():
    assert make_snippet("Xodimning hisoblash tartibi", "qanday hisoblanadi") == (
        "Xodimning <mark>hisoblash</mark> tartibi"
    )


def test_kirill_sorov_lotin_matn_va_aksincha():
    assert "<mark>shartnomasi</mark>" in make_snippet("Mehnat shartnomasi", "шартнома")
    assert "<mark>Меҳнат</mark>" in make_snippet("Меҳнат шартномаси", "mehnat")


def test_apostrofli_soz():
    assert "<mark>toʻlash</mark>" in make_snippet("Haq toʻlash tartibi", "to'lash")


def test_qisqa_sozlar_ajratilmaydi():
    assert "<mark>" not in make_snippet("va u ish", "va u")


def test_html_xavfsiz():
    out = make_snippet("<script>alert(1)</script> maosh & haq", "maosh script")
    assert "<script>" not in out and "&lt;" in out and "<mark>maosh</mark>" in out


def test_eng_mos_oyna_tanlanadi():
    text = "bosh " * 200 + "mehnat shartnomasi bekor qilinadi " + "oxir " * 200
    out = make_snippet(text, "mehnat shartnomasi")
    assert "<mark>mehnat</mark> <mark>shartnomasi</mark>" in out
    assert out.startswith("… ") and out.endswith(" …")
    assert len(out) < 400


def test_yordamchi_sozlar_ajratilmaydi():
    assert make_snippet("Maosh berilishi mumkin", "maosh qachon mumkin") == "<mark>Maosh</mark> berilishi mumkin"
