"""Command-line client for bridge.py. Written for this repo.
    python device_client.py set 120 | read | stop
Also importable: lab_call({"action": ...}) returns the bridge's reply dict or raises RuntimeError."""
import argparse
import json
import os
import socket


def lab_call(request, timeout=3.0):
    port = int(os.environ.get("LIGHTLAB_PORT", "8765"))
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as sock:
        sock.sendall(json.dumps(request).encode() + b"\n")
        reply = sock.makefile("rb").readline()
    answer = json.loads(reply)
    if not answer.get("ok"):
        raise RuntimeError(answer.get("error", "bridge refused the request"))
    return answer


def main():
    ap = argparse.ArgumentParser(description="talk to the light-lab bridge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("set"); s.add_argument("value", type=int)
    sub.add_parser("read"); sub.add_parser("stop")
    args = ap.parse_args()
    request = {"set": lambda: {"action": "set_brightness", "value": args.value},
               "read": lambda: {"action": "read_light"},
               "stop": lambda: {"action": "stop"}}[args.cmd]()
    try:
        print(json.dumps(lab_call(request), indent=2))
    except (OSError, RuntimeError, ValueError) as exc:
        raise SystemExit(f"bridge error: {exc}")


if __name__ == "__main__":
    main()
