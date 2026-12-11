from pathlib import Path

from django.core.management.utils import get_random_secret_key
from environs import Env

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = Env()
# Shablonning .envs/.env fayli bo'lsa ustun turadi, aks holda loyiha ildizidagi .env o'qiladi
for _env_file in (".envs/.env", ".env"):
    env.read_env(f"{BASE_DIR.parent}/{_env_file}", recurse=False)

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['*'])
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS', default=['http://localhost:8000'])
CSRF_TRUSTED_ORIGINS = [origin for origin in env.list('CSRF_TRUSTED_ORIGINS', default=[]) if origin]

SECRET_KEY = env.str('SECRET_KEY', '') or get_random_secret_key()
DEBUG = env.bool('DEBUG', False) == 'True'

KAFKA_SERVERS = env.str('KAFKA_SERVERS', '')

# SQLite bazasi va yuklangan PDF'lar shu yerda; Docker'da umumiy volume
DATA_DIR = Path(env.str('DATA_DIR', str(BASE_DIR.parent / 'data')))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# TELEGRAM BOT ALERT
BOT_TOKEN = env.str('BOT_TOKEN', '')
ADMIN_CHAT_ID = env.str('ADMIN_CHAT_ID', '')
THREAD_ID = env.str('THREAD_ID', '')
PRODUCTION = env.str('PRODUCTION', 'False') == 'True'

CRONITOR_API_KEY = env.str("CRONITOR_API_KEY", "")
SENTRY_DSN = env.str("SENTRY_DSN", "")

TITLE = env.str("TITLE", "Django Project API")
DESCRIPTION = env.str("DESCRIPTION", "Django Project API Documentation")
