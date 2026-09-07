#!/usr/bin/env bash
set -euo pipefail

echo "Waiting for database to be ready..."
python - << 'PYEOF'
import time
import sys
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from app.core.config import settings

for attempt in range(30):
    try:
        engine = create_engine(settings.DATABASE_URL)
        conn = engine.connect()
        conn.close()
        print("Database is ready.")
        sys.exit(0)
    except OperationalError:
        print(f"Database not ready yet (attempt {attempt + 1}/30), retrying...")
        time.sleep(2)

print("Database did not become ready in time.")
sys.exit(1)
PYEOF

echo "Running database migrations..."
alembic upgrade head

echo "Starting application..."
exec "$@"
