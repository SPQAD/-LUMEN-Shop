"""Django 5.2, MySQL production / optional SQLite offline preview."""
from pathlib import Path
import os
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
def flag(key, default="0"):
    return os.environ.get(key, default).lower() in ("true","1","yes")
def values(key, default=""):
    return [part.strip() for part in os.environ.get(key,default).split(",") if part.strip()]
DEBUG = flag("DJANGO_DEBUG","1")
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY is required in production")
    # Only for localhost preview; configure.py generates a unique key.
    SECRET_KEY = "django-insecure-local-preview-key-not-for-production"
ALLOWED_HOSTS = values("DJANGO_ALLOWED_HOSTS","localhost,127.0.0.1,[::1]")
CSRF_TRUSTED_ORIGINS = values("DJANGO_CSRF_TRUSTED_ORIGINS")
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "shop.apps.ShopConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [BASE_DIR/"templates"],
    "APP_DIRS": True, "OPTIONS": {"context_processors": [
        "django.template.context_processors.request", "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages", "shop.context.cart_summary"]},
}]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
DB_ENGINE = os.environ.get("DB_ENGINE","mysql").lower()
if DB_ENGINE == "sqlite":
    DATABASES = {"default": {"ENGINE":"django.db.backends.sqlite3", "NAME":BASE_DIR/"db.sqlite3"}}
elif DB_ENGINE == "mysql":
    DATABASES = {"default":{
        "ENGINE":"django.db.backends.mysql",
        "NAME":os.environ.get("DB_NAME","lumen_shop"),
        "USER":os.environ.get("DB_USER","lumen_app"),
        "PASSWORD":os.environ.get("DB_PASSWORD",""),
        "HOST":os.environ.get("DB_HOST","127.0.0.1"),
        "PORT":os.environ.get("DB_PORT","3306"),
        "CONN_MAX_AGE": 60 if not DEBUG else 0,
        "OPTIONS":{"charset":"utf8mb4","init_command":"SET sql_mode='STRICT_TRANS_TABLES'"},
    }}
else:
    raise ImproperlyConfigured("DB_ENGINE must be mysql or sqlite")
AUTH_PASSWORD_VALIDATORS = [
    {"NAME":"django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME":"django.contrib.auth.password_validation.MinimumLengthValidator","OPTIONS":{"min_length":8}},
    {"NAME":"django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME":"django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR/"static"]
STATIC_ROOT = BASE_DIR/"staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR/"media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"
FILE_UPLOAD_MAX_MEMORY_SIZE = 2*1024*1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 3*1024*1024
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
# Enable only behind the documented HTTPS reverse proxy.
if flag("DJANGO_HTTPS"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO","https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600
MAIL_MODE = os.environ.get("MAIL_MODE","console").lower()
if MAIL_MODE == "smtp":
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ.get("EMAIL_HOST","")
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT","465"))
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER","")
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD","")
    EMAIL_USE_SSL = flag("EMAIL_USE_SSL","1")
    EMAIL_USE_TLS = flag("EMAIL_USE_TLS","0")
    EMAIL_TIMEOUT = 15
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL","LUMEN <shop@example.test>")
