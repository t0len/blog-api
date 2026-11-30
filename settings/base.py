
from datetime import timedelta



from django.urls import reverse_lazy  

from apps.blog.callbacks import (
    posts_all_active,
    posts_all_link,
    posts_drafts_active,
    posts_drafts_link,
    posts_published_active,
    posts_published_link,
)
from settings import conf
from settings.constants import(
    ACCESS_TOKEN_LIFETIME_MINUTES,
    AUTH_USER_MODEL_LABEL,
    AUTHS_APP,
    BLOG_APP,
    
    REFRESH_TOKEN_LIFETIME_DAYS,
)

BASE_DIR = conf.BASE_DIR
SECRET_KEY = conf.SECRET_KEY
ALLOWED_HOSTS = conf.ALLOWED_HOSTS
ENV_ID = conf.ENV_ID
REDIS_URL = conf.REDIS_URL

DEBUG = False

DJANGO_APPS = [
    "unfold",
    "unfold.contrib.filters",
    "unfold.contrib.forms",
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt',
    
]

LOCAL_APPS = [
    AUTHS_APP,
    BLOG_APP,
]

INSTALLED_APPS = DJANGO_APPS + LOCAL_APPS

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'settings.urls'
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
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

WSGI_APPLICATION = 'settings.wsgi.application'
ASGI_APPLICATION = 'settings.asgi.application'
AUTH_USER_MODEL = AUTH_USER_MODEL_LABEL
LOGIN_URL = "/admin/login/"
LOGIN_REDIRECT_URL = "/admin/"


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

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'



REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
            'rest_framework.permissions.IsAuthenticated',
        ),
}


SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=ACCESS_TOKEN_LIFETIME_MINUTES),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=REFRESH_TOKEN_LIFETIME_DAYS),
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}
CELERY_BROKER_URL = REDIS_URL
DEFAULT_FROM_EMAIL = 'noreply@blog.local'
LOGGING = {
    'version': 1,
    'disable_existing_loggers' : False,
    'handlers': {
        "file": {
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'blog.log',
        },
    },
    "root": {
        "handlers": ["file"],
        "level": "INFO",
    },
}

UNFOLD = {
    "SITE_TITLE": "Blog",
    "SITE_HEADER": "Blog",
    "SITE_SUBHEADER": "Content admin",
    "SITE_SYMBOL": "edit_note",
    "SITE_DROPDOWN": [
        {
            "icon": "code",
            "title": "GitHub repository",
            "link": "https://github.com/t0len/blog-api",
        },
        {
            "icon": "menu_book",
            "title": "Unfold docs",
            "link": "https://unfoldadmin.com/docs/",
        },
    ],
    "COLORS": {
        "primary": {
            "50": "oklch(98.4% 0.014 180.72)",
            "100": "oklch(95.3% 0.051 180.801)",
            "200": "oklch(91% 0.096 180.426)",
            "300": "oklch(85.5% 0.138 181.071)",
            "400": "oklch(77.7% 0.152 181.912)",
            "500": "oklch(70.4% 0.14 182.503)",
            "600": "oklch(60% 0.118 184.704)",
            "700": "oklch(51.1% 0.096 186.391)",
            "800": "oklch(43.7% 0.078 188.216)",
            "900": "oklch(38.6% 0.063 188.416)",
            "950": "oklch(27.7% 0.046 192.524)",
        },
    },
    "ENVIRONMENT": "apps.blog.callbacks.environment_callback",
    "COMMAND": {
        "search_models": True,
    },
    "SIDEBAR": {
        "show_search": False,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "Overview",
                "items": [
                    {
                        "title": "Dashboard",
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                ],
            },
            {
                "title": "Content",
                "separator": True,
                "items": [
                    {
                        "title": "Posts",
                        "icon": "article",
                        "link": reverse_lazy("admin:blog_post_changelist"),
                        "badge": "apps.blog.callbacks.drafts_badge",
                        "badge_variant": "warning",
                    },
                    {
                        "title": "Comments",
                        "icon": "chat",
                        "link": reverse_lazy("admin:blog_comment_changelist"),
                    },
                    {
                        "title": "Categories",
                        "icon": "category",
                        "link": reverse_lazy("admin:blog_category_changelist"),
                    },
                    {
                        "title": "Tags",
                        "icon": "sell",
                        "link": reverse_lazy("admin:blog_tag_changelist"),
                    },
                ],
            },
            {
                "title": "Users & Access",
                "separator": True,
                "items": [
                    {
                        "title": "Users",
                        "icon": "group",
                        "link": reverse_lazy("admin:auths_user_changelist"),
                        "permission": "apps.blog.callbacks.superuser_required",
                    },
                    {
                        "title": "Groups",
                        "icon": "lock",
                        "link": reverse_lazy("admin:auth_group_changelist"),
                        "permission": "apps.blog.callbacks.superuser_required",
                    },
                ],
            },
        ],
    },
    "TABS": [
        {
            "models": ["blog.post"],
            "items": [
                {
                    "title": "All",
                    "link": posts_all_link,
                    "active": posts_all_active,
                },
                {
                    "title": "Published",
                    "link": posts_published_link,
                    "active": posts_published_active,
                },
                {
                    "title": "Drafts",
                    "link": posts_drafts_link,
                    "active": posts_drafts_active,
                },
            ],
        },
    ],
"DASHBOARD_CALLBACK": "apps.blog.callbacks.dashboard_callback",
}