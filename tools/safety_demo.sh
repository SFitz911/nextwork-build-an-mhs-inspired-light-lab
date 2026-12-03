#!/usr/bin/env bash
# Replays both bridge profiles against the simulated Arduino and captures the LED timeline from the sim's log.
set -uo pipefail
set -m  # job control on, so background bridges keep SIGINT (Control-C) like a Terminal tab
cd "$(dirname "$0")/.."; S="$HOME/.nw-lightlab"; PY="$HOME/.nw-lightlab-venv/bin/python"
export LIGHTLAB_PORT="${LIGHTLAB_PORT:-8766}"
mark() { echo "--- $(date +%H:%M:%S.%3N) $*"; }
wait_bridge() { for i in $(seq 60); do $PY -c "import socket,os;socket.create_connection(('127.0.0.1',int(os.environ['LIGHTLAB_PORT'])),1)" 2>/dev/null && return; sleep 0.2; done; }
: > "$S/hardware.log"
echo "== 1. First bridge (bridge.py --profile open: 0-255, no timer) =="
$PY -u bridge.py "$S/ttyArduino" --profile open > "$S/bridge_v1.out" 2>&1 & B=$!; wait_bridge
mark "python device_client.py set 255"; $PY device_client.py set 255
echo "(waiting 12 s with no further commands)"; sleep 12
echo "LED log after 12 s:"; tail -n 2 "$S/hardware.log"
mark "python device_client.py stop"; $PY device_client.py stop
echo "LED log after stop:"; tail -n 1 "$S/hardware.log"
kill -INT $B; wait $B 2>/dev/null; echo "open-profile bridge output:"; cat "$S/bridge_v1.out"
echo; echo "== 2. Final bridge (bridge.py: ceiling 180, 10 s auto-stop) =="
: > "$S/hardware.log"
$PY -u bridge.py "$S/ttyArduino" > "$S/bridge.out" 2>&1 & B=$!; wait_bridge
mark "python device_client.py set 255"; $PY device_client.py set 255; echo "exit code $?"
mark "python device_client.py set 180"; $PY device_client.py set 180
echo "(waiting 11 s with no further commands)"; sleep 11
echo "Full LED log for this phase:"; cat "$S/hardware.log"
kill -INT $B; wait $B 2>/dev/null; echo "bridge.py output:"; cat "$S/bridge.out"
