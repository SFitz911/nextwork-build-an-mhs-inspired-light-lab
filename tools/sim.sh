#!/usr/bin/env bash
# Start/stop the simulated Arduino (the repo firmware compiled against sim/arduino_sim.cpp).
# State (pty link, LED log, fault switch) lives in ~/.nw-lightlab, outside the repo.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; S="$HOME/.nw-lightlab"; mkdir -p "$S"
case "${1:-}" in
  start)
    g++ -O2 -std=c++17 -include cstdarg -o "$S/arduino_sim" "$HERE/sim/arduino_sim.cpp" -lutil
    : > "$S/hardware.log"
    nohup "$S/arduino_sim" "$S/ttyArduino" "$S/hardware.log" "$S" >/dev/null 2>&1 & echo $! > "$S/sim.pid"
    for i in $(seq 50); do [ -e "$S/ttyArduino" ] && break; sleep 0.1; done
    echo "Simulated Arduino on $(readlink "$S/ttyArduino") (link $S/ttyArduino)";;
  stop) kill "$(cat "$S/sim.pid")" 2>/dev/null || true; rm -f "$S/ttyArduino" "$S/sim.pid"; echo "sim stopped";;
  fault-on) touch "$S/fault_sensor_power";;   # hidden fault: pull the photoresistor's 5V jumper
  fault-off) rm -f "$S/fault_sensor_power";;  # restore the jumper
  *) echo "usage: sim.sh start|stop|fault-on|fault-off"; exit 2;;
esac
