"""
WSGI config for myproject project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
"""

import os
import sys
from pathlib import Path

import myproject
from django.core.wsgi import get_wsgi_application

project_root = str(Path(__file__).resolve().parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

settings_dir = str(Path(__file__).resolve().parent)

# Vercel may import the nested package through the repository-root namespace.
if settings_dir not in myproject.__path__:
    myproject.__path__.append(settings_dir)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')

application = get_wsgi_application()
