import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

# .env dosyası varsa yükle (python-dotenv kuruluysa). Gerçek ortam değişkenleri
# .env değerlerinin önüne geçer. .env asla repoya eklenmemeli.
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / '.env')
except ImportError:  # python-dotenv zorunlu değil
    pass


def env_bool(name, default):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def env_list(name, default):
    value = os.environ.get(name)
    if value is None:
        return default
    return [item.strip() for item in value.split(',') if item.strip()]


# SECURITY
# DEBUG yalnızca yerel geliştirme içindir. Üretimde DJANGO_DEBUG=False verilmeli.
DEBUG = env_bool('DJANGO_DEBUG', True)

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if DEBUG:
        # Yalnızca yerel geliştirme için; üretimde kullanılamaz.
        SECRET_KEY = 'dev-only-insecure-key-do-not-use-in-production'
    else:
        raise ImproperlyConfigured(
            'DJANGO_SECRET_KEY ortam değişkeni tanımlı olmalı '
            '(DJANGO_DEBUG=False iken varsayılan anahtar kullanılmaz).'
        )

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', ['127.0.0.1', 'localhost'])

# Render sunucunun adresini kendisi verir (ör. obumu-backend.onrender.com).
RENDER_EXTERNAL_HOSTNAME = os.environ.get('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Yönetici paneli formları HTTPS adresinden gönderilebilsin.
CSRF_TRUSTED_ORIGINS = env_list('CSRF_TRUSTED_ORIGINS', []) + [
    f'https://{host}' for host in ALLOWED_HOSTS
    if host not in ('127.0.0.1', 'localhost') and not host.startswith('.')
]


# APPLICATIONS
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # REST API
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',

    # OBUMU Applications
    'users',
    'restaurants',
    'products',
    'reviews',
    'favorites',
    'stats',
    'audit',
    'business',
    'moderation',
    'promotions',
    'feedback',
]


# MIDDLEWARE
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # Yönetici panelinin CSS/JS dosyalarını sunucu kendisi verir.
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# URL CONFIGURATION
ROOT_URLCONF = 'config.urls'


# TEMPLATES
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


WSGI_APPLICATION = 'config.wsgi.application'


# DATABASE
# DATABASE_URL verilirse PostgreSQL (Neon) kullanılır, verilmezse yerel SQLite.
# Örnek: postgresql://kullanici:sifre@ep-xxx.neon.tech/neondb?sslmode=require
# Bağlantı adresi şifre içerir: yalnızca .env dosyasına yazılır, koda yazılmaz.
def database_from_url(url):
    from urllib.parse import parse_qsl, unquote, urlsplit

    parts = urlsplit(url)
    if parts.scheme not in ('postgres', 'postgresql'):
        raise ImproperlyConfigured(
            'DATABASE_URL "postgresql://" ile başlamalı.'
        )
    return {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': unquote(parts.path.lstrip('/')),
        'USER': unquote(parts.username or ''),
        'PASSWORD': unquote(parts.password or ''),
        'HOST': parts.hostname or '',
        'PORT': str(parts.port or ''),
        # sslmode=require gibi parametreler sürücüye aynen iletilir.
        'OPTIONS': dict(parse_qsl(parts.query)),
        'CONN_MAX_AGE': 60,
        'CONN_HEALTH_CHECKS': True,
    }


DATABASE_URL = os.environ.get('DATABASE_URL', '').strip()
# `manage.py test` her zaman yerel SQLite kullanır: testler ortak Neon
# veritabanında test_ veritabanı açıp silmesin ve hızlı kalsın.
if DATABASE_URL and 'test' not in sys.argv:
    DATABASES = {'default': database_from_url(DATABASE_URL)}
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }


# PASSWORD VALIDATION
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


# Testler çok sayıda kullanıcı/parola oluşturur; yavaş PBKDF2 yerine hızlı
# hasher yalnızca `manage.py test` sırasında kullanılır.
if 'test' in sys.argv:
    PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


# LANGUAGE AND TIME
LANGUAGE_CODE = 'tr'
TIME_ZONE = 'Europe/Istanbul'
USE_I18N = True
USE_TZ = True


# STATIC FILES
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'


# MEDIA FILES (yüklenen fotoğraflar)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# CLOUDINARY_URL verilirse fotoğraflar Cloudinary'de saklanır. Render gibi
# sunucularda disk kalıcı değildir; yeniden başlatınca yerel dosyalar silinir.
CLOUDINARY_URL = os.environ.get('CLOUDINARY_URL', '').strip()
STORAGES = {
    'default': {
        'BACKEND': (
            'config.storage.CloudinaryMediaStorage' if CLOUDINARY_URL
            else 'django.core.files.storage.FileSystemStorage'
        ),
    },
    'staticfiles': {
        'BACKEND': (
            'django.contrib.staticfiles.storage.StaticFilesStorage' if DEBUG
            else 'whitenoise.storage.CompressedManifestStaticFilesStorage'
        ),
    },
}


# REST FRAMEWORK
# Varsayılan izin IsAuthenticated: herkese açık olması gereken her endpoint
# permission_classes ile AÇIKÇA AllowAny / IsAuthenticatedOrReadOnly vermelidir.
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_THROTTLE_RATES': {
        # ScopedRateThrottle ile login/register uçlarında kaba kuvveti sınırlar.
        'login': os.environ.get('THROTTLE_LOGIN_RATE', '10/min'),
        'register': os.environ.get('THROTTLE_REGISTER_RATE', '10/hour'),
        'resend_verification': os.environ.get('THROTTLE_RESEND_RATE', '5/hour'),
        # Ziyaret/tıklama kaydı (herkese açık uçlar) için kötüye kullanım sınırı.
        'tracking': os.environ.get('THROTTLE_TRACKING_RATE', '120/min'),
        # "Sorun bildir" formu (herkese açık) için sınır.
        'feedback': os.environ.get('THROTTLE_FEEDBACK_RATE', '5/hour'),
    },
}


# USERS MODULE
# E-posta doğrulama bağlantısının önekü. Gerçek ortamda domain ile değiştirilmeli.
EMAIL_VERIFICATION_BASE_URL = (
    os.environ.get('EMAIL_VERIFICATION_BASE_URL')
    # Render'da verilmezse sunucunun kendi https adresi kullanılır.
    or os.environ.get('RENDER_EXTERNAL_URL')
    or 'http://127.0.0.1:8000'
)

# Sitenin (frontend) herkese görünen adresi: site haritası ve robots.txt bununla yazılır.
SITE_URL = os.environ.get('SITE_URL', 'https://obumu.com.tr')

# KVKK: yayındaki Aydınlatma Metni / Kullanım Koşulları sürümü (ör. "1").
# Boşsa (metinler henüz yayınlanmadıysa) üyelikte onay istenmez. Metin
# değişince yeni sürüm yazılır; kullanıcılardan yeniden onay istenir.
LEGAL_TERMS_VERSION = os.environ.get('LEGAL_TERMS_VERSION', '').strip()

# Profil fotoğrafı üst sınırı (bayt). Varsayılan 5 MB.
PROFILE_PHOTO_MAX_BYTES = int(
    os.environ.get('PROFILE_PHOTO_MAX_BYTES', 5 * 1024 * 1024)
)

# Yorum fotoğrafı başına üst sınır (bayt). Varsayılan 5 MB; yorum başına en fazla 5 fotoğraf.
REVIEW_PHOTO_MAX_BYTES = int(
    os.environ.get('REVIEW_PHOTO_MAX_BYTES', 5 * 1024 * 1024)
)


# CORS SETTINGS
CORS_ALLOWED_ORIGINS = env_list(
    'CORS_ALLOWED_ORIGINS',
    [
        'http://localhost:3000',
        'http://127.0.0.1:3000',
        'http://localhost:5173',
        'http://127.0.0.1:5173',
    ],
)


# EMAIL
# Sırlar yalnızca .env'de durur, kaynak koda yazılmaz.
# EMAIL_HOST_USER ve EMAIL_HOST_PASSWORD doluysa gerçek SMTP kullanılır (Gmail
# için: smtp.gmail.com, 587, TLS ve Google "uygulama şifresi"). İkisi de boşsa
# e-postalar terminale yazdırılır (yerel geliştirme). EMAIL_BACKEND verilirse o geçerlidir.
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '').strip()
# Google uygulama şifresi boşluklu gösterilir ("abcd efgh ..."); boşluklar atılır.
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '').replace(' ', '')
EMAIL_USE_SSL = env_bool('EMAIL_USE_SSL', False)
EMAIL_USE_TLS = env_bool('EMAIL_USE_TLS', not EMAIL_USE_SSL)
EMAIL_TIMEOUT = int(os.environ.get('EMAIL_TIMEOUT', 15))  # SMTP takılırsa istek beklemesin
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND') or (
    'django.core.mail.backends.smtp.EmailBackend'
    if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD
    else 'django.core.mail.backends.console.EmailBackend'
)
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL') or (
    f'OBUMU <{EMAIL_HOST_USER}>' if EMAIL_HOST_USER else 'OBUMU <webmaster@localhost>'
)


# ÜRETİM GÜVENLİĞİ (DEBUG kapalıyken)
if not DEBUG:
    # Render HTTPS'i önde sonlandırır; gerçek protokolü bu başlıktan öğreniriz.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = env_bool('DJANGO_SECURE_SSL_REDIRECT', True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.environ.get('DJANGO_HSTS_SECONDS', 3600))
    SECURE_CONTENT_TYPE_NOSNIFF = True


# LOGGING
# Hatalar terminale (Render'da "Logs" sekmesine) yazılır. Varsayılan Django ayarı
# DEBUG kapalıyken hataları hiçbir yere yazmaz.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'simple': {'format': '{asctime} {levelname} {name}: {message}', 'style': '{'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'simple'},
    },
    'root': {'handlers': ['console'], 'level': os.environ.get('LOG_LEVEL', 'INFO')},
    'loggers': {
        'django': {'handlers': ['console'], 'level': 'INFO', 'propagate': False},
    },
}


# DEFAULT PRIMARY KEY
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# İşletme panelinden yüklenen restoran kapağı / ürün fotoğrafı üst sınırı.
BUSINESS_PHOTO_MAX_BYTES = int(
    os.environ.get('BUSINESS_PHOTO_MAX_BYTES', 5 * 1024 * 1024)
)
