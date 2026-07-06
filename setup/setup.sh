#!/usr/bin/env bash
# setup.sh — stand up the sample data for the FSQL examples.
#
#   ./setup/setup.sh              # local sources only (no servers needed)
#   ./setup/setup.sh --with-servers   # also start PostgreSQL/MySQL/MinIO
#
# Local mode creates, under data/:
#   *.csv  exposure.avro  adverse_events.parquet  sites.db  labs.db
# so every notebook that uses only local sources runs with no external
# services. --with-servers additionally starts the docker databases and loads
# subjects->PostgreSQL, labs->MySQL, adverse_events->MinIO/S3.
#
# Requirements: python3, and `jenner` on PATH (override with JENNER=/path).
# --with-servers also needs Docker and a jenner built with the `s3` feature.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$HERE")"
cd "$ROOT"

JENNER="${JENNER:-jenner}"
export FSQL_DATA_DIR="$ROOT/data"
mkdir -p "$FSQL_DATA_DIR"

echo "==> 1/3  Writing canonical CSV extracts (seed.py)"
python3 setup/seed.py

echo "==> 2/3  Building local avro/parquet/sqlite sources (Jenner)"
"$JENNER" setup/build_files.jenner "$ROOT"

if [[ "${1:-}" == "--with-servers" ]]; then
  echo "==> 3/3  Starting PostgreSQL / MySQL / MinIO (docker compose)"
  docker compose -f setup/docker-compose.yml up -d
  echo "    waiting for databases to become healthy..."
  for svc in postgres mysql minio; do
    until [ "$(docker inspect -f '{{.State.Health.Status}}' \
        "$(docker compose -f setup/docker-compose.yml ps -q $svc)" \
        2>/dev/null)" = "healthy" ]; do sleep 2; done
    echo "    $svc healthy"
  done
  echo "    loading subjects->PostgreSQL, labs->MySQL, ae->MinIO/S3"
  JENNER_S3_ENDPOINT="${JENNER_S3_ENDPOINT:-http://localhost:9000}" \
  AWS_ACCESS_KEY_ID="${AWS_ACCESS_KEY_ID:-minioadmin}" \
  AWS_SECRET_ACCESS_KEY="${AWS_SECRET_ACCESS_KEY:-minioadmin}" \
    "$JENNER" setup/load_servers.jenner "$ROOT"
else
  echo "==> 3/3  Skipping servers (run with --with-servers to include them)"
fi

echo
echo "Done. Data is in $FSQL_DATA_DIR"
echo "Open the notebooks under notebooks/en (or a language under i18n/)."
