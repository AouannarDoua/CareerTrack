"""Gunicorn settings for CareerTrack (values can be overridden by environment variables)."""
import os

bind = f"0.0.0.0:{os.environ.get('APP_PORT', '8000')}"

# The login rate limiter is kept in memory per process: one worker with several
# threads keeps it exact. Raise GUNICORN_WORKERS for more CPU parallelism
# (the limit then applies per worker).
workers = int(os.environ.get("GUNICORN_WORKERS", 1))
threads = int(os.environ.get("GUNICORN_THREADS", 8))
worker_class = "gthread"

timeout = int(os.environ.get("GUNICORN_TIMEOUT", 60))
graceful_timeout = 30
keepalive = 5

# Docker-friendly: tmp files in RAM, logs on stdout/stderr
worker_tmp_dir = "/dev/shm"
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("GUNICORN_LOG_LEVEL", "info")
access_log_format = '%({x-forwarded-for}i)s "%(r)s" %(s)s %(b)s %(L)ss "%(a)s"'

# Proxy headers are processed by werkzeug ProxyFix inside the app (one trusted hop)
forwarded_allow_ips = "*"
