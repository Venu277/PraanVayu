#!/usr/bin/env bash
set -e

if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d "venv/Scripts" ]; then
    source venv/Scripts/activate
fi

python -m pytest tests -v
