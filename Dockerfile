# syntax=docker/dockerfile:1
FROM python:3.11-slim-bookworm AS builder
WORKDIR /build
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY requirements.lock .
RUN pip install --no-cache-dir --prefix=/install -r requirements.lock
COPY modelwatch/ ./modelwatch/
RUN PYTHONPATH=/install/lib/python3.11/site-packages python -m modelwatch.model

FROM python:3.11-slim-bookworm AS runtime
ARG APP_REVISION=local
LABEL org.opencontainers.image.title="SignalTrace"
ENV APP_REVISION=$APP_REVISION PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
# Fix the Debian packages flagged by the runtime image scan. The serving image
# does not install Python packages, so remove pip and its vendored build tooling.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
        libpam0g libpam-modules libpam-modules-bin libpam-runtime libzstd1 \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y setuptools pip
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --from=builder /build/modelwatch ./modelwatch
COPY --from=builder /build/artifacts ./artifacts
RUN mkdir /data && chown 10001:10001 /data
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=2)"]
CMD ["uvicorn", "modelwatch.api:app", "--host", "0.0.0.0", "--port", "8000", "--limit-concurrency", "32"]
