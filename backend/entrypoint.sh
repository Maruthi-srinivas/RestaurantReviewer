#!/bin/sh
set -e

python - <<'PY'
import os
import time

from sqlalchemy import create_engine, text

url = os.environ["DATABASE_URL"]
engine = create_engine(url)
for attempt in range(60):
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("database ready")
        break
    except Exception as exc:
        print(f"waiting for database ({attempt + 1}/60): {exc}")
        time.sleep(1)
else:
    raise SystemExit("database did not become ready")
PY

alembic upgrade head
exec "$@"
