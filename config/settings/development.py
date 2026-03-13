"""Settings de développement."""
from .base import *  # noqa

DEBUG = True

INSTALLED_APPS += ['django.contrib.admindocs']

# Afficher les emails dans la console en dev
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
