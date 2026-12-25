#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> ruff check"
python3 -m ruff check sistrum tests

echo "==> ruff format --check"
python3 -m ruff format --check sistrum tests

echo "==> pytest"
python3 -m pytest -q

echo "==> sistrum check (dogfood)"
python3 -m sistrum.cli check

echo "verify-all: OK"