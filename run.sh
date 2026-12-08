#!/usr/bin/env bash
# chay local: ./run.sh   (nho export BOT_TOKEN truoc, hoac tao file .env)
set -e
[ -f .env ] && export $(grep -v '^#' .env | xargs -d '\n') || true
pip install -q -r requirements.txt
exec python bot.py
