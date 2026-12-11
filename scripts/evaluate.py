"""Qidiruv sifatini o'lchaydi: Recall@1, Recall@3, Recall@10, MRR va o'rtacha vaqt.

python scripts/evaluate.py [--details]

eval/queries.json dagi hujjatlar bazada bo'lmasa, samples/ papkasidan olinib indekslanadi.
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.core.files.base import ContentFile  # noqa: E402

from apps.documents.models import Document  # noqa: E402
from apps.documents.services.indexer import index_document  # noqa: E402
from apps.search import embeddings  # noqa: E402
from apps.search.engine import search_engine  # noqa: E402

MODES = {
    "Faqat embedding": {"use_bm25": False, "use_reranker": False, "rrf_order": True},
    "Embedding + BM25": {"use_bm25": True, "use_reranker": False, "rrf_order": True},
    "Embedding + BM25 + reranker": {"use_bm25": True, "use_reranker": True},
}


def ensure_indexed(names):
    for name in names:
        if Document.objects.filter(original_name=name, status=Document.Status.READY).exists():
            continue
        data = (ROOT / "samples" / name).read_bytes()
        document, _ = Document.objects.get_or_create(
            sha256=hashlib.sha256(data).hexdigest(),
            defaults={"file": ContentFile(data, name=name), "original_name": name},
        )
        started = time.perf_counter()
        index_document(document)
        document.refresh_from_db()
        print(f"Indekslandi: {name} — {document.status}, {time.perf_counter() - started:.0f} s {document.error}")


def find_rank(results, query):
    for rank, result in enumerate(results, start=1):
        if result.chunk.document.original_name == query["file"] and result.chunk.page in query["pages"]:
            return rank
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--details", action="store_true", help="har bir so'rovning o'rnini ham chiqarish")
    args = parser.parse_args()

    queries = json.loads((ROOT / "eval" / "queries.json").read_text())
    ensure_indexed(sorted({query["file"] for query in queries}))
    embeddings.preload()
    search_engine.search(queries[0]["q"])  # birinchi so'rovdagi "isish" vaqti o'lchovga kirmasin

    print(f"\n{len(queries)} ta so'rov\n\n| Usul | Recall@1 | Recall@3 | Recall@10 | MRR | O'rtacha vaqt |")
    print("|---|---|---|---|---|---|")
    for mode, options in MODES.items():
        started = time.perf_counter()
        outcomes = [(query, search_engine.search(query["q"], **options)) for query in queries]
        seconds = (time.perf_counter() - started) / len(queries)
        ranks = [find_rank(results, query) for query, results in outcomes]
        recalls = [sum(rank is not None and rank <= k for rank in ranks) / len(ranks) for k in (1, 3, 10)]
        mrr = sum(1 / rank for rank in ranks if rank) / len(ranks)
        print(f"| {mode} | " + " | ".join(f"{r:.2f}" for r in recalls) + f" | {mrr:.2f} | {seconds:.2f} s |")
        if args.details:
            for (query, results), rank in zip(outcomes, ranks):
                print(f"    {rank or '—':>2}  {query['q']:<55} top-1: {results[0].score}%")


if __name__ == "__main__":
    main()
