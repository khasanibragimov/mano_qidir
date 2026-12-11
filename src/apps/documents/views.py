import hashlib

from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from django.views.static import serve

from .models import Document


@require_GET
@ensure_csrf_cookie
def index(request):
    return render(request, "index.html", {"max_upload_mb": settings.MAX_UPLOAD_MB})


def _validate(upload) -> str | None:
    """Fayl yaroqsiz bo'lsa, foydalanuvchiga ko'rsatiladigan xabarni qaytaradi."""
    if not upload.name.lower().endswith(".pdf"):
        return "Faqat PDF fayl yuklash mumkin"
    if upload.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
        return f"Fayl hajmi {settings.MAX_UPLOAD_MB} MB dan oshmasligi kerak"
    header = upload.read(1024)
    upload.seek(0)
    if b"%PDF-" not in header:
        return "Fayl PDF formatida emas"
    return None


def _save(upload) -> str | None:
    digest = hashlib.sha256()
    for block in upload.chunks():
        digest.update(block)
    upload.seek(0)
    sha256 = digest.hexdigest()

    existing = Document.objects.filter(sha256=sha256).first()
    if existing and existing.status == Document.Status.FAILED:
        Document.objects.filter(pk=existing.pk).update(status=Document.Status.PENDING, error="", progress=0)
        return None
    if not existing:
        try:
            with transaction.atomic():
                Document.objects.create(file=upload, original_name=upload.name[:255], sha256=sha256)
            return None
        except IntegrityError:  # xuddi shu fayl ayni paytda boshqa so'rovda saqlandi
            pass
    return "Bu fayl avval yuklangan"


@require_POST
def upload(request):
    files = request.FILES.getlist("files")
    if not files:
        return JsonResponse({"uploaded": 0, "errors": [{"name": "", "error": "Fayl tanlanmagan"}]}, status=400)

    errors = []
    for file in files:
        error = _validate(file) or _save(file)
        if error:
            errors.append({"name": file.name, "error": error})
    uploaded = len(files) - len(errors)
    return JsonResponse({"uploaded": uploaded, "errors": errors}, status=201 if uploaded else 400)


@require_GET
def document_list(request):
    documents = [
        {
            "id": doc.pk,
            "name": doc.original_name,
            "page_count": doc.page_count,
            "status": doc.status,
            "status_label": doc.get_status_display(),
            "progress": doc.progress,
            "error": doc.error,
            "url": doc.file.url,
        }
        for doc in Document.objects.all()
    ]
    return JsonResponse({"documents": documents})


@require_POST
def delete(request, pk):
    get_object_or_404(Document, pk=pk).delete()
    return JsonResponse({"deleted": pk})


@require_GET
def media(request, path):
    return serve(request, path, document_root=settings.MEDIA_ROOT)
