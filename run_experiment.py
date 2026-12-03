"""Brightness sweep written for this repo: 2 runs x 5 PWM levels x 5 sensor reads.
Writes results.csv and light_response.png (mean +/- sample stdev per level, one line per run)."""
import csv
import statistics
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from device_client import lab_call

LEVELS = (0, 45, 90, 135, 180)   # stays under the bridge ceiling of 180
RUNS = (1, 2)
READS = 5
SETTLE, GAP = 0.4, 0.1           # seconds


def sweep():
    table = []
    try:
        for run in RUNS:
            for level in LEVELS:
                lab_call({"action": "set_brightness", "value": level})
                time.sleep(SETTLE)
                for k in range(READS):
                    table.append({"trial": run, "brightness": level, "sample": k + 1,
                                  "light": lab_call({"action": "read_light"})["light"]})
                    time.sleep(GAP)
            lab_call({"action": "stop"})
    finally:
        try:
            lab_call({"action": "stop"})   # never leave the LED on, even after an error
        except OSError:
            pass
    return table


def stats(table, run):
    out = []
    for level in LEVELS:
        vals = [r["light"] for r in table if r["trial"] == run and r["brightness"] == level]
        out.append((statistics.mean(vals), statistics.stdev(vals)))
    return out


def main():
    table = sweep()
    with open("results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["trial", "brightness", "sample", "light"])
        w.writeheader(); w.writerows(table)
    fig, ax = plt.subplots(figsize=(6, 4))
    for run, marker in zip(RUNS, ("o", "s")):
        st = stats(table, run)
        ax.errorbar(LEVELS, [m for m, _ in st], yerr=[s for _, s in st], marker=marker, capsize=4, label=f"run {run}")
        print(f"run {run}: " + ", ".join(f"{lv}->{m:.1f}+/-{s:.1f}" for lv, (m, s) in zip(LEVELS, st)))
    ax.set_xlabel("LED PWM duty (0-255)"); ax.set_ylabel("sensor reading (0-1023)"); ax.legend(); ax.grid(alpha=.3)
    fig.savefig("light_response.png", dpi=150, bbox_inches="tight")
    print(f"{len(table)} rows -> results.csv; plot -> light_response.png")


if __name__ == "__main__":
    main()
