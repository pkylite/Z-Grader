"""
Z.Grader Gunicorn Configuration
=================================
Run: gunicorn -c gunicorn.conf.py "app:create_app()"
"""

import os
import multiprocessing

# Server socket
bind = f"{os.environ.get('ZGRADER_HOST', '0.0.0.0')}:{os.environ.get('ZGRADER_PORT', '5000')}"
backlog = 2048

# Worker processes
workers = int(os.environ.get("ZGRADER_WORKERS", multiprocessing.cpu_count() * 2 + 1))
worker_class = "gthread"
threads = int(os.environ.get("ZGRADER_THREADS", 2))
worker_connections = 1000
timeout = 300  # Long timeout for grading operations
keepalive = 5
graceful_timeout = 30

# Security
limit_request_line = 8190
limit_request_fields = 100
limit_request_field_size = 8190

# Logging
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("ZGRADER_LOG_LEVEL", "info")
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Process naming
proc_name = "zgrader"

# Server mechanics
preload_app = True
max_requests = 1000  # Restart workers after 1000 requests (prevents memory leaks)
max_requests_jitter = 50
