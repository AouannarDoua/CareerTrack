#!/bin/sh
# =============================================================================
# CareerTrack container entrypoint
#   1. wait until MySQL really accepts connections with the application account
#   2. apply the Flask-Migrate migrations (idempotent: only missing ones run)
#   3. optionally insert the demo data (idempotent: no duplicates)
#   4. start the command (Gunicorn by default)
# Data is never dropped or recreated here.
# =============================================================================
set -eu

log() { echo "[entrypoint] $*"; }

: "${SECRET_KEY:?SECRET_KEY is missing - check .env.docker}"
: "${MYSQL_HOST:=db}"
: "${MYSQL_PORT:=3306}"
: "${DB_WAIT_TIMEOUT:=90}"

if [ "${SKIP_DB_WAIT:-0}" != "1" ]; then
  log "Waiting for MySQL at ${MYSQL_HOST}:${MYSQL_PORT} (timeout ${DB_WAIT_TIMEOUT}s)..."
  python - <<'PY'
import os, sys, time
import pymysql

deadline = time.time() + int(os.environ.get("DB_WAIT_TIMEOUT", "90"))
database = os.environ.get("DB_WAIT_DATABASE") or os.environ.get("MYSQL_DATABASE", "careertrack")
last_error = None
while time.time() < deadline:
    try:
        conn = pymysql.connect(
            host=os.environ.get("MYSQL_HOST", "db"),
            port=int(os.environ.get("MYSQL_PORT", "3306")),
            user=os.environ.get("MYSQL_USER", ""),
            password=os.environ.get("MYSQL_PASSWORD", ""),
            database=database,
            connect_timeout=3,
        )
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
        conn.close()
        print("[entrypoint] MySQL is ready.")
        sys.exit(0)
    except Exception as exc:  # noqa: BLE001
        last_error = exc
        time.sleep(2)
print(f"[entrypoint] MySQL still unreachable: {last_error}", file=sys.stderr)
sys.exit(1)
PY
fi

if [ "${SKIP_MIGRATIONS:-0}" != "1" ]; then
  log "Applying database migrations (flask db upgrade)..."
  flask db upgrade
fi

case "$(echo "${SEED_DEMO_DATA:-false}" | tr '[:upper:]' '[:lower:]')" in
  1|true|yes|on)
    log "Inserting demo data (idempotent)..."
    python scripts/seed.py
    ;;
esac

log "Starting: $*"
exec "$@"
