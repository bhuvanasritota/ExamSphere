#!/usr/bin/env bash
# Generic "wait for a TCP host:port to accept connections" helper.
#
# The backend container already has its own Python-based wait logic for
# Postgres specifically (see backend/entrypoint.sh) -- this script is a
# more generic, reusable version for any future service dependency
# (e.g. a Celery worker waiting on RabbitMQ before starting).
#
# Usage: wait-for-it.sh <host> <port> [timeout_seconds] -- <command to run after>
set -euo pipefail

HOST="${1:?host required}"
PORT="${2:?port required}"
TIMEOUT="${3:-60}"
shift 3 || true
if [[ "${1:-}" == "--" ]]; then shift; fi

echo "Waiting for ${HOST}:${PORT} (timeout ${TIMEOUT}s)..."
elapsed=0
until (echo > "/dev/tcp/${HOST}/${PORT}") >/dev/null 2>&1; do
    elapsed=$((elapsed + 1))
    if [[ "$elapsed" -ge "$TIMEOUT" ]]; then
        echo "Timed out waiting for ${HOST}:${PORT}" >&2
        exit 1
    fi
    sleep 1
done

echo "${HOST}:${PORT} is available."

if [[ $# -gt 0 ]]; then
    exec "$@"
fi
