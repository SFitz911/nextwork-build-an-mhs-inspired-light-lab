# REPORT.md review (the guide's "reject any claim beyond the evidence" step)

The first draft came from a local model (qwen2.5:3b via Ollama, `tools/draft_report.py`, raw output in `report-draft-qwen2.5-3b.txt`). Reviewing it against `results.csv` and the printed summary in `final-check.txt` turned up these problems, so the build agent rewrote the paragraph before saving REPORT.md:

| Draft claim | Evidence | Action |
|---|---|---|
| "Steepest rise observed at the 0% brightness" | The steepest rise is between levels 0 and 45 (about +197 counts) | Corrected |
| Brightness given as percentages ("180% brightness") | Levels are PWM values 0-180 out of 255, not percentages | Corrected |
| Trial 2 mean at 0 is "343.4±1.9" | Printed summary: 343.6±2.3 | Corrected |
| Repeatability judged only from the 0 and 180 levels | Per-level means differ by 2.6 counts or less at all five levels | Replaced |
| No variability range | Sample standard deviations ran from 0.9 to 3.5 counts | Added |
| "Results are robust and reliable" | Goes beyond the measured ADC response | Removed |
| Limitation only hinted at | The guide asks for one named setup limitation | Stated explicitly |
