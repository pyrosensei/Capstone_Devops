#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m modelwatch.model
exec python -m uvicorn modelwatch.api:app --host 127.0.0.1 --port "${MODELWATCH_PORT:-8085}"
