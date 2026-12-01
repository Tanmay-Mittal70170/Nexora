"""Gunicorn production configuration for Nexora Labs."""

import multiprocessing
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '5000')}"
# Single worker with gthread preserves in-memory rate limiter / ring-buffer telemetry
# while handling concurrent I/O; scale workers when using Redis-backed rate limiting.
workers = int(os.environ.get("WEB_CONCURRENCY", min(2, max(1, multiprocessing.cpu_count()))))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", 4))
timeout = int(os.environ.get("GUNICORN_TIMEOUT", 60))
keepalive = 5
max_requests = 1000
max_requests_jitter = 100
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info").lower()
