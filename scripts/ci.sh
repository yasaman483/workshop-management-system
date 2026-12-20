#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
suite=${1:-all}
case "$suite" in
  all|backend|integration|regression|frontend) ;;
  *) echo "Usage: bash scripts/ci.sh [all|backend|integration|regression|frontend]" >&2; exit 2 ;;
esac
python -c 'import sys; assert sys.version_info[:2] == (3,12), "Use Python 3.12"'
if [[ $suite == frontend || $suite == all ]]; then
  node -e "if (process.versions.node.split('.')[0] !== '24') throw Error('Use Node 24')"
  python -m pip install -r requirements.txt
else
  python -m pip install -r backend/requirements-ci.txt
fi
python -m pip check
if [[ $suite != frontend ]]; then
  (cd backend
   python -m compileall -q app tests scripts/check_backend.py
   ruff check --select E9,F app scripts/check_backend.py tests/integration)
fi
if [[ $suite == frontend || $suite == all ]]; then
  (cd frontend
   python -m compileall -q tests
   ruff check --select E9,F tests/{browser_smoke,vehicles_smoke,live_role_ui,browser_support,ci_server,run_browser,live_api_smoke}.py
   npm ci --no-fund --no-audit
   npm test
   npm run build)
  if [[ -z ${CI_CHROMIUM:-} ]]; then
    python -m playwright install chromium --only-shell
  fi
fi
if [[ -z ${POSTGRES_TEST_SERVER_URL:-} ]]; then
  db=$(docker run --rm -d -p 127.0.0.1::5432 -e POSTGRES_USER=workshop_ci -e POSTGRES_PASSWORD=local_ci_only postgres:17)
  trap 'docker stop "$db" >/dev/null' EXIT
  for i in {1..60}; do
    if docker exec "$db" pg_isready -q -h 127.0.0.1 -U workshop_ci -d postgres; then break; fi
    sleep 1
  done
  docker exec "$db" pg_isready -h 127.0.0.1 -U workshop_ci -d postgres
  addr=$(docker port "$db" 5432/tcp)
  export POSTGRES_TEST_SERVER_URL="postgresql+psycopg://workshop_ci:local_ci_only@$addr/postgres"
fi
if [[ $suite != frontend ]]; then
  target=$suite
  if [[ $target == backend ]]; then target=all; fi
  python backend/scripts/check_backend.py --suite "$target" --output backend/.pytest_cache/reports
fi
if [[ $suite == frontend || $suite == all ]]; then
  python backend/scripts/check_backend.py --suite browser --output frontend/test-results/ci
fi
echo "CI passed ($suite)"
