# syntax=docker/dockerfile:1
# =============================================================================
# CareerTrack — image of the Flask application served by Gunicorn
#   * target "runtime" (default): production image, no tests, non-root user
#   * target "test":   runtime + pytest + tests/ (used by the "tests" service)
# No secret is baked into the image: everything comes from environment variables.
# =============================================================================

ARG PYTHON_VERSION=3.12

# -----------------------------------------------------------------------------
# Stage 1 — build wheels (keeps compilers out of the final image)
# -----------------------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build
# Only requirements first: this layer stays cached while the code changes
COPY requirements.txt .
RUN pip wheel --wheel-dir /wheels -r requirements.txt

# -----------------------------------------------------------------------------
# Stage 2 — runtime image
# -----------------------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS runtime

LABEL org.opencontainers.image.title="CareerTrack" \
      org.opencontainers.image.description="Gestion et suivi des candidatures PFE (Flask + Gunicorn)"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FLASK_APP=run.py \
    FLASK_CONFIG=production \
    APP_PORT=8000

# Dedicated unprivileged user
RUN groupadd --system --gid 10001 careertrack \
 && useradd --system --uid 10001 --gid careertrack --home-dir /app --shell /usr/sbin/nologin careertrack

WORKDIR /app

COPY --from=builder /wheels /wheels
RUN pip install --no-index --find-links=/wheels /wheels/* \
 && rm -rf /wheels

# Application code only (see .dockerignore)
COPY --chown=careertrack:careertrack config.py run.py ./
COPY --chown=careertrack:careertrack app ./app
COPY --chown=careertrack:careertrack migrations ./migrations
COPY --chown=careertrack:careertrack scripts ./scripts
COPY --chown=careertrack:careertrack docker/gunicorn.conf.py ./docker/gunicorn.conf.py
COPY --chown=careertrack:careertrack docker/entrypoint.sh ./docker/entrypoint.sh

# Strip Windows CRLF line endings (safety net if Git converted the file) and make executable
RUN sed -i 's/\r$//' /app/docker/entrypoint.sh \
 && chmod 0755 /app/docker/entrypoint.sh

USER careertrack

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import os,urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('APP_PORT','8000'), timeout=4); sys.exit(0)" || exit 1

ENTRYPOINT ["/app/docker/entrypoint.sh"]
# Real entry point: run.py exposes "app = create_app(FLASK_CONFIG)"
CMD ["gunicorn", "--config", "docker/gunicorn.conf.py", "run:app"]

# -----------------------------------------------------------------------------
# Stage 3 — test image (pytest + test suite), never used in production
# -----------------------------------------------------------------------------
FROM runtime AS test

USER root
RUN pip install "pytest>=8.0"
COPY --chown=careertrack:careertrack pytest.ini ./
COPY --chown=careertrack:careertrack tests ./tests
USER careertrack

ENV FLASK_CONFIG=testing \
    SKIP_MIGRATIONS=1
HEALTHCHECK NONE
CMD ["python", "-m", "pytest", "-p", "no:cacheprovider"]
