"""Ask a local model (Ollama, qwen2.5:3b) to draft REPORT.md from EXPERIMENT.md + the printed summary + results.csv."""
import json, sys, urllib.request
summary = open("docs/final-check.txt").read()
prompt = ("You are writing REPORT.md for a small physics experiment. Write EXACTLY ONE paragraph (5-7 sentences, no headings, no lists). "
  "Cover: (1) the trend of ADC reading vs brightness, quoting the trial means at 0 and 180; (2) repeatability between trial 1 and trial 2; "
  "(3) variability, quoting the range of standard deviations; (4) one setup limitation. Make no claim beyond the measured ADC response "
  "(no lux, no calibration claims). The rig is a simulated Arduino, so say that as the limitation.\n\nPLAN:\n" + open("EXPERIMENT.md").read() +
  "\n\nPRINTED SUMMARY:\n" + summary + "\n\nresults.csv:\n" + open("results.csv").read())
body = {"model": "qwen2.5:3b", "prompt": prompt, "stream": False, "options": {"num_thread": 4, "temperature": 0.2, "num_predict": 350, "num_ctx": 4096}}
r = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11500/api/generate", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900)
print(json.loads(r.read())["response"].strip())
