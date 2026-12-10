#!/bin/sh --
set -eu

tests_dir=$(CDPATH= cd -P -- "$(dirname -- "$0")" && pwd -P)
if [ -z "${PYTHON:-}" ]; then
    if [ -x /usr/bin/python3 ]; then
        PYTHON=/usr/bin/python3
    else
        PYTHON=python3
    fi
fi

export PYTHONDONTWRITEBYTECODE=1
exec "$PYTHON" -B "$tests_dir/test_audit.py"
