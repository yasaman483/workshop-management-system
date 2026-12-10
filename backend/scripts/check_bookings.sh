#!/usr/bin/env bash
# Run inside the backend container: bash scripts/check_bookings.sh
set -euo pipefail
cd "$(dirname "$0")/.."

booking_test_server="${POSTGRES_TEST_SERVER_URL:-${DATABASE_URL:-}}"
if [[ "$booking_test_server" != postgresql* ]]; then
  echo 'Set POSTGRES_TEST_SERVER_URL to a PostgreSQL server URL with CREATEDB permission.' >&2
  exit 1
fi

mkdir -p docs/evidence
echo '1/2: Backend regression suite (SQLite; PostgreSQL-only cases are skipped)'
if DATABASE_URL=sqlite:// POSTGRES_TEST_SERVER_URL= MIGRATION_TEST_DATABASE_URL= \
  python -m pytest -q --tb=short --junitxml=docs/evidence/backend-sqlite.xml \
  > docs/evidence/backend-sqlite.txt 2>&1; then
  tail -n 4 docs/evidence/backend-sqlite.txt
else
  cat docs/evidence/backend-sqlite.txt
  exit 1
fi

echo '2/2: Real PostgreSQL constraints, concurrency, migrations and TCP HTTP'
if POSTGRES_TEST_SERVER_URL="$booking_test_server" BOOKING_EVIDENCE_DIR=docs/evidence \
  python -m pytest tests/bookings -k postgres -q --tb=short \
  --junitxml=docs/evidence/bookings-postgres.xml \
  > docs/evidence/bookings-postgres.txt 2>&1; then
  tail -n 4 docs/evidence/bookings-postgres.txt
else
  cat docs/evidence/bookings-postgres.txt
  exit 1
fi

echo 'PASS: logs, JUnit XML and redacted HTTP responses are in backend/docs/evidence.'
