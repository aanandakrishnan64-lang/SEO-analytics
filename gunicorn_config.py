"""Gunicorn configuration for SEO Analyzer Pro."""

import os

bind = os.environ.get("HOST", "0.0.0.0") + ":" + os.environ.get("PORT", "5000")
workers = int(os.environ.get("WORKERS", 4))
worker_class = "sync"
timeout = 120
keepalive = 5
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info")
preload_app = True
