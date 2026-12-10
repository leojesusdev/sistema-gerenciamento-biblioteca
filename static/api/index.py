"""Ponto de entrada da aplicação na Vercel."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app  # noqa: E402

# A Vercel importa este módulo e usa `app` como aplicação WSGI.
