#!/bin/sh
# Starts the brain companion app and opens the browser. Extra arguments are passed on.
cd "$(dirname "$0")" || exit 1
PY=python
command -v python >/dev/null 2>&1 || PY=python3
exec "$PY" server.py --open "$@"
