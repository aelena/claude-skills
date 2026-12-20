#!/usr/bin/env bash
# Thin wrapper: create a project brain with init.py. All arguments are passed on.
#   bash init.sh [TARGET] --project NAME [--owner NAME] [--with-app] ...
# The logic is in init.py so that it behaves the same on Windows, macOS and Linux.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
py=""
for candidate in python3 python; do  # on Windows, python3 may be a store stub that does not run
  if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then py=$candidate; break; fi
done
[ -n "$py" ] || { echo "init.sh: Python 3.9 or later is required" >&2; exit 2; }
exec "$py" "$here/init.py" "$@"
