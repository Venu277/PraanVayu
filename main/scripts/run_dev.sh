#!/usr/bin/env bash
set -e

# Activate venv if present
if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d "venv/Scripts" ]; then
    source venv/Scripts/activate
fi

# Run uvicorn
python -m uvicorn main.main:app --host 127.0.0.1 --port 8000 --reload
