"""
WSGI config for DomainExplorer project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/2.2/howto/deployment/wsgi/
"""

import gc
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'DomainExplorer.settings.production')

application = get_wsgi_application()

# With gunicorn --preload this loads the graphs before the workers fork. Freezing them keeps the garbage
# collector from writing to their memory pages, which would give every worker its own copy.
import DomainExplorer.urls  # noqa: E402,F401

gc.collect()
gc.freeze()
