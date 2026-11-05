"""Settings para pruebas automaticas: base local aislada y pasarela simulada."""
from .development import *  # noqa

TESTING = True
DEBUG = False

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
STORAGES = {
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

NEQUI_MODE = "mock"
NEQUI_MOCK_DELAY = 0
NEQUI_WEBHOOK_TOKEN = "token-de-prueba"
NEQUI_PUSH_TTL_MIN = 45