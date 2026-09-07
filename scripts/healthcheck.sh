#!/usr/bin/env bash
# Checks that the backend API is up and responding.
set -euo pipefail

URL="${1:-http://localhost:8000/health}"

if curl --fail --silent --show-error "$URL" > /dev/null; then
    echo "OK: $URL is healthy"
    exit 0
else
    echo "FAIL: $URL did not respond successfully"
    exit 1
fi
