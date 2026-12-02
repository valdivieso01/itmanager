"""
Django settings for tesis project.

Generated for IT Manager - Sistema de Gestión de Documentación y Activos TI.
Configured for reproducible development, containerized production, and turnkey Vercel deployment.
"""

import base64
import hashlib
import os
import dj_database_url

# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Detectar entorno de ejecución en Vercel
IS_VERCEL = os.environ.get('VERCEL') == '1'

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-insecure-itmanager-default-dev-key-change-in-production-1234567890'
)


def _resolve_fernet_key():
    default_key = 'Ew3agqdDqKSwtEGoOfritlB_q_Hf4Cv0WhIgxKFW5_A='
    raw = os.environ.get('FIELD_ENCRYPTION_KEY', '').strip().strip('"').strip("'")
    if not raw:
        return default_key
    try:
        decoded = base64.urlsafe_b64decode(raw.encode('utf-8'))
        if len(decoded) == 32:
            # Re-codificar en base64 canónico (requerido por cryptography >= 44 / Rust base64 estricto)
            return base64.urlsafe_b64encode(decoded).decode('utf-8')
    except Exception:
        pass
    # Si el usuario definió una frase o clave no-base64 en Vercel, derivar una clave Fernet válida de 32 bytes
    return base64.urlsafe_b64encode(hashlib.sha256(raw.encode('utf-8')).digest()).decode('utf-8')


# Clave Fernet de 32 bytes para cifrado de campos en base de datos (django-encrypted-model-fields)
FIELD_ENCRYPTION_KEY = _resolve_fernet_key()

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DEBUG', 'True' if not IS_VERCEL else 'False').lower() in ('true', '1', 't')

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1,.vercel.app,.now.sh,*').split(',')
    if host.strip()
]

# Dominios autorizados para envío de formularios (evita 403 Forbidden de CSRF en Vercel)
CSRF_TRUSTED_ORIGINS = [
    'https://*.vercel.app',
    'https://*.now.sh',
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]


# Application definition

INSTALLED_APPS = [
    'registration',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third party apps
    'ckeditor',
    'ckeditor_uploader',
    'qr_code',
    'encrypted_model_fields',
    'crispy_forms',
    'crispy_bootstrap4',
    'private_storage',
    'simple_history',
    'django_extensions',
    # Local apps
    'core.apps.CoreConfig',
    'profiles.apps.ProfilesConfig',
    'messenger.apps.MessengerConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'simple_history.middleware.HistoryRequestMiddleware',
]

ROOT_URLCONF = 'tesis.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'tesis.wsgi.application'


# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases
# Fallback elástico: detecta DATABASE_URL o POSTGRES_URL (Vercel Neon/Postgres), o /tmp/db.sqlite3 en Vercel
default_sqlite_path = '/tmp/db.sqlite3' if IS_VERCEL else os.path.join(BASE_DIR, 'db.sqlite3')
database_connection_url = (
    os.environ.get('DATABASE_URL')
    or os.environ.get('POSTGRES_URL')
    or os.environ.get('POSTGRES_PRISMA_URL')
    or f"sqlite:///{default_sqlite_path}"
)

DATABASES = {
    'default': dj_database_url.config(
        default=database_connection_url,
        conn_max_age=600,
    )
}


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = 'es-ar'

TIME_ZONE = 'America/Argentina/Buenos_Aires'

USE_I18N = True

USE_L10N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# WhiteNoise: compresión, caché y fallback dinámico a finders (evita fallos de manifest en Vercel)
WHITENOISE_USE_FINDERS = True

# Media files & Vercel Blob persistent cloud storage
USE_VERCEL_BLOB = bool(os.environ.get('BLOB_READ_WRITE_TOKEN', '').strip())
MEDIA_URL = '/media/'
MEDIA_ROOT = '/tmp/media' if IS_VERCEL else os.path.join(BASE_DIR, 'media')

STORAGES = {
    'default': {
        'BACKEND': 'tesis.blob_storage.VercelBlobStorage' if USE_VERCEL_BLOB else 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

# Configuración de almacenamiento privado autenticado (django-private-storage)
PRIVATE_STORAGE_ROOT = os.environ.get('PRIVATE_STORAGE_ROOT', MEDIA_ROOT)
PRIVATE_STORAGE_AUTH_FUNCTION = 'private_storage.permissions.allow_authenticated'

# Crispy Forms
CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap4'
CRISPY_TEMPLATE_PACK = 'bootstrap4'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CKEditor
CKEDITOR_UPLOAD_PATH = 'uploads/'
CKEDITOR_IMAGE_BACKEND = 'pillow'
CKEDITOR_CONFIGS = {
    'default': {
        'toolbar': 'full',
        'height': 420,
        'width': '100%',
    },
}

# Auth redirects
LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'home'

# Emails en desarrollo (escritos en sent_emails o /tmp en Vercel)
EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
EMAIL_FILE_PATH = '/tmp/sent_emails' if IS_VERCEL else os.path.join(BASE_DIR, 'sent_emails')
