# ═══════════════════════════════════════════
# Z.Grader — Production Docker Image
# ═══════════════════════════════════════════

# Stage 1: Build
FROM python:3.11-slim AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim AS runtime

LABEL maintainer="Z.Grader Team"
LABEL description="AI-powered grading system for cybersecurity and network exams"
LABEL version="1.0.0"

# Install runtime dependencies (tshark for PCAP analysis)
RUN apt-get update && apt-get install -y --no-install-recommends \
    tshark \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -r zgrader \
    && useradd -r -g zgrader -d /app -s /sbin/nologin zgrader

# Copy Python packages from builder
COPY --from=builder /install /usr/local

# Set working directory
WORKDIR /app

# Copy application code
COPY --chown=zgrader:zgrader . .

# Create necessary directories with correct permissions
RUN mkdir -p uploads results logs hitl config \
    && chown -R zgrader:zgrader uploads results logs hitl config

# Switch to non-root user
USER zgrader

# Environment defaults
ENV ZGRADER_ENV=production \
    ZGRADER_HOST=0.0.0.0 \
    ZGRADER_PORT=5000 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:${ZGRADER_PORT}/health || exit 1

# Expose port
EXPOSE ${ZGRADER_PORT}

# Run with Gunicorn in production
CMD ["gunicorn", "-c", "gunicorn.conf.py", "app:create_app()"]