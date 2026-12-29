#!/bin/sh
# Starts ScamTrace on this computer. Needs Python 3.12 or newer.
set -e
cd "$(dirname "$0")/backend"
[ -d .venv ] || python3 -m venv .venv
echo "Getting ready. The first time can take a few minutes, please wait."
.venv/bin/python -m pip install -q -r requirements.txt
echo "Open http://localhost:8000 (press Ctrl+C here to stop)"
exec .venv/bin/python -m uvicorn app.main:app --port 8000 --no-access-log
