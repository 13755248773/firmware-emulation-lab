#!/bin/sh
# Stable SSH local forward with a PID file.
#
# Usage:
#   scripts/port_forward.sh LOCAL_PORT REMOTE_HOST REMOTE_PORT SSH_TARGET [--pid-file PATH]
#   scripts/port_forward.sh LOCAL_PORT --stop [--pid-file PATH]
#
# Example:
#   scripts/port_forward.sh 18080 192.0.2.10 80 root@192.0.2.2
#
# The forward listens on 127.0.0.1:LOCAL_PORT and is resolved by SSH_TARGET to
# REMOTE_HOST:REMOTE_PORT. Re-running kills the old PID before creating a new forward.
set -eu

LOCAL=""
STOP=0
PIDFILE=""
REMOTE_HOST=""
REMOTE_PORT=""
SSH_TARGET=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --stop) STOP=1; shift ;;
        --pid-file) PIDFILE="$2"; shift 2 ;;
        *)
            if [ -z "$LOCAL" ]; then LOCAL="$1"
            elif [ -z "$REMOTE_HOST" ]; then REMOTE_HOST="$1"
            elif [ -z "$REMOTE_PORT" ]; then REMOTE_PORT="$1"
            elif [ -z "$SSH_TARGET" ]; then SSH_TARGET="$1"
            else echo "unexpected argument: $1" >&2; exit 2
            fi
            shift
            ;;
    esac
done

if [ -z "$LOCAL" ]; then
    echo "usage: $0 LOCAL_PORT REMOTE_HOST REMOTE_PORT SSH_TARGET [--pid-file PATH]" >&2
    echo "       $0 LOCAL_PORT --stop [--pid-file PATH]" >&2
    exit 2
fi

if [ -z "$PIDFILE" ]; then
    PIDFILE="${TMPDIR:-/tmp}/embedded-firmware-lab-forward-${LOCAL}.pid"
fi

if [ -f "$PIDFILE" ]; then
    OLD=$(cat "$PIDFILE" 2>/dev/null || true)
    if [ -n "$OLD" ] && kill -0 "$OLD" 2>/dev/null; then
        kill "$OLD" 2>/dev/null || true
        echo "[forward] stopped old pid $OLD"
    fi
    rm -f "$PIDFILE"
fi

if [ "$STOP" -eq 1 ]; then
    exit 0
fi

if [ -z "$REMOTE_HOST" ] || [ -z "$REMOTE_PORT" ] || [ -z "$SSH_TARGET" ]; then
    echo "missing REMOTE_HOST/REMOTE_PORT/SSH_TARGET" >&2
    exit 2
fi

ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 \
    -L "127.0.0.1:${LOCAL}:${REMOTE_HOST}:${REMOTE_PORT}" "$SSH_TARGET" &
PID=$!
echo "$PID" > "$PIDFILE"
sleep 1
if ! kill -0 "$PID" 2>/dev/null; then
    echo "[forward] ssh exited; check SSH_TARGET/keys/ports" >&2
    rm -f "$PIDFILE"
    exit 3
fi
echo "[forward] 127.0.0.1:${LOCAL} -> ${SSH_TARGET} -> ${REMOTE_HOST}:${REMOTE_PORT} (pid $PID)"
if command -v ss >/dev/null 2>&1; then
    ss -ltn 2>/dev/null | grep -E "[.:]${LOCAL}[[:space:]]" || true
fi
