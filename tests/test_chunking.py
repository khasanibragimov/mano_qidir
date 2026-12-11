from apps.documents.services.chunking import chunk_pages, chunk_text


def words(n, prefix="w"):
    return " ".join(f"{prefix}{i}" for i in range(n))


def test_sahifa_raqamlari_saqlanadi():
    chunks = chunk_pages([words(40, "a"), "", words(300, "b")], size=100, overlap=20)
    assert {c.page for c in chunks} == {1, 3}
    assert all(c.text.startswith("a") for c in chunks if c.page == 1)
    assert [c.order for c in chunks if c.page == 3] == list(range(len([c for c in chunks if c.page == 3])))


def test_qisqa_sahifa_bitta_bolak():
    assert chunk_text("bitta qisqa gap", size=100, overlap=20) == ["bitta qisqa gap"]


def test_bosh_sahifa_bolak_bermaydi():
    assert chunk_text(" \n ", size=100, overlap=20) == []


def test_ustma_ust_tushish_va_hech_narsa_yoqolmasligi():
    chunks = [c.split() for c in chunk_text(words(500), size=100, overlap=20)]
    for left, right in zip(chunks, chunks[1:]):
        assert left[-20:] == right[:20]
    assert {w for c in chunks for w in c} == set(words(500).split())


def test_chegara_gap_oxiriga_suriladi():
    text = words(90) + ". " + words(60, "x")
    assert chunk_text(text, size=100, overlap=20, min_words=10)[0].endswith("w89.")


def test_qisqa_qoldiq_oldingisiga_qoshiladi():
    assert len(chunk_text(words(115), size=100, overlap=20, min_words=30)) == 1
