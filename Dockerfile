# GLI service image (brief phase 4, plan 05-06).
#
# Base: python:3.14-alpine3.24, pinned by the registry index digest below (DECISIONS D-01). The digest
# was read from the registry tag listing on 2026-11-25 (tag last_updated 2026-11-12) and equals the
# value the research recorded; re-read it again at gate G4 and change both FROM lines together.
# The index covers linux/amd64 and linux/arm64, so one file builds both architectures with no
# per-architecture branch. Alpine 3.24 ships sqlite-libs 3.53.4, above the WAL-reset floor (3.51.3).
#
# uv is pinned to one exact version: the one that wrote uv.lock (DECISIONS K152).
# Nothing here installs a compiler or an apk package: every locked runtime wheel is musllinux or pure
# (checked statically by tests/service/test_svc_image_static.py), so --no-build is safe.
# Secrets never enter the image: they are mounted as files at run time (see compose.yaml).

FROM python:3.14-alpine3.24@sha256:5862d971d1f0ae26b258cefa4e893556b1d3aba81bd2ff30888704ad378bab67 AS builder

RUN pip install --no-cache-dir uv==0.11.32

ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --no-build

COPY src/ src/
RUN uv sync --frozen --no-dev --no-editable


FROM python:3.14-alpine3.24@sha256:5862d971d1f0ae26b258cefa4e893556b1d3aba81bd2ff30888704ad378bab67

RUN adduser -D -H -u 10001 gli && mkdir -p /data && chown gli:gli /data

COPY --from=builder /app/.venv /app/.venv
COPY methodology/ /app/methodology/

# Build-time floor check: the tuple must equal gli.store.db.MIN_SQLITE (a static test enforces this).
RUN python -I -c "import sqlite3; assert sqlite3.sqlite_version_info >= (3, 51, 3), sqlite3.sqlite_version"

ENV GLI_DB=/data/gli.db GLI_METHODOLOGY=/app/methodology/gli-v1.0.toml PATH=/app/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1

USER gli

# The directory is the volume: WAL needs the -wal, -shm and .lock files beside the database.
VOLUME ["/data"]

EXPOSE 8080

HEALTHCHECK --interval=60s --timeout=5s --start-period=30s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1

ENTRYPOINT ["gli"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8080"]
