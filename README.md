# bambuStalk

A planned Mac app that records diagnostic history from Bambu Lab printers on the local
network: an error timeline with context, problems the printer doesn't report, and
exportable diagnostic bundles. Read-only: the only message it sends is a request for a
full status report.

- [docs/SPEC.md](docs/SPEC.md): what the app will do
- [docs/RESEARCH.md](docs/RESEARCH.md): existing tools and why this is different

The app isn't built yet. `bambustalk.py` is a working prototype for one printer.

## Prototype status (2026-12-30)

Working:
- Printer found on the LAN and its TLS certificate verified against Bambu's CA
- Error dictionary loaded from Bambu Studio's cache (2,841 codes)

Not yet tested:
- Login with the access code, live capture, and error decoding on real data

Next steps:
1. Store the access code (below) and run a first capture
2. Write down the errors being seen: code or wording, and when they happen
3. Leave a capture running during a print to catch intermittent errors
4. Settle the open questions in the spec

## Printer

Developed against an A1 (announces itself as `N2S`) on firmware 01.09.00.00 in cloud-connected
mode. In the commands below, replace `<ip>` and `<serial>` with your printer's values.

## Setup

Needs `uv`, and Bambu Studio in `/Applications` (it supplies the CA certificate and the
error dictionary).

Find the access code on the printer's touchscreen, in the network/WLAN or LAN Only
settings. Store it in the macOS Keychain; the command prompts for it:

```
security add-generic-password -U -s bambuStalk -a <serial> -w
```

## Usage

```
# test the certificate and error dictionary; no access code needed
uv run bambustalk.py --host <ip> --serial <serial> --check

# 20-second snapshot
uv run bambustalk.py --host <ip> --serial <serial>

# run until Ctrl-C, for example during a print
uv run bambustalk.py --host <ip> --serial <serial> --seconds 0
```

Errors are printed as they appear and clear, followed by the last known state. Every raw
message is saved to `captures/<date>-<time>.jsonl`. Captures can include print names and
network details, so check them before sharing.

## Limits

- Errors that cleared before a capture started may not appear.
- Bambu Studio's recent logs are named as encrypted (`_enc.log`, `.log.enc`) and are not used.

## License

MIT. See [LICENSE](LICENSE). Not affiliated with or endorsed by Bambu Lab.
