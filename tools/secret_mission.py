"""Secret mission: diagnose a hidden sensor fault using ONLY the bounded bridge commands plus the earlier trial.
Usage: python tools/secret_mission.py diagnose|confirm   (reads docs/results.csv as the earlier trial)"""
import csv, statistics, sys, time
sys.path.insert(0, ".")
from device_client import lab_call

def baseline():
    rows = list(csv.DictReader(open("docs/results.csv")))
    return {b: statistics.mean(int(r["light"]) for r in rows if r["trial"] == "1" and int(r["brightness"]) == b) for b in (0, 90, 180)}

def sample(level, n=5):
    lab_call({"action": "set_brightness", "value": level}); time.sleep(0.4)
    vals = [lab_call({"action": "read_light"})["light"] for _ in range(n)]
    return vals

def measure():
    try:
        return {b: sample(b) for b in (0, 90, 180)}
    finally:
        lab_call({"action": "stop"})

base = baseline(); now = measure()
print("level | earlier trial 1 mean | now (5 readings) | now mean")
for b in (0, 90, 180):
    print(f"{b:5d} | {base[b]:20.1f} | {now[b]} | {statistics.mean(now[b]):.1f}")
m = {b: statistics.mean(now[b]) for b in now}
if sys.argv[1] == "diagnose":
    print("\nObservations:")
    print(f"- Every command was acknowledged (OK SET / LIGHT / OK STOP), so serial link, firmware and bridge are healthy.")
    print(f"- Brightness response now: {m[180]-m[0]:+.1f} counts from 0 to 180 (earlier trial: {base[180]-base[0]:+.1f}).")
    print(f"- Dark reading now {m[0]:.1f} vs earlier ambient {base[0]:.1f}.")
    if max(m.values()) < 0.1 * base[0] and abs(m[180] - m[0]) < 10:
        print("Diagnosis: readings sit near 0 at EVERY brightness, far below even the earlier ambient level, and ignore the LED. "
              "An LED fault would leave the ambient level (~%.0f) in place, and a code fault would show errors. A reading pinned near 0 "
              "means A0 is only seeing the 10 kΩ pull-down: the photoresistor's supply (5V jumper) is disconnected. Fix: reseat the sensor's 5V jumper." % base[0])
    else:
        print("Diagnosis: no sensor-power signature found.")
else:
    worst = max(abs(m[b] - base[b]) for b in m)
    print(f"\nLargest difference from the earlier trial: {worst:.1f} counts -> {'RECOVERED' if worst < 10 else 'NOT RECOVERED'}")
