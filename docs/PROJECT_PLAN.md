# Ma'noviy qidiruv — o'zbekcha PDF hujjatlar bo'yicha

Django veb-ilovasi. Foydalanuvchi o'zbek tilidagi PDF hujjatlarni yuklaydi, keyin so'z, ibora yoki gap yozib qidiradi. Ilova matnda aynan o'sha so'zlar bo'lmasa ham ma'nosi bo'yicha eng yaqin joylarni topadi. Har bir natijada fayl nomi, sahifa raqami, topilgan matn parchasi va o'xshashlik foizi ko'rsatiladi.

> Misol: "ish haqi qanday hisoblanadi" deb qidirilsa, matnda bu so'zlar bo'lmasa ham "maoshni hisoblash tartibi" yozilgan sahifa topilishi kerak.

---

## 1. Talablar

### Funksional talablar
| # | Talab | Batafsil |
|---|---|---|
| F1 | PDF yuklash | Bir vaqtda bir nechta fayl yuklanadi. Odatda 6–7 ta fayl, har biri 5–100 sahifa |
| F2 | Hujjatlar ro'yxati | Fayl nomi, sahifalar soni, holati va o'chirish tugmasi ko'rinadi |
| F3 | Holat | `Kutilmoqda` → `Indekslanmoqda` → `Tayyor` yoki `Xato`. Sahifa yangilanmasdan o'zi o'zgaradi |
| F4 | Qidiruv | Sahifa markazida qidiruv maydoni. So'z, ibora yoki bitta gap yoziladi |
| F5 | Natijalar | Eng yaqin 10 ta natija, o'xshashlik kamayib borish tartibida |
| F6 | Natija tarkibi | Fayl nomi, sahifa raqami, matn parchasi, o'xshashlik foizi |
| F7 | O'chirish | Hujjat o'chirilsa, uning bo'laklari, fayli va indeksdagi yozuvlari ham o'chadi |

### Nofunksional talablar
- Python + Django
- Pullik API kaliti ishlatilmaydi, faqat ochiq manbali modellar lokal ishlaydi
- Interfeys o'zbek tilida, login shart emas, dizayn oddiy bo'lishi mumkin
- Ishga tushirish bir-ikki buyruq bilan: `docker compose up --build`
- Internetsiz ishlashi uchun modellar Docker image ichiga oldindan yuklanadi
- Linux serverda CPU bilan ishlaydi, GPU talab qilinmaydi

### Qo'shimcha imkoniyatlar (baholashda hisobga olinadi)
- [ ] Natija parchasida so'rovga mos so'zlarni ajratib ko'rsatish
- [ ] "PDF da ochish" tugmasi kerakli sahifaga o'tadi (`/media/docs/x.pdf#page=12`)
- [ ] Qidiruvni tanlangan hujjat(lar) bilan cheklash filtri
- [ ] Kirill yozuvidagi so'rov ham, kirill yozuvidagi hujjat ham ishlaydi
- [ ] Bir xil fayl ikki marta yuklanmaydi (SHA-256 bo'yicha tekshiriladi)
- [ ] Skanerlangan PDF uchun OCR (Tesseract `uzb` + `uzb_cyrl`)
- [ ] Baholash skripti: Recall@10 va MRR

---

## 2. Arxitektura

```
                ┌─────────────────────────── web (Django + gunicorn) ───────────────────────────┐
 Brauzer ──────▶│  Yuklash → Document(status=pending)        Qidiruv:                           │
 (HTML + JS)    │  Ro'yxat / holat (JSON, polling)           1. so'rovni normallashtirish        │
                │                                            2. embedding → cosine top-50        │
                │                                            3. BM25 top-50                      │
                │                                            4. RRF bilan birlashtirish → top-30 │
                │                                            5. reranker → top-10 + foiz         │
                └───────────────────────────────▲───────────────────────────────────────────────┘
                                                │ SQLite (umumiy volume) + IndexState.version
                ┌───────────────────────────────┴── worker (manage.py run_indexer) ─────────────┐
                │  pending hujjatni oladi → PyMuPDF bilan matn → (OCR) → normallashtirish →     │
                │  bo'laklash → passage embedding → Chunk yozadi → status=ready, version += 1   │
                └───────────────────────────────────────────────────────────────────────────────┘
```

**Nima uchun alohida worker konteyner:** indekslash bir necha daqiqa davom etishi mumkin. U veb-so'rovni bloklamasligi va gunicorn worker qayta ishga tushganda yo'qolib ketmasligi kerak. Worker bazadan `pending` holatidagi hujjatlarni o'qib oladi, shuning uchun Celery yoki Redis kerak bo'lmaydi.

**Indeks xotirada:** barcha bo'laklarning embeddinglari bitta `numpy` matritsasiga, BM25 esa xotiradagi obyektga yuklanadi. 7 ta hujjat × 100 sahifa ≈ 3–5 ming bo'lak bo'ladi, bu hajm uchun FAISS shart emas. Web jarayon har bir qidiruvdan oldin `IndexState.version` qiymatini tekshiradi. Qiymat o'zgargan bo'lsa, indeksni qayta yuklaydi.

---

## 3. Texnologiyalar

| Qism | Tanlov | Sabab |
|---|---|---|
| Framework | Django 5 + Django templates + oddiy JS | Frontend uchun build bosqichi kerak emas |
| DB | SQLite (WAL rejimi) | Alohida o'rnatish talab qilmaydi |
| PDF o'qish | PyMuPDF (`fitz`) | Tez ishlaydi, matnni sahifa bo'yicha aniq ajratadi |
| OCR (ixtiyoriy) | `pytesseract` + `tesseract-ocr-uzb`, `-uzb-cyrl` | Faqat matni yo'q sahifalar uchun ishlatiladi |
| Embedding | `intfloat/multilingual-e5-base` (768 o'lcham) | Ko'p tilli, o'zbek tilini tushunadi, CPU da yetarlicha tez |
| Zaxira model | `intfloat/multilingual-e5-small` | Kuchsiz server uchun, `.env` orqali tanlanadi |
| Kalit so'z qidiruvi | `rank_bm25` (BM25Okapi) | Raqam, atama va modda nomlarini aniq topadi |
| Birlashtirish | Reciprocal Rank Fusion, `k=60` | Ikki xil ballni bir shkalaga keltirishni talab qilmaydi |
| Reranker | `BAAI/bge-reranker-v2-m3` | Cross-encoder, sifatni eng ko'p oshiradigan qism |
| Server | gunicorn (1 worker, 4 thread) | Model xotirada bir marta yuklanadi |
| Konteyner | Docker + docker compose | Bir buyruq bilan ishga tushadi |
| Testlar | pytest + pytest-django | |

> **E5 prefikslari:** e5 modelida so'rov `"query: ..."`, hujjat bo'lagi esa `"passage: ..."` prefiksi bilan kodlanishi shart. Prefikssiz qidiruv sifati sezilarli tushadi.

---

## 4. Loyiha tuzilmasi

```
semantic-search-uz/
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── requirements.txt
├── manage.py
├── README.md
├── config/                    # settings, urls, wsgi
├── documents/                 # yuklash, ro'yxat, o'chirish, worker
│   ├── models.py              # Document, Chunk, IndexState
│   ├── views.py
│   ├── services/
│   │   ├── extract.py         # PyMuPDF + OCR fallback
│   │   ├── normalize.py       # apostrof, kirill→lotin, tozalash
│   │   ├── chunking.py        # sahifa ichida bo'laklash
│   │   └── indexer.py         # bitta hujjatni to'liq indekslash
│   └── management/commands/
│       ├── run_indexer.py     # worker sikli
│       └── download_models.py # Docker build paytida modellarni yuklaydi
├── search/
│   ├── engine.py              # SearchEngine: xotiradagi indeks, hybrid, rerank
│   ├── embeddings.py          # model yuklash (singleton), encode_query/passages
│   ├── scoring.py             # RRF, sigmoid, foiz
│   ├── highlight.py
│   └── views.py
├── templates/                 # base.html, index.html
├── static/                    # app.js, style.css
├── scripts/
│   └── evaluate.py            # Recall@10, MRR
├── eval/queries.json          # baholash uchun so'rovlar va kutilgan sahifalar
├── docs/screenshots/
└── tests/
```

---

## 5. Ma'lumotlar modeli

```python
class Document(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Kutilmoqda"
        PROCESSING = "processing", "Indekslanmoqda"
        READY = "ready", "Tayyor"
        FAILED = "failed", "Xato"

    file = models.FileField(upload_to="docs/")
    original_name = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64, unique=True)
    page_count = models.PositiveIntegerField(null=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    progress = models.PositiveSmallIntegerField(default=0)    # 0–100
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    indexed_at = models.DateTimeField(null=True)

class Chunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="chunks")
    page = models.PositiveIntegerField()            # 1 dan boshlanadi
    order = models.PositiveIntegerField()           # sahifa ichidagi tartib
    text = models.TextField()                       # foydalanuvchiga ko'rsatiladigan asl matn
    text_norm = models.TextField()                  # BM25 va embedding uchun normallashtirilgan matn
    embedding = models.BinaryField()                # float32, L2-normallashtirilgan

class IndexState(models.Model):                     # yagona qator
    version = models.PositiveIntegerField(default=0)
```

Hujjat o'chirilganda `post_delete` signali faylni diskdan o'chiradi va `version` qiymatini oshiradi.

---

## 6. Indekslash jarayoni

1. **Ajratib olish:** `fitz.open(path)`, keyin har bir sahifa uchun `page.get_text("text")`. Sahifadagi matn 20 belgidan kam bo'lsa va OCR yoqilgan bo'lsa, sahifa 300 DPI rasmga aylantirilib Tesseract (`uzb+uzb_cyrl`) bilan o'qiladi.
2. **Tozalash:** qator oxiridagi bo'g'in ko'chishi birlashtiriladi (`hisob-\nlash` → `hisoblash`), ortiqcha bo'shliqlar olib tashlanadi, har sahifada takrorlanadigan sarlavha va sahifa raqamlari iloji boricha tozalanadi.
3. **Normallashtirish** (`normalize.py`):
   - `oʻ o' o’ o‘ o\`` hammasi `o'` ga, `gʻ g' g’ g‘` hammasi `g'` ga, tutuq belgisi ham `'` ga keltiriladi
   - Kirill harflari lotinga o'giriladi (`ш→sh`, `ч→ch`, `ў→o'`, `ғ→g'`, `ҳ→h`, `қ→q`, `ё→yo`, `ю→yu`, `я→ya`, `ц→ts`, so'z boshidagi `е→ye`, ...)
   - Kichik harfga o'tkaziladi va Unicode NFC qo'llanadi
   - Shu funksiya so'rovga ham **aynan bir xil** qo'llanadi
4. **Bo'laklash:** har bir sahifa alohida bo'laklanadi, shuning uchun sahifa raqami hech qachon chalkashmaydi. Bo'lak taxminan 220 so'z, qo'shni bo'laklar 50 so'z ustma-ust tushadi. Gap o'rtasida kesmaslik uchun chegara eng yaqin gap oxiriga suriladi. 30 so'zdan qisqa qoldiq oldingi bo'lakka qo'shiladi.
5. **Embedding:** `"passage: " + text_norm`, 32 talik batch bilan, `normalize_embeddings=True`. Har bir batchdan keyin `progress` yangilanadi.
6. **Saqlash:** barcha `Chunk` lar bitta tranzaksiyada `bulk_create` bilan yoziladi, keyin `status=ready` bo'ladi va `IndexState.version += 1`.
7. **Xato bo'lsa:** `status=failed` va `error` maydoniga foydalanuvchi tushunadigan xabar yoziladi, masalan "PDF ochilmadi" yoki "Matn topilmadi (skanerlangan bo'lishi mumkin)".

Worker ishga tushganda `processing` holatida qolib ketgan hujjatlarni `pending` ga qaytaradi, chunki ular oldingi qayta ishga tushish paytida uzilib qolgan bo'ladi.

---

## 7. Qidiruv algoritmi

```
q_norm  = normalize(query)
q_vec   = encode("query: " + q_norm)

dense   = top_50(E @ q_vec)                         # cosine, E — barcha bo'laklar matritsasi
sparse  = top_50(bm25.get_scores(tokens(q_norm)))
fused   = RRF(dense, sparse, k=60)[:30]             # score = Σ 1 / (60 + rank)

logits  = reranker.predict([(q_norm, chunk.text_norm) for chunk in fused])
top10   = sorted(zip(fused, logits), by=logit, desc)[:10]
```

Hujjat filtri tanlangan bo'lsa, bu qadamlardan oldin `E` matritsasi va BM25 natijalari maskalanadi.

### O'xshashlik foizi qanday hisoblanadi

```
foiz = round(100 * sigmoid(logit))      # sigmoid(x) = 1 / (1 + e^-x)
```

- **Nima uchun cosine emas:** e5 modelida deyarli har qanday ikki o'zbekcha matn orasidagi cosine 0.75–0.90 oralig'ida bo'ladi. Shuning uchun "84%" degan raqam natija yaxshi yoki yomonligini bildirmaydi.
- **Nima uchun reranker:** cross-encoder so'rov va parchani birga o'qib, "bu parcha so'rovga javob beradimi" degan savolga baho beradi. Sigmoid uni 0–1 oralig'iga o'tkazadi va foiz tushunarli ma'noga ega bo'ladi: 90% dan yuqori — aniq javob, 50% atrofida — qisman mos, 10% dan past — deyarli aloqasi yo'q.
- Natijalar shu foiz bo'yicha kamayish tartibida chiqadi. 10% dan past natijalar oxirida "kam o'xshash" belgisi bilan ko'rsatiladi.
- Reranker o'chirilgan rejimda (`RERANKER_ENABLED=false`) cosine qiymati `(cos − 0.70) / 0.25` formulasi bilan 0–100% ga cho'ziladi va README da buning taxminiy ekani yoziladi.

### Ajratib ko'rsatish
So'rovning normallashtirilgan so'zlari (kamida 3 harf) va ularning o'zaklari (birinchi 5 harf) parchadagi so'zlar bilan solishtiriladi va mos kelganlari `<mark>` bilan o'raladi. Natijada parchaning eng mos 300 belgili oynasi ko'rsatiladi.

---

## 8. HTTP marshrutlar

| Metod | URL | Vazifa |
|---|---|---|
| GET | `/` | Asosiy sahifa: yuklash, ro'yxat, qidiruv |
| POST | `/documents/upload/` | `multipart`, bir nechta `files`. Faqat `.pdf`, har biri 50 MB gacha |
| GET | `/api/documents/` | Ro'yxat va holatlar (JSON). JS buni har 2 soniyada so'raydi |
| POST | `/documents/<id>/delete/` | Hujjatni o'chirish |
| GET | `/api/search/?q=...&docs=1,3` | Natijalar (JSON) |

Natija namunasi:
```json
{
  "query": "ish haqi qanday hisoblanadi",
  "took_ms": 840,
  "results": [
    {
      "document_id": 3,
      "file_name": "Mehnat_kodeksi.pdf",
      "page": 47,
      "snippet": "... <mark>maosh</mark>ni <mark>hisob</mark>lash tartibi ...",
      "score": 93,
      "open_url": "/media/docs/Mehnat_kodeksi.pdf#page=47"
    }
  ]
}
```

---

## 9. Interfeys (o'zbekcha)

- **Yuqori qism:** "Hujjatlar ichidan ma'no bo'yicha qidiruv" sarlavhasi
- **Markaz:** katta qidiruv maydoni va "Qidirish" tugmasi, Enter ham ishlaydi. Tayyor hujjat bo'lmasa maydon o'chirilgan bo'ladi va "Avval hujjat yuklang" yozuvi chiqadi
- **Natijalar:** kartochkalar. Har birida fayl nomi · sahifa N · foiz belgisi (yashil ≥70, sariq 40–69, kulrang <40), ajratilgan parcha va "PDF da ochish" havolasi
- **Yon panel yoki pastki qism:** drag-and-drop yuklash maydoni va hujjatlar jadvali (nom, sahifalar, holat belgisi va foiz, o'chirish tugmasi). O'chirishdan oldin tasdiqlash so'raladi
- **Bo'sh holatlar:** "Hech narsa topilmadi", "Indekslanmoqda, biroz kuting..."

---

## 10. Docker

`Dockerfile`:
- `python:3.12-slim` asosida, `tesseract-ocr`, `tesseract-ocr-uzb`, `tesseract-ocr-uzb-cyrl` o'rnatiladi
- CPU uchun torch: `pip install torch --index-url https://download.pytorch.org/whl/cpu` (image hajmi bir necha GB kichrayadi)
- `RUN python manage.py download_models`: modellar build paytida `HF_HOME=/models` ga yuklanadi, ishga tushganda internet kerak bo'lmaydi
- `collectstatic`

`docker-compose.yml`:
```yaml
services:
  web:
    build: .
    command: sh -c "python manage.py migrate && gunicorn config.wsgi -b 0.0.0.0:8000 --workers 1 --threads 4 --timeout 120"
    ports: ["8000:8000"]
    env_file: .env
    volumes: [data:/app/data]
  worker:
    build: .
    command: python manage.py run_indexer
    env_file: .env
    volumes: [data:/app/data]
    depends_on: [web]
volumes:
  data:
```

`.env.example`:
```
EMBEDDING_MODEL=intfloat/multilingual-e5-base
RERANKER_MODEL=BAAI/bge-reranker-v2-m3
RERANKER_ENABLED=true
OCR_ENABLED=true
MAX_UPLOAD_MB=50
```

Ishga tushirish:
```bash
git clone <repo> && cd semantic-search-uz
cp .env.example .env
docker compose up --build        # → http://localhost:8000
```

Docker'siz ishga tushirish (zaxira yo'l): `python -m venv .venv && pip install -r requirements.txt && python manage.py migrate`, keyin bitta terminalda `runserver`, ikkinchisida `run_indexer`.

---

## 11. Bosqichlar (har biri alohida commit)

| # | Commit | Natija |
|---|---|---|
| 1 | `init: Django skeleti, settings, .env, requirements` | `runserver` ishlaydi |
| 2 | `documents: Document modeli, yuklash va o'chirish, ro'yxat` | Fayl yuklanadi va ro'yxatda ko'rinadi |
| 3 | `extract: PyMuPDF bilan sahifa bo'yicha matn` | Test PDF dan matn olinadi |
| 4 | `normalize: apostrof, kirill→lotin, tozalash + testlar` | `pytest` o'tadi |
| 5 | `chunking: sahifa ichida bo'laklash + testlar` | |
| 6 | `worker: run_indexer, holatlar, progress` | Holat Tayyor gacha o'zgaradi |
| 7 | `embeddings: e5 bilan passage/query encode` | |
| 8 | `search: dense qidiruv va natijalar sahifasi` | Birinchi ishlaydigan qidiruv |
| 9 | `search: BM25 + RRF hybrid` | |
| 10 | `search: bge-reranker va foiz hisoblash` | |
| 11 | `ui: o'zbekcha interfeys, polling, highlight, PDF da ochish` | |
| 12 | `feat: hujjat filtri, SHA-256 dublikat tekshiruvi` | |
| 13 | `feat: OCR fallback` | |
| 14 | `docker: Dockerfile, compose, modellarni oldindan yuklash` | Bir buyruq bilan ishga tushadi |
| 15 | `eval: evaluate.py, queries.json, natijalar` | Recall@10 raqami chiqadi |
| 16 | `docs: README, skrinshotlar, cheklovlar` | Topshirishga tayyor |

---

## 12. Testlar

- `test_normalize.py`: `oʻzbek` = `o'zbek` = `o’zbek`; `иш ҳақи` → `ish haqi`; `ўқиш` → `o'qish`
- `test_chunking.py`: sahifa raqamlari saqlanadi, bo'laklar ustma-ust tushadi, bo'sh sahifa bo'lak bermaydi
- `test_scoring.py`: RRF tartibi to'g'ri, sigmoid foizi 0–100 oralig'ida
- `test_search.py`: kichik PDF yaratiladi (PyMuPDF orqali), "maosh hisoblash" matni bor sahifa "ish haqi" so'rovida 1-o'rinda chiqadi
- `test_views.py`: PDF bo'lmagan fayl rad etiladi, o'chirish bo'laklarni ham o'chiradi

---

## 13. Baholash

`eval/queries.json` faylida o'z PDF laringiz asosida 10–15 ta so'rov va kutilgan `(fayl, sahifa)` juftliklari bo'ladi. So'rovlar ataylab hujjatdagidan boshqacha so'zlar bilan yoziladi. `python scripts/evaluate.py` quyidagi qiymatlarni chiqaradi:
- **Recall@10:** kutilgan sahifa top-10 ga kirgan so'rovlar ulushi
- **MRR:** to'g'ri natija o'rnining teskari qiymatlari o'rtachasi
- Taqqoslash jadvali: faqat dense, dense + BM25, dense + BM25 + reranker. Bu README da tanlov nima uchun qilinganini raqamlar bilan asoslaydi

---

## 14. README tarkibi (topshiriq talabi)

1. **Ishga tushirish yo'riqnomasi:** Docker bilan va Docker'siz
2. **Yondashuv va nima uchun:** gibrid qidiruv + reranker; muqobillar (faqat BM25, faqat embedding, pullik API) va ular nima uchun tanlanmagani; baholash jadvali
3. **O'xshashlik foizi:** 7-bo'limdagi formula va izoh
4. **Kamida 5 ta so'rov va natijalar, har biri skrinshot bilan.** Tavsiya etiladigan turlar:
   - sinonimli so'rov ("ish haqi" → "maosh")
   - savol shaklidagi so'rov ("ta'tilga qachon chiqish mumkin")
   - kirill yozuvidagi so'rov
   - aniq atama yoki raqam ("12-modda")
   - uzun, gap shaklidagi so'rov
5. **Zaif tomonlar va yaxshilash yo'llari:**
   - jadvallar va formulalar yaxshi ajratilmaydi → `pdfplumber` yoki jadvalni alohida bo'lak qilish
   - sifatsiz skan va OCR xatolari → rasmni oldindan ishlash, yaxshiroq OCR modeli
   - 1–2 so'zli juda qisqa so'rovlar noaniq → so'rovni kengaytirish, BM25 vaznini oshirish
   - o'zbek tili model o'qitilgan ma'lumotlarda kam → o'zbekcha juftliklarda fine-tuning
   - CPU da reranker sekin (har so'rovga ~1–2 s) → ONNX yoki kvantlash, top-30 o'rniga top-20
   - katta hajmda xotira yetmaydi → pgvector yoki FAISS
   - bir nechta hujjatdan bir xil parchalar → natijalarni dublikatdan tozalash (MMR)

---

## 15. Tayyorlik mezonlari

- [ ] Toza serverda `docker compose up --build` dan keyin ilova ishlaydi va internetsiz qidiradi
- [ ] 7 ta 100 sahifali PDF yuklanadi, hammasi `Tayyor` holatiga o'tadi
- [ ] Sinonimli so'rov to'g'ri sahifani top-3 ichida topadi
- [ ] Kirill yozuvidagi so'rov ishlaydi
- [ ] Natijada fayl, sahifa, parcha va foiz bor, tartib to'g'ri
- [ ] O'chirilgan hujjat natijalarda chiqmaydi
- [ ] `pytest` to'liq o'tadi
- [ ] README dagi barcha 5 band to'ldirilgan, skrinshotlar `docs/screenshots/` da
- [ ] Commit tarixi bosqichma-bosqich
