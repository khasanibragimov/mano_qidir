import logging
import time

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from . import engine
from .highlight import make_snippet

logger = logging.getLogger(__name__)


def _error(message: str, status: int = 400) -> JsonResponse:
    return JsonResponse({"error": message}, status=status)


@require_GET
def search(request):
    query = request.GET.get("q", "").strip()
    if not query:
        return _error("So'rov yozing")
    if len(query) > settings.MAX_QUERY_LENGTH:
        return _error(f"So'rov {settings.MAX_QUERY_LENGTH} belgidan oshmasligi kerak")
    docs = request.GET.get("docs", "")
    try:
        document_ids = [int(value) for value in docs.split(",")] if docs else None
    except ValueError:
        return _error("Hujjat filtri noto'g'ri")

    started = time.perf_counter()
    try:
        results = engine.search_engine.search(query, document_ids)
    except Exception:
        logger.exception("Qidiruv xatosi")
        return _error("Qidiruvda xatolik yuz berdi", status=500)
    return JsonResponse(
        {
            "query": query,
            "took_ms": round((time.perf_counter() - started) * 1000),
            "results": [
                {
                    "document_id": result.chunk.document_id,
                    "file_name": result.chunk.document.original_name,
                    "page": result.chunk.page,
                    "snippet": make_snippet(result.chunk.text, query),
                    "score": result.score,
                    "low": result.low,
                    "open_url": f"{result.chunk.document.file.url}#page={result.chunk.page}",
                }
                for result in results
            ],
        }
    )
