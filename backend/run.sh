#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
else
  source .venv/bin/activate
fi
if [ ! -f .env ]; then
  echo "Copy .env.example to .env and set GROQ_API_KEY + SECRET_KEY"
  exit 1
fi
export PYTHONPATH=.
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000