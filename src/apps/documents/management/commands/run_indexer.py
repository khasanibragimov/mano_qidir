import time

from django.core.management.base import BaseCommand

from apps.documents.models import Document
from apps.documents.services.indexer import index_document

POLL_SECONDS = 2


class Command(BaseCommand):
    help = "Navbatdagi PDF hujjatlarni uzluksiz indekslaydi"

    def handle(self, *args, **options):
        self.recover_interrupted()
        self.stdout.write("Worker ishga tushdi, hujjat kutilmoqda...")
        while True:
            if not self.process_next():
                time.sleep(POLL_SECONDS)

    def recover_interrupted(self):
        """Oldingi ishga tushishda yarim yo'lda qolgan hujjatlarni navbatga qaytaradi."""
        Document.objects.filter(status=Document.Status.PROCESSING).update(status=Document.Status.PENDING, progress=0)

    def process_next(self) -> bool:
        document = Document.objects.filter(status=Document.Status.PENDING).order_by("created_at", "id").first()
        if document is None:
            return False
        started = time.perf_counter()
        index_document(document)
        self.stdout.write(f"{document.original_name}: {time.perf_counter() - started:.1f} s")
        return True
