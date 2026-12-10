"""Isolated local simulation. Never points at the real PostgreSQL database."""
import os
from django.core.exceptions import ImproperlyConfigured
if os.getenv('DATABASE_URL') or os.getenv('RENDER') or os.getenv('RENDER_EXTERNAL_HOSTNAME'):
    raise ImproperlyConfigured('Demonstração local: retire DATABASE_URL/RENDER do ambiente. Nenhuma conexão de produção é permitida.')
from .settings import *  # noqa: F403,E402
if not DEBUG:  # noqa: F405
    raise ImproperlyConfigured('Use DEBUG=True apenas para a demonstração local.')
DEMO_MODE = True
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'comercializa_analise.sqlite3'}}  # noqa: F405
