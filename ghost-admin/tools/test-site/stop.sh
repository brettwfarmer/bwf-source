#!/usr/bin/env bash
# Stop the test site started by start.sh. Touches only that process.
DIR="${BWF_TEST_DIR:-$HOME/bwf-test-site}"
PID="$(cat "$DIR/ghost.pid" 2>/dev/null)" || { echo "Not running."; exit 0; }
if ps -p "$PID" -o command= | grep -q 'node index.js'; then kill "$PID"; sleep 2; echo "Stopped."; fi
rm -f "$DIR/ghost.pid"
