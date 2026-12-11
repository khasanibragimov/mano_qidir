# Ma'noviy qidiruv — o'zbekcha PDF hujjatlar bo'yicha

PDF yuklaysiz, so'z yoki gap yozasiz — ilova ma'nosi eng yaqin joylarni fayl, sahifa, parcha va o'xshashlik foizi bilan ko'rsatadi. Pullik API ishlatilmaydi, modellar lokal ishlaydi.

## 1. Ishga tushirish

Faqat Docker kerak:

```bash
docker compose -f docker/docker-compose.yml up --build -d      # yoki: make up
```

Ilova: **http://localhost:8000**

Birinchi yig'ishda ~1,7 GB model yuklanadi, keyin internet kerak emas. Docker'ga kamida 4 GB xotira ajrating. Sozlamalarni o'zgartirish ixtiyoriy: `cp .envs/.env.example .envs/.env`, keyin `make up`. Sinash uchun `samples/` dagi PDF'lardan foydalaning.

<details><summary>Docker'siz</summary>

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt
python src/manage.py migrate
python src/manage.py run_indexer      # 1-terminal
python src/manage.py runserver        # 2-terminal
```
OCR uchun Tesseract alohida o'rnatiladi. Testlar: `pytest` (haqiqiy model bilan: `pytest -m model`).
</details>

## 2. Yondashuv va nima uchun

Embedding (ma'no) va BM25 (aniq so'z) nomzod topadi, RRF ularni birlashtiradi, reranker tartiblaydi.

20 ta so'rov, 4 ta hujjat (379 sahifa). So'rovlar ataylab hujjatdagidan boshqa so'zlar bilan yozilgan (`eval/queries.json`):

| Usul | Recall@1 | Recall@3 | Recall@10 | MRR |
|---|---|---|---|---|
| Faqat embedding | 0.30 | 0.50 | 0.70 | 0.42 |
| Embedding + BM25 | 0.25 | 0.45 | 0.75 | 0.38 |
| **Embedding + BM25 + reranker** | **0.60** | **0.75** | **0.85** | **0.68** |

BM25 birinchi o'rinlarni yaxshilamaydi, lekin nomzodlar doirasini kengaytiradi; tartibni reranker to'g'rilaydi. Namuna kichik: bitta so'rov 5% ga teng, kichik farqlar tasodifiy bo'lishi mumkin. Qayta o'lchash: `python scripts/evaluate.py --details`.

**Tanlanmagan muqobillar:** faqat BM25 — sinonimni topmaydi; faqat embedding — raqam va atamada kuchsiz, foizi ma'nosiz; pullik API — talabga zid.

**Rejadan farqlar (o'lchov asosida):** bo'lak 220/50 o'rniga 160/35 so'z va reranker 30 o'rniga 20 nomzodga qo'llanadi. Reranker int8 ga kvantlangan ONNX variantida ishlaydi: sifat bir xil, qidiruv ~10 s dan ~3 s ga tushdi. Bitta sahifa natijada bir marta chiqadi.

## 3. O'xshashlik foizi

`foiz = 100 × sigmoid(reranker bahosi)`, sigmoid(x) = 1 / (1 + e⁻ˣ).

Cosine ishlatilmadi: e5 da deyarli har qanday ikki matn 0.75–0.90 beradi. 90% dan yuqori — aniq javob, 50% atrofida — qisman mos, 10% dan past — "kam o'xshash" deb belgilanadi. `RERANKER_ENABLED=false` bo'lsa, `(cosine − 0.70) / 0.25` ishlatiladi, bu taxminiy.

## 4. So'rov namunalari

**Savol shaklida:** "yangi xodimni necha oy sinab ko'rish mumkin" → Mehnat kodeksi, 57-sahifa
![](docs/screenshots/01.png)

**Sinonim, lotin so'rov → kirill hujjat:** "er-xotin ajrashganda mol-mulk qanday taqsimlanadi" → Oila kodeksi, 8-sahifa
![](docs/screenshots/02.png)

**Kirill so'rov → lotin hujjat:** "меҳнат таътили неча кун давом этади" → 101 va 100-sahifa
![](docs/screenshots/03.png)

**Aniq modda raqami:** "312-modda intizomiy jazo choralari" → 141-sahifa
![](docs/screenshots/04.png)

**Uzun gap:** "xodim o'z xohishi bilan ishdan ketmoqchi bo'lsa..." → 70-sahifa
![](docs/screenshots/05.png)

**Sinonim:** "mamlakatning rasmiy tili qaysi" → Konstitutsiya, 2-sahifa ("davlat tili")
![](docs/screenshots/06.png)

## 5. Zaif tomonlar va yaxshilash yo'llari

| Muammo | Yechim |
|---|---|
| Bir qidiruv ~3 s (Docker, Apple Silicon CPU), deyarli hammasi reranker. Kam yadroli serverda sekinroq | `RERANK_TOP_K=10` (tez, sifat pastroq) yoki GPU |
| Juda qisqa yoki so'zlashuv so'rovlari topilmaydi: "maosh qachon beriladi", "otpuska" | So'rovni kengaytirish, sinonimlar lug'ati |
| Model o'zbekchada kam o'qitilgan, to'g'ri javob ham ba'zan past foiz oladi | O'zbekcha juftliklarda fine-tuning |
| Jadval va formulalar yaxshi ajralmaydi | `pdfplumber`, jadvalni alohida bo'lak qilish |
| Sifatsiz skanda OCR xato qiladi | Rasmni oldindan ishlash |
| Juda katta hajmda xotira yetmaydi | pgvector yoki FAISS |
| Login yo'q, yuklangan PDF havolani bilgan hammaga ochiq | Faqat ichki tarmoqda ishlatish yoki login qo'shish |
