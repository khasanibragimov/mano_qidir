from django.conf import settings
from django.core.management.base import BaseCommand

from apps.search.model_files import local_path


class Command(BaseCommand):
    help = "Embedding va reranker modellarini lokal keshga yuklaydi"

    def handle(self, *args, **options):
        for model in (settings.EMBEDDING_MODEL, settings.RERANKER_MODEL):
            self.stdout.write(f"{model}: {local_path(model)}")
