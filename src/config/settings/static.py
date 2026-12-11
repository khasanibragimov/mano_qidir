from .env import BASE_DIR, DATA_DIR, ROOT_DIR

STATIC_URL = "/static/"
STATIC_ROOT = ROOT_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
WHITENOISE_USE_FINDERS = True  # collectstatic qilinmagan lokal holatda ham ishlashi uchun

MEDIA_URL = "/media/"
MEDIA_ROOT = DATA_DIR / "media"
