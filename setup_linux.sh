#!/usr/bin/env bash
# BankInsight 360 - setup on Ubuntu/Linux (and macOS). Creates .venv, installs packages, checks the install.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3, 11), "Python 3.11+ required"' || { echo "Python 3.11 or newer is required"; exit 1; }
"$PY" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
[ -f .env ] || { cp .env.example .env; echo "Created .env from .env.example - edit it with your PostgreSQL settings."; }
.venv/bin/python scripts/verify_installation.py || true
echo
echo "Next: edit .env, then run:  .venv/bin/python scripts/update_data.py   and   ./run_linux.sh"
