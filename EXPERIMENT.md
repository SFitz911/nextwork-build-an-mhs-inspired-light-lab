# Experiment plan: LED brightness vs photoresistor reading

_Written by the build agent from the guide's acceptance criteria (no Claude account, so Claude Code did not draft it). The rig is the simulated Arduino described in the README._

## Hypothesis
As the LED's PWM brightness rises from 0 to 180, the photoresistor's ADC reading on A0 will rise monotonically, with the steepest change at the low end of the range.

## Variables
- **Independent variable:** LED brightness, the PWM value sent with `set_brightness` (0, 45, 90, 135, 180).
- **Dependent variable:** the photoresistor ADC reading (0-1023) returned by `read_light`.

## Controls (held fixed)
- The LED-to-photoresistor distance stays fixed for every reading and both trials.
- Ambient conditions stay fixed: same room lighting, nothing moved between or over the rig.
- Same circuit, same 10 kΩ divider resistor, same USB port, same bridge process for the whole run.
- Every brightness request goes through the bounded bridge (ceiling 180, 10 s auto-stop).

## Schedule
1. Two complete trials.
2. In each trial, step through brightness 0, 45, 90, 135, 180 in that order.
3. At each level, wait 0.4 s to settle, then take five readings 0.1 s apart.
4. Send **STOP** at the end of each trial, and again if the run exits early.
5. Total: 2 trials × 5 levels × 5 readings = 50 measurements, saved to `results.csv` with an error-bar plot in `light_response.png`.
