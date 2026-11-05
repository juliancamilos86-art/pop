from .base import *  # noqa
from decouple import config

DEBUG = False
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=lambda v: [s.strip() for s in v.split(",") if s.strip()])

from django.core.exceptions import ImproperlyConfigured

if SECRET_KEY.startswith("inseguro"):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY no esta definida: configurala en Render -> Environment.")
if NEQUI_MODE == "mock":
    raise ImproperlyConfigured("NEQUI_MODE=mock es solo para desarrollo; usa sandbox o production.")
