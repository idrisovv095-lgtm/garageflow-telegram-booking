#!/bin/sh
set -e
alembic upgrade head
if [ "$1" = "bot" ]; then
  exec python -m app.bot.main
fi
exec uvicorn app.web.main:app --host "${WEB_HOST:-0.0.0.0}" --port "${PORT:-${WEB_PORT:-8000}}"

