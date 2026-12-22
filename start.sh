#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

echo "========================================"
echo "   Starting Kelasa Connect..."
echo "========================================"

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/4] Creating virtual environment..."
  python3 -m venv .venv
fi

echo "[2/4] Ensuring dependencies are installed..."
.venv/bin/pip install -q -r backend/requirements.txt

if [ ! -f "backend/instance/kelasa_connect.db" ]; then
  echo "[3/4] Seeding initial demo database..."
  .venv/bin/python backend/scripts/seed_data.py
else
  echo "[3/4] Database already exists. Skipping seed."
fi

echo "[4/4] Starting server at http://127.0.0.1:5000 ..."
if command -v open >/dev/null 2>&1; then
  (sleep 1 && open "http://127.0.0.1:5000") &
elif command -v xdg-open >/dev/null 2>&1; then
  (sleep 1 && xdg-open "http://127.0.0.1:5000") &
fi

exec .venv/bin/python backend/run.py
