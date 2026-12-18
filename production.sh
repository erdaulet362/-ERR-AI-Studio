#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec python -I production_env.py "$@"
