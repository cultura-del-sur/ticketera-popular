import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

BASE_DIR = Path(__file__).resolve().parent.parent

try:
    # Development-only: python-dotenv is a dev dependency and is not installed in deployed images.
    from dotenv import load_dotenv
except ImportError:
    pass
else:
    load_dotenv(BASE_DIR / ".env")

DEPLOY_ENV = os.environ.get("TICKETERA_DEPLOY_ENV", "local")
if DEPLOY_ENV not in {"local", "staging", "production"}:
    raise RuntimeError("TICKETERA_DEPLOY_ENV must be local, staging, or production")
DEBUG = os.environ.get("DJANGO_DEBUG") == "1"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "development-only-change-me")
if not DEBUG and SECRET_KEY == "development-only-change-me" and not os.environ.get("TICKETERA_TEST_SQLITE"):
    raise RuntimeError("DJANGO_SECRET_KEY is required outside development")
if DEPLOY_ENV != "local" and DEBUG:
    raise RuntimeError("DJANGO_DEBUG must be disabled in deployed environments")
if DEPLOY_ENV != "local" and (SECRET_KEY == "REPLACE_OUTSIDE_SOURCE" or len(SECRET_KEY) < 32):
    raise RuntimeError("A separate strong DJANGO_SECRET_KEY is required")

ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")
INSTALLED_APPS = [
    "config",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "platform_config",
    "access",
    "catalog",
    "pricing",
    "coupons",
    "checkout",
    "payments",
    "artist_access",
    "door_access",
    "cash_sales",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "config.observability.RequestCorrelationMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if DEPLOY_ENV != "local":
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"

if os.environ.get("TICKETERA_TEST_SQLITE") == "1":
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "test.sqlite3"}}
elif os.environ.get("DATABASE_URL"):
    database_url = urlsplit(os.environ["DATABASE_URL"])
    if database_url.scheme not in {"postgres", "postgresql"} or not database_url.hostname or not database_url.path.strip("/"):
        raise RuntimeError("DATABASE_URL must identify a PostgreSQL database")
    database_options = {key: values[-1] for key, values in parse_qs(database_url.query).items()
                        if key in {"sslmode", "sslrootcert"}}
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(database_url.path.lstrip("/")),
        "USER": unquote(database_url.username or ""),
        "PASSWORD": unquote(database_url.password or ""),
        "HOST": database_url.hostname,
        "PORT": database_url.port or 5432,
        "OPTIONS": database_options,
    }}
else:
    if DEPLOY_ENV != "local":
        raise RuntimeError("DATABASE_URL is required in deployed environments")
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "ticketera"),
        "USER": os.environ.get("POSTGRES_USER", "ticketera"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "es-ar"
TIME_ZONE = "UTC"
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {"staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}}
if DEPLOY_ENV == "local":
    STORAGES["default"] = {"BACKEND": "django.core.files.storage.FileSystemStorage"}
else:
    bucket_settings = {
        "bucket_name": os.environ.get("AWS_STORAGE_BUCKET_NAME"),
        "endpoint_url": os.environ.get("AWS_S3_ENDPOINT_URL"),
        "access_key": os.environ.get("AWS_ACCESS_KEY_ID"),
        "secret_key": os.environ.get("AWS_SECRET_ACCESS_KEY"),
        "region_name": os.environ.get("AWS_S3_REGION_NAME"),
    }
    if any(not value for value in bucket_settings.values()):
        raise RuntimeError("S3 bucket settings are required in staging and production")
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {**bucket_settings, "addressing_style": "virtual", "querystring_auth": True,
                    "querystring_expire": 3600, "file_overwrite": False},
    }
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if DEPLOY_ENV != "local" else None
# The deployment template binds services to loopback; its HTTPS ingress owns
# redirect behavior. Without that explicit acknowledgement, Django redirects.
SECURE_SSL_REDIRECT = DEPLOY_ENV != "local" and os.environ.get("DJANGO_HTTPS_AT_INGRESS") != "1"
SECURE_HSTS_SECONDS = 31536000 if DEPLOY_ENV == "production" else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = DEPLOY_ENV == "production"
SECURE_HSTS_PRELOAD = DEPLOY_ENV == "production"
CSRF_FAILURE_VIEW = "config.errors.csrf_failure"
PAYMENT_ENV = os.environ.get("PAYMENT_ENV", "test")
PAYMENT_RETURN_BASE_URL = os.environ.get("PAYMENT_RETURN_BASE_URL", "http://localhost:3000")
PAYMENTS_LIVE_ENABLED = os.environ.get("PAYMENTS_LIVE_ENABLED") == "1"
if DEPLOY_ENV != "local":
    if not os.environ.get("DATABASE_URL") or DATABASES["default"].get("OPTIONS", {}).get("sslmode") != "verify-full":
        raise RuntimeError("Deployed PostgreSQL must use sslmode=verify-full")
    if not CSRF_TRUSTED_ORIGINS or any(not origin.startswith("https://") for origin in CSRF_TRUSTED_ORIGINS):
        raise RuntimeError("HTTPS DJANGO_CSRF_TRUSTED_ORIGINS are required")
    if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS or ALLOWED_HOSTS == ["localhost", "127.0.0.1", "testserver"]:
        raise RuntimeError("Explicit DJANGO_ALLOWED_HOSTS are required")
    if DEPLOY_ENV == "staging" and (PAYMENT_ENV != "test" or PAYMENTS_LIVE_ENABLED):
        raise RuntimeError("Staging must use test payments")
    if DEPLOY_ENV == "production" and PAYMENT_ENV != "production":
        raise RuntimeError("Production must use the production payment environment")
    if PAYMENTS_LIVE_ENABLED and os.environ.get("LIVE_PAYMENT_DECISIONS_APPROVED") != "1":
        raise RuntimeError("Live payment decisions must be approved before enabling payments")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "loggers": {
        "ticketera.requests": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "ticketera.mail": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "ticketera.config": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
TICKETERA_MAIL_ENABLED = os.environ.get("TICKETERA_MAIL_ENABLED") == "1"
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "EXCEPTION_HANDLER": "config.errors.api_exception_handler",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}
