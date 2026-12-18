#!/bin/sh
set -eu
cd "$(dirname "$0")/runtime"
exec env -i HOME="$PWD" PATH="$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/../vendor:$PWD/../patch:$PWD/../source" STUDIO_DATA="$PWD/data" STUDIO_DB="$PWD/test.db" python "$@"
