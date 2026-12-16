#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install -r requirements.txt
printf '\nTalentOS running: http://127.0.0.1:8000\nDemo admin: admin@talentos.demo | Password: Demo2026!\n'
python -m uvicorn server:app --host 127.0.0.1 --port 8000
