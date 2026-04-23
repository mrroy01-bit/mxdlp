#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

BINARY_NAME="${MX_DLP_BINARY_NAME:-mx-dlp}"

python3 -m PyInstaller \
  --clean \
  --noconfirm \
  --onefile \
  --name "$BINARY_NAME" \
  main.py
