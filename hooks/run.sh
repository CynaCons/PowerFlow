#!/bin/sh
# Find a Python that really runs (on Windows, python3 can be a store link that does not).
here=$(dirname "$0")
for p in python3 python py; do
  if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
    exec "$p" "$here/../engine/hooks.py" "$@"
  fi
done
echo '{"systemMessage": "PowerFlow needs Python 3.10 or newer. Its checks did not run."}'
