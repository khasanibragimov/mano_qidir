from django.db import models
from django.db.models import F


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
    progress = models.PositiveSmallIntegerField(default=0)  # 0–100
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    indexed_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.original_name


class Chunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="chunks")
    page = models.PositiveIntegerField()  # 1 dan boshlanadi
    order = models.PositiveIntegerField()  # sahifa ichidagi tartib
    text = models.TextField()  # foydalanuvchiga ko'rsatiladigan asl matn
    text_norm = models.TextField()  # BM25 va embedding uchun normallashtirilgan matn
    embedding = models.BinaryField()  # float32, L2-normallashtirilgan

    class Meta:
        ordering = ["document_id", "page", "order"]


class IndexState(models.Model):
    """Yagona qator. Indeks o'zgarganda versiya oshadi va web jarayon uni xotiraga qayta yuklaydi."""

    version = models.PositiveIntegerField(default=0)

    @classmethod
    def current(cls) -> int:
        return cls.objects.filter(pk=1).values_list("version", flat=True).first() or 0

    @classmethod
    def bump(cls) -> None:
        cls.objects.get_or_create(pk=1)
        cls.objects.filter(pk=1).update(version=F("version") + 1)
