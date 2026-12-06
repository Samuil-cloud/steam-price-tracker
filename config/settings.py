from pathlib import Path
import os

from dotenv import load_dotenv


# BASE_DIR — корень проекта, папка, где лежит manage.py.
BASE_DIR = Path(__file__).resolve().parent.parent

# Читаем переменные из файла .env рядом с manage.py.
load_dotenv(BASE_DIR / ".env")


# Секретный ключ. Для локального учебного проекта берём из .env.
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-insecure-key-change-me")

# DEBUG=1 в .env включает режим разработки.
DEBUG = os.getenv("DEBUG", "1") == "1"

# Локальный запуск + возможные туннели для демонстрации.
ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    ".ngrok-free.app",
    ".trycloudflare.com",
]

# Нужно для POST-форм через ngrok/cloudflared, иначе будет CSRF error.
CSRF_TRUSTED_ORIGINS = [
    "https://*.ngrok-free.app",
    "https://*.trycloudflare.com",
]


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Планировщик с хранением задач и журнала запусков в БД.
    "django_apscheduler",

    # Наше приложение трекера.
    "tracker",
]


MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "config.urls"


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",

        # Общая папка templates/ в корне проекта: там будет base.html.
        "DIRS": [BASE_DIR / "templates"],

        # Django также ищет шаблоны внутри tracker/templates/.
        "APP_DIRS": True,

        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


WSGI_APPLICATION = "config.wsgi.application"


# SQLite с настройками под три процесса: runserver + runscheduler + runbot.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {
            # Сколько секунд ждать освобождения блокировки SQLite.
            "timeout": 20,

            # WAL: читатели не блокируют писателя.
            # synchronous=NORMAL: быстрее, достаточно надёжно для локального MVP.
            # foreign_keys=ON: включаем проверку внешних ключей.
            "init_command": (
                "PRAGMA journal_mode=WAL; "
                "PRAGMA synchronous=NORMAL; "
                "PRAGMA foreign_keys=ON;"
            ),

            # IMMEDIATE: транзакция сразу берёт write-lock,
            # меньше шанс поймать database is locked.
            "transaction_mode": "IMMEDIATE",
        },
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


LANGUAGE_CODE = "ru-ru"

# tzdata в requirements.txt нужен, чтобы это работало на Windows.
TIME_ZONE = "Asia/Almaty"

USE_I18N = True

# Храним даты в UTC, показываем в локальном часовом поясе.
USE_TZ = True


STATIC_URL = "static/"

# Общая папка static/ в корне проекта.
STATICFILES_DIRS = [BASE_DIR / "static"]

# Куда collectstatic соберёт файлы, если понадобится.
STATIC_ROOT = BASE_DIR / "staticfiles"


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Auth-редиректы. Сами страницы входа/регистрации сделаем позже.
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"


# Настройки Steam.
STEAM_CC = os.getenv("STEAM_CC", "us")
STEAM_LANG = os.getenv("STEAM_LANG", "ru")

# Telegram-бот. Заполнится в .env перед шагом с ботом.
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
BOT_USERNAME = os.getenv("BOT_USERNAME", "")

# django-apscheduler: ручной запуск джобы из админки разрешён до 60 секунд.
APSCHEDULER_RUN_NOW_TIMEOUT = 60

# Загруженные пользователем файлы (аватарки).
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

