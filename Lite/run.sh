#!/bin/sh
# Barnacle ConsoleLite: set up on first run, then start.
#   sh run.sh
# The virtual environment goes in ~/.venvs/consolelite (outside this folder,
# so a synced folder -- Drive, iCloud, Dropbox -- cannot corrupt it).
set -e
cd "$(dirname "$0")"
VENV="$HOME/.venvs/consolelite"
if [ ! -x "$VENV/bin/python" ]; then
  echo "First run: creating $VENV and installing PySide6..."
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install --upgrade pip >/dev/null
  "$VENV/bin/pip" install -r requirements.txt
fi
PYTHONDONTWRITEBYTECODE=1 exec "$VENV/bin/python" main.py
