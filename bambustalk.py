# /// script
# requires-python = ">=3.11"
# dependencies = ["paho-mqtt>=2.0"]
# ///
"""Read-only status and error capture for a Bambu Lab printer over local MQTT.

The only message ever published is "pushall", which asks for a full status report.
The LAN access code is read from the macOS Keychain (service "bambuStalk",
account = printer serial).
"""
import argparse
import json
import pathlib
import socket
import ssl
import subprocess
import sys
import time

import paho.mqtt.client as mqtt

SERVICE = "bambuStalk"
HMS_DIR = pathlib.Path.home() / "Library/Application Support/BambuStudio/hms"
CAPTURES = pathlib.Path(__file__).resolve().parent / "captures"
CA_FILE = pathlib.Path("/Applications/BambuStudio.app/Contents/Resources/cert/printer.cer")
FIELDS = ["gcode_state", "subtask_name", "mc_percent", "layer_num", "total_layer_num",
          "nozzle_temper", "nozzle_target_temper", "bed_temper", "bed_target_temper",
          "wifi_signal", "print_error", "mc_print_error_code", "fail_reason"]


def load_codes(serial):
    path = HMS_DIR / f"hms_en_{serial[:3]}.json"
    if not path.exists():
        print(f"warning: no error dictionary at {path}", file=sys.stderr)
        return {}
    data = json.loads(path.read_text())["data"]
    return {e["ecode"].upper(): e["intro"]
            for kind in ("device_error", "device_hms") for e in data[kind]["en"]}


def active_errors(state):
    """Return the hex codes currently reported in a merged status dict."""
    codes = [f"{h['attr']:08X}{h['code']:08X}" for h in state.get("hms") or []]
    if err := int(state.get("print_error") or 0):
        codes.append(f"{err:08X}")
    return codes


def merge(old, new):
    """The A1 sends partial updates, so fold each one into the last known state."""
    for key, value in new.items():
        if isinstance(value, dict) and isinstance(old.get(key), dict):
            merge(old[key], value)
        else:
            old[key] = value


def tls_context():
    ctx = ssl.create_default_context(cafile=CA_FILE)
    ctx.check_hostname = False  # the certificate names the serial, not the IP
    ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return ctx


def check_identity(ctx, host, serial):
    """Confirm the certificate belongs to this printer before sending the code."""
    with socket.create_connection((host, 8883), 5) as raw, ctx.wrap_socket(raw) as tls:
        names = [v for rdn in tls.getpeercert()["subject"] for k, v in rdn if k == "commonName"]
    if names != [serial]:
        sys.exit(f"certificate is for {names}, expected {serial}")


def access_code(serial):
    r = subprocess.run(["security", "find-generic-password", "-s", SERVICE, "-a", serial, "-w"],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit("No access code in the Keychain. In Terminal run:\n"
                 f"  security add-generic-password -U -s {SERVICE} -a {serial} -w")
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", required=True)
    ap.add_argument("--serial", required=True)
    ap.add_argument("--seconds", type=int, default=20, help="capture length; 0 = until Ctrl-C")
    ap.add_argument("--check", action="store_true", help="test TLS and the dictionary only")
    args = ap.parse_args()

    codes = load_codes(args.serial)
    ctx = tls_context()
    check_identity(ctx, args.host, args.serial)
    print(f"printer certificate verified; {len(codes)} error codes loaded")
    if args.check:
        return

    code = access_code(args.serial)
    CAPTURES.mkdir(exist_ok=True)
    log_path = CAPTURES / time.strftime("%Y%m%d-%H%M%S.jsonl")
    state, seen, problems = {}, set(), []

    def on_connect(client, _u, _f, reason, _p):
        if reason.is_failure:
            problems.append(f"printer refused the connection: {reason}")
            client.disconnect()
            return
        client.subscribe(f"device/{args.serial}/report")
        client.publish(f"device/{args.serial}/request",
                       json.dumps({"pushing": {"sequence_id": "0", "command": "pushall"}}))

    def on_message(_c, _u, msg):
        now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        try:
            body = json.loads(msg.payload)
        except ValueError:
            body = {"unparsed": msg.payload.decode(errors="replace")}
        log.write(json.dumps({"t": now, "msg": body}) + "\n")
        log.flush()
        if isinstance(body.get("print"), dict):
            merge(state, body["print"])
            current = set(active_errors(state))
            for c in sorted(current - seen):
                print(f"{now} ERROR {c}: {codes.get(c, 'not in dictionary')}")
            for c in sorted(seen - current):
                print(f"{now} cleared {c}")
            seen.clear()
            seen.update(current)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set("bblp", code)
    client.tls_set_context(ctx)
    client.tls_insecure_set(True)
    client.on_connect, client.on_message = on_connect, on_message

    with log_path.open("w") as log:
        client.connect(args.host, 8883, keepalive=30)
        client.loop_start()
        end = time.time() + args.seconds if args.seconds else float("inf")
        try:
            while time.time() < end and not problems:
                time.sleep(0.2)
        except KeyboardInterrupt:
            pass
        client.disconnect()
        client.loop_stop()

    if problems:
        sys.exit(problems[0])
    if not state:
        sys.exit("connected, but no status was received")
    print("\nLast known state")
    for f in FIELDS:
        if f in state:
            print(f"  {f}: {state[f]}")
    print(f"  active errors: {len(seen)}\nraw log: {log_path}")


if __name__ == "__main__":
    main()
