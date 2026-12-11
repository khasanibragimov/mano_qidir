import os
import threading

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()

if os.environ.get("PRELOAD_MODELS", "true").lower() == "true":
    # Birinchi qidiruv modellar yuklanishini kutib qolmasligi uchun
    from apps.search.embeddings import preload  # noqa: E402

    threading.Thread(target=preload, daemon=True, name="preload-models").start()
