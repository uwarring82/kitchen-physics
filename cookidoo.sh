#!/bin/bash
# Optional Cookidoo experiment. No arguments runs the simulation.
set -eu
umask 077
cd "$(dirname "$0")"
case "${1:-demo}" in
  demo|check|create) ;;
  *) echo 'Aufruf: bash cookidoo.sh [demo|check|create]' >&2; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then
  echo 'Keine weiteren Argumente. Niemals Zugangsdaten in die Befehlszeile eintragen.' >&2
  exit 2
fi
venv=.venv-cookidoo
if [ ! -x "$venv/bin/python" ]; then
  for py in "${PYTHON:-python3}" python3.14 python3.13 python3.12; do
    if command -v "$py" >/dev/null && "$py" -c 'import sys; sys.exit(sys.version_info < (3,12))' 2>/dev/null; then
      "$py" -m venv "$venv"
      break
    fi
  done
fi
if [ ! -x "$venv/bin/python" ]; then
  echo 'Python 3.12 oder neuer fehlt. Siehe https://www.python.org/downloads/macos/' >&2
  exit 1
fi
if ! "$venv/bin/python" -c 'import cookidoo_api as c, sys; sys.exit(c.__version__ != "0.19.0")' 2>/dev/null; then
  echo "Einmalige Installation der inoffiziellen Bibliothek in $venv."
  "$venv/bin/python" -m pip install --disable-pip-version-check -r requirements-cookidoo.txt
fi
exec "$venv/bin/python" -m kitchen_physics.cookidoo_trial "${1:-demo}"
