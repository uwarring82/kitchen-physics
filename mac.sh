#!/bin/bash
# Run from a clone or an extracted ZIP with: bash mac.sh
set -eu
cd "$(dirname "$0")"
umask 077
py="${PYTHON:-python3}"
if ! "$py" -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then
  echo 'Python 3.10+ erforderlich. Siehe https://www.python.org/downloads/macos/' >&2
  exit 1
fi
if [ ! -x .venv/bin/python ]; then "$py" -m venv .venv; fi
if ! .venv/bin/python -c 'import bleak, importlib.metadata as m; assert m.version("bleak") == "3.1.0"' 2>/dev/null; then
  .venv/bin/python -m pip install -r requirements.txt
fi
if [ "$#" -eq 0 ]; then set -- record --seconds 60; fi
exec .venv/bin/python -m kitchen_physics "$@"
