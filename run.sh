#!/bin/bash
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv || exit 1
fi
if [ ! -f .venv/.installed ]; then
  echo "Installing dependencies (first run only)..."
  .venv/bin/python -m pip install --upgrade pip -q
  .venv/bin/python -m pip install --no-compile -r requirements.txt || { echo "Install failed."; exit 1; }
  touch .venv/.installed
fi
.venv/bin/python -m handfx "$@"
