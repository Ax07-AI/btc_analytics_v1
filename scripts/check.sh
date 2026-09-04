#!/usr/bin/env bash
set -euo pipefail
python3 scripts/check_scope.py
python3 -m compileall -q backend/app backend/tests backend/migrations
