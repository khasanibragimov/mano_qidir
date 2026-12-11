from pathlib import Path

from django.core.management.utils import get_random_secret_key
from environs import Env

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # src/
ROOT_DIR = BASE_DIR.parent

env = Env()
env.read_env(str(ROOT_DIR / ".envs" / ".env"), recurse=False)

DEBUG = env.bool("DEBUG", False)
# Login va sessiya yo'q, shuning uchun kalit har ishga tushishda o'zgarsa ham zarari yo'q
SECRET_KEY = env.str("SECRET_KEY", "") or get_random_secret_key()
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", ["*"])
CSRF_TRUSTED_ORIGINS = [origin for origin in env.list("CSRF_TRUSTED_ORIGINS", []) if origin]

# SQLite bazasi va yuklangan PDF'lar shu yerda; Docker'da umumiy volume
DATA_DIR = Path(env.str("DATA_DIR", str(ROOT_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
