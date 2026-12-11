from .env import BASE_DIR, DATA_DIR
import os

STATIC_URL = '/static/'

# if LOCAL:
#     STATICFILES_DIRS = [
#         os.path.join(BASE_DIR, 'static')
#     ]
# else:
STATICFILES_DIRS = [BASE_DIR / 'static']
WHITENOISE_USE_FINDERS = True  # collectstatic qilinmagan lokal holatda ham ishlashi uchun
STATIC_ROOT = os.path.join(BASE_DIR.parent, 'static/')

MEDIA_URL = '/media/'
MEDIA_ROOT = DATA_DIR / 'media'
