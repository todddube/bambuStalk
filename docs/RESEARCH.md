# Research: what already exists (2026-12-30)

Question: is there already a Mac app that captures and diagnoses status, errors and logs
from any Bambu Lab printer? Short answer: **monitoring is well covered; diagnostics is
not.** Several Mac menu bar apps show live status and current errors. None keeps a
history of errors with what the printer was doing when they happened, or packages that
up for troubleshooting or a support ticket.

## Product Hunt

Nothing Bambu-specific. Searches for Bambu monitoring and Mac 3D printer apps returned
only general, older printer-management products (AstroPrint, OctoPrint Anywhere,
LayerKeep, PrintToPeer), none of them for Bambu printers or diagnostics.

## Mac menu bar monitors (closest to this project)

| Project | What it does | Diagnostics gap |
|---|---|---|
| [Bambu Bar](https://bambubar.app/) ([source](https://github.com/philmcneely/bambu-bar), MIT, $9.99 signed builds) | The most complete. macOS 26+, Windows and Linux. All 16 FDM models, camera, AMS, widgets, current errors in plain words in 18 languages, notifications, `--probe` from Terminal, an 18-printer Docker mock fleet for testing | Keeps a print history, but no error timeline, no state at the time of an error, no export bundle |
| [PrintPeek](https://github.com/bossvwv/PrintPeek) (Swift, MIT) | Local, read-only, Keychain, certificate pinned on first use, "Copy Diagnostic Report" about the *app's* connection | Shows error codes but no plain-English text; no history |
| [BambuBar](https://github.com/GuoDaiYi/BambuBar) (Swift, MIT) | Read-only, goes through the Bambu cloud account | Status only |
| [kopytjuk/bambubar](https://github.com/kopytjuk/bambubar) (Swift, MIT) | Local MQTT, LAN mode required | Status only |
| [bambu-controller](https://github.com/maestro3517/bambu-controller) (Swift, MIT) | Control panel plus status "island" | Control-focused |
| [tangbonze/bambu-bar](https://github.com/tangbonze/bambu-bar) (Tauri) | Cross-platform tray monitor, cloud or LAN | Status only |

## Other tools that touch errors

- [Bambuddy](https://github.com/maziggy/bambuddy): self-hosted (Docker) print-farm server.
  Has an HMS error log with history and an MQTT debug log. The nearest thing to a
  diagnostic history, but it's a server to run, not a Mac app.
- [ha-bambulab](https://github.com/greghesp/ha-bambulab): Home Assistant integration;
  the main community source of protocol knowledge and HMS texts.
- [bambu-printer-manager](https://github.com/synman/bambu-printer-manager) (Python
  library), [BambuHelper](https://github.com/fluxuator/BambuHelper) (ESP32 display),
  [mcp-bambu](https://glama.ai/mcp/servers/billford/mcp-bambu) and others. Useful
  references, not Mac apps.
- [BambuDiagnostics](https://github.com/johnvv999/BambuDiagnostics): a small Python script
  for an A1, close to this repo's current script. Status only.

## The official Bambu Studio repo

[bambulab/BambuStudio](https://github.com/bambulab/BambuStudio) (AGPL-3.0, v2.9.2.65 is
the latest release) is the reference for how Bambu's own app reads a printer:

- **Error codes** (`src/slic3r/GUI/DeviceCore/DevHMS.*`, `HMS.cpp`): an HMS entry's `attr`
  holds module, module number and part; `code` holds the severity (1 fatal, 2 serious,
  3 common, 4 info) and the message number. The lookup key is 16 hex digits. Printer-level
  `print_error` codes are 8 hex digits. Both are looked up per model, keyed by the first
  three characters of the serial.
- **Error dictionaries**: shipped in `resources/hms/` for only some models; the rest,
  including the A1's (`039`), are downloaded on demand and cached in
  `~/Library/Application Support/BambuStudio/hms/`. Each model also has an action file
  (which buttons a fix offers).
- **Models** (`resources/printers/*.json`): X1 Carbon, X1, X1E, P1P, P1S, P2S, P3C, A1,
  A1 mini, A2L, H2D, H2D Pro, H2S, H2C, H3C, X2D, plus an unnamed `N8`.
- **Certificate**: `resources/cert/printer.cer` is Bambu's CA for the printer's TLS.

Issues that matter for a diagnostics tool:

- [#10087](https://github.com/bambulab/BambuStudio/issues/10087) *Local log files are
  encrypted* (open, 18 comments). Since v2.5 Studio's logs are AES-encrypted with a
  per-session key Bambu holds. Bambu's answer is to open a support ticket. Owners want
  readable logs. **This is the gap this project fills, from the printer side.**
- [#13847](https://github.com/bambulab/BambuStudio/issues/13847) Resolved HMS errors stay
  in the MQTT status until the printer restarts (X2D). A tool can't trust "still
  reported" to mean "still happening".
- [#13011](https://github.com/bambulab/BambuStudio/issues/13011) /
  [#13609](https://github.com/bambulab/BambuStudio/issues/13609) Prints stall forever in
  "Changing filament" **with no error shown**. Only a tool that watches progress over
  time can catch these.
- [#11499](https://github.com/bambulab/BambuStudio/issues/11499) Add a "copy details"
  button to the error dialog.
- [#12614](https://github.com/bambulab/BambuStudio/issues/12614) Record the layer and
  height at which a print paused.

## Access rules (authorization control)

Since Bambu's authorization-control firmware, control commands need authorization or
Developer Mode, but **read-only status over local MQTT still works** in cloud mode, LAN
mode and Developer Mode ([Bambu wiki](https://wiki.bambulab.com/en/software/third-party-integration),
[summary](https://rackrew.com/handbook/bambu-lan-only-developer-mode)). Whether a printer
answers local logins in cloud mode depends on model and firmware (PrintPeek's README notes
this too); it's still unconfirmed for the A1 here. A read-only design avoids the
authorization question entirely.

## Conclusion

Don't build another menu bar monitor; Bambu Bar already does that well and is open
source. Build the **diagnostic recorder** none of them are: an error timeline with
context, detection of problems the printer doesn't report, and a clean export for
troubleshooting or support. See [SPEC.md](SPEC.md).
