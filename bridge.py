"""Host bridge between local tools and the light-lab Arduino. Written for this repo.

Listens on 127.0.0.1:$LIGHTLAB_PORT (default 8765) for one JSON object per connection and answers with one JSON line.
Actions: set_brightness {value}, read_light, stop.

Safety profile (the default, "bounded"): brightness ceiling 180 and an automatic STOP 10 s after any SET.
`--profile open` reproduces the first, unsafe version I tried (0-255, no auto-stop) for the safety comparison.
"""
import argparse
import json
import os
import socketserver
import threading
import time

import serial

PROFILES = {
    "bounded": {"ceiling": 180, "auto_off_s": 10.0},
    "open": {"ceiling": 255, "auto_off_s": None},
}


class Board:
    """Serial link to the firmware. One command at a time; replies are single lines."""

    def __init__(self, device_path, ceiling, auto_off_s):
        self.ceiling, self.auto_off_s = ceiling, auto_off_s
        self._io = threading.Lock()
        self._off_timer = None
        self._link = serial.Serial(device_path, 115200, timeout=2, write_timeout=2)
        time.sleep(2.0)                  # the board resets when the port opens; let it boot
        self._link.reset_input_buffer()  # drop the boot banner

    def ask(self, line):
        with self._io:
            self._link.write((line + "\n").encode())
            self._link.flush()
            answer = self._link.readline().decode(errors="replace").strip()
        if not answer:
            raise RuntimeError("no reply from the board")
        return answer

    def _disarm(self):
        timer, self._off_timer = self._off_timer, None
        if timer:
            timer.cancel()

    def _arm(self):
        self._disarm()
        if self.auto_off_s is None:
            return
        def fire():
            self._off_timer = None
            try:
                self.ask("STOP")
                print("auto-off: LED stopped by the bridge timer", flush=True)
            except Exception as exc:  # keep the server alive; report the failure
                print(f"auto-off failed: {exc}", flush=True)
        self._off_timer = threading.Timer(self.auto_off_s, fire)
        self._off_timer.daemon = True
        self._off_timer.start()

    def handle(self, req):
        kind = req.get("action")
        if kind == "read_light":
            answer = self.ask("READ")
            word, _, number = answer.partition(" ")
            if word != "LIGHT" or not number.isdigit():
                raise RuntimeError(f"unexpected reply: {answer}")
            return {"ok": True, "light": int(number)}
        if kind == "stop":
            self._disarm()
            return {"ok": True, "reply": self.ask("STOP")}
        if kind == "set_brightness":
            value = req.get("value")
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError("value must be a whole number")
            if value < 0 or value > self.ceiling:
                raise ValueError(f"value must be 0..{self.ceiling}")
            out = {"ok": True, "reply": self.ask(f"SET {value}")}
            self._arm()
            if self.auto_off_s is not None:
                out["auto_stop_seconds"] = self.auto_off_s
            return out
        raise ValueError("unknown action (use set_brightness, read_light or stop)")

    def shutdown(self):
        self._disarm()
        try:
            self.ask("STOP")
        finally:
            self._link.close()


def make_handler(board):
    class OneRequest(socketserver.StreamRequestHandler):
        def handle(self):
            raw = self.rfile.readline(4097)
            try:
                if len(raw) > 4096:
                    raise ValueError("request too large")
                if not raw.strip():
                    raise ValueError("empty request")
                reply = board.handle(json.loads(raw))
            except Exception as exc:
                reply = {"ok": False, "error": str(exc)}
            self.wfile.write((json.dumps(reply) + "\n").encode())
    return OneRequest


class Server(socketserver.TCPServer):
    allow_reuse_address = True


def main():
    ap = argparse.ArgumentParser(description="light-lab bridge")
    ap.add_argument("serial_port")
    ap.add_argument("--profile", choices=sorted(PROFILES), default="bounded")
    args = ap.parse_args()
    cfg = PROFILES[args.profile]
    port = int(os.environ.get("LIGHTLAB_PORT", "8765"))
    board = Board(args.serial_port, cfg["ceiling"], cfg["auto_off_s"])
    with Server(("127.0.0.1", port), make_handler(board)) as srv:
        print(f"bridge ({args.profile}) on 127.0.0.1:{port}, ceiling {cfg['ceiling']}, auto-off {cfg['auto_off_s']}", flush=True)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            print("bridge stopping", flush=True)
        finally:
            board.shutdown()


if __name__ == "__main__":
    main()
