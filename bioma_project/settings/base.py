"""
Settings base para BIOMA.
Multi-tenant por FILA (shared database / shared schema): cada modelo de negocio
tiene FK a Tenant. Se eligió sobre esquema-por-tenant (django-tenants) porque
Neon (Postgres serverless) maneja mejor una sola conexión/esquema por app,
evitando la sobrecarga de crear/migrar N esquemas dinámicamente.
"""
import os
from pathlib import Path
from decouple import config, Csv
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config("DJANGO_SECRET_KEY", default="inseguro-cambiar-en-produccion")
DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost,127.0.0.1", cast=Csv())

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "widget_tweaks",
    # Apps de BIOMA
    "apps.tenants",
    "apps.accounts",
    "apps.catalog",
    "apps.cart",
    "apps.orders",
    "apps.payments",
    "apps.promotions",
    "apps.support",
    "apps.storefront",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Middleware propio: resuelve el tenant actual por dominio/subdominio
    "apps.tenants.middleware.TenantMiddleware",
]

ROOT_URLCONF = "bioma_project.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.tenants.context_processors.current_tenant",
                "apps.storefront.context_processors.storefront",
                "apps.cart.context_processors.cart",
            ],
        },
    },
]

WSGI_APPLICATION = "bioma_project.wsgi.application"

# ---- Base de datos: Neon Postgres via DATABASE_URL ----
_database_url = config("DATABASE_URL", default="")
if _database_url:
    DATABASES = {
        "default": dj_database_url.parse(
            _database_url,
            conn_max_age=600,
            ssl_require=config("DB_SSL_REQUIRE", default=True, cast=bool),
        )
    }
else:
    # Fallback solo para desarrollo local sin Neon configurado aún.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# RF-38: multi-idioma
LANGUAGES = [("es", "Español"), ("en", "English")]
LOCALE_PATHS = [BASE_DIR / "locale"]

# RF-39: multi-moneda (tasas de referencia; en producción reemplazar por una
# API de tasas de cambio en vivo, ej. exchangerate.host, actualizada por un job)
CURRENCY_RATES_FROM_COP = {
    "COP": 1,
    "USD": 0.00025,
    "EUR": 0.00023,
}

# ---- Correo (para notificaciones de pedidos y 2FA) ----
# En desarrollo se imprime en consola; en producción se define por env vars.
EMAIL_BACKEND = config("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = config("EMAIL_HOST", default="")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="no-responder@bioma.local")

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# ---- Cloudinary: almacenamiento de imagenes (media) ----
# Render Free tiene disco efimero: sin esto las imagenes subidas se pierden en cada deploy.
# CLOUDINARY_URL contiene el secreto: solo se define en Render -> Environment, nunca en git.
CLOUDINARY_URL = config("CLOUDINARY_URL", default="")
if CLOUDINARY_URL:
    os.environ.setdefault("CLOUDINARY_URL", CLOUDINARY_URL)
    INSTALLED_APPS += ["cloudinary_storage", "cloudinary"]
    STORAGES["default"] = {"BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "catalog:home"
LOGOUT_REDIRECT_URL = "catalog:home"

# ---- Nequi (pagos con notificacion push, API Nequi Conecta) ----
NEQUI_MODE = config("NEQUI_MODE", default="disabled")
NEQUI_CLIENT_ID = config("NEQUI_CLIENT_ID", default="")
NEQUI_CLIENT_SECRET = config("NEQUI_CLIENT_SECRET", default="")
NEQUI_API_KEY = config("NEQUI_API_KEY", default="")
NEQUI_CODE = config("NEQUI_CODE", default="NIT_1")
NEQUI_CHANNEL = config("NEQUI_CHANNEL", default="PNP04-C001")
NEQUI_AUTH_URI = config("NEQUI_AUTH_URI", default="https://oauth.sandbox.nequi.com/token")
NEQUI_API_BASE_PATH = config("NEQUI_API_BASE_PATH", default="https://api.sandbox.nequi.com/payments/v2")
NEQUI_WEBHOOK_TOKEN = config("NEQUI_WEBHOOK_TOKEN", default="")
NEQUI_STATUS_APROBADO = config("NEQUI_STATUS_APROBADO", default="35")
NEQUI_STATUS_RECHAZADO = config("NEQUI_STATUS_RECHAZADO", default="", cast=Csv())
NEQUI_PUSH_TTL_MIN = config("NEQUI_PUSH_TTL_MIN", default=45, cast=int)
NEQUI_MOCK_DELAY = config("NEQUI_MOCK_DELAY", default=8, cast=int)

# Marca / diseño (BIOMA)
BRAND_COLOR_VERDE_SELVA = "#20371A"
BRAND_COLOR_FONDO = "#FFFFFF"

# ---- Tienda: pago y contacto por WhatsApp ----
# Respaldo global del número de WhatsApp (con indicativo, solo dígitos, ej. 573001234567).
# Cada tienda (Tenant) puede definir el suyo en el admin; este valor se usa si el Tenant no tiene.
SITE_WHATSAPP_NUMBER = config("SITE_WHATSAPP_NUMBER", default="")
SITE_URL = config("SITE_URL", default="")

# ---- Micelio (bot de la tienda) ----
# El bot funciona sin ninguna clave (motor de reglas + catálogo). Si se define OPENROUTER_API_KEY
# y BOT_LLM_ENABLED=True, las preguntas que el motor no entiende se envían al modelo indicado.
BOT_LLM_ENABLED = config("BOT_LLM_ENABLED", default=False, cast=bool)
BOT_LLM_MODEL = config("BOT_LLM_MODEL", default="openai/gpt-4o-mini")
BOT_LLM_TIMEOUT = config("BOT_LLM_TIMEOUT", default=8, cast=int)
BOT_MAX_MENSAJES_POR_MINUTO = config("BOT_MAX_MENSAJES_POR_MINUTO", default=20, cast=int)

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "bioma"}}

# Hugging Face
HF_TOKEN = config("HF_TOKEN", default="")

# OpenRouter (IA para el chat de soporte)
OPENROUTER_API_KEY = config("OPENROUTER_API_KEY", default="")
