"""Serial Monitor stand-in: 115200 baud, newline endings, sends READ, SET and STOP checks plus one bad command."""
import sys, time, serial
port = serial.Serial(sys.argv[1], 115200, timeout=2)
time.sleep(0.5)
boot = port.read(port.in_waiting or 1).decode().strip()
print(f"<- {boot or '(no READY seen: the sim boots once and does not reset when the port opens, unlike a classic Uno)'}")
for cmd in ["SET 90", "READ", "STOP", "READ", "BLINK", "SET 300"]:
    port.write((cmd + "\n").encode()); print(f"-> {cmd}"); print(f"<- {port.readline().decode().strip()}")
