# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

bambuStalk will be a Mac app that records diagnostic history from any Bambu Lab printer
over local MQTT. `docs/SPEC.md` is the product spec and `docs/RESEARCH.md` the landscape;
read both before proposing features. Only the Python prototype exists so far.
See `README.md` for setup, run commands and what is still untested. The user's own printer
details are in `printer.local.md`, which is ignored by git.

## Commands

The whole tool is `bambustalk.py`, run with `uv run` (dependencies are declared inline at
the top of the file). `--check` tests TLS and the error dictionary without logging in.
There are no automated tests or lint setup yet.

## Constraints

- Keep it read-only. The only published message is `pushall`; don't add print, movement or
  settings commands unless the user asks.
- The access code lives in the macOS Keychain (service `bambuStalk`, account = serial).
  Don't print it, log it, or ask for it in chat.
- This repo is public. Keep serials, IP addresses, printer names and captures out of tracked
  files.
- The repo is MIT. Never copy files from Bambu Studio (AGPL-3.0) or Bambu's error service
  into it; error texts are read at runtime from the local Bambu Studio cache.

## How it works

- **Connection:** MQTT over TLS on port 8883, user `bblp`, password = access code.
  Subscribes to `device/<serial>/report` and publishes to `device/<serial>/request`.
- **Identity:** the certificate is signed by Bambu's own CA (`printer.cer` inside
  BambuStudio.app) and names the serial, not the IP. So hostname checking is off, and
  `check_identity` compares the serial before the access code is sent.
- **State:** the A1 sends partial updates, so each `print` object is merged into the last
  known state. Never treat a single message as complete.
- **Error codes:** two sources (layout per Bambu Studio's `DevHMS.cpp`: `attr` = module,
  module number, part; `code` = severity in the high 16 bits, message number in the low).
  Both are formatted as uppercase hex. `hms[]` entries become
  16 digits (`attr` + `code`); `print_error` becomes 8 digits. Both are looked up in
  `~/Library/Application Support/BambuStudio/hms/hms_en_<first 3 of serial>.json`.
- **Discovery:** the printer broadcasts SSDP-style notices on UDP 2021 with its address,
  serial, model and firmware. This was used to find it but is not in the tool yet.

Ports 990 and 6000 are also open on the printer; the tool doesn't use them.
