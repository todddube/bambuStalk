# bambuStalk spec

Status: draft, 2026-12-30. Not built yet; `bambustalk.py` is the prototype.

## What it is

A Mac app that works like a **flight recorder for Bambu Lab printers**. It quietly
records what every printer on the network reports, and turns that into a diagnostic
history: which errors happened, when, during which print, and what the printer was doing
at the time. When something goes wrong, the owner can see the story and export it.

Why: Bambu Studio's own logs are encrypted and readable only by Bambu
([#10087](https://github.com/bambulab/BambuStudio/issues/10087)), the printer shows only
the current error, and existing Mac apps are live monitors with no memory. See
[RESEARCH.md](RESEARCH.md).

## Principles

1. **Read-only.** Never send print, motion, settings or "clear error" commands. The only
   message sent is the `pushall` status request. This also keeps it clear of Bambu's
   authorization control.
2. **Local only.** Talks to printers on the LAN. No account, no cloud, no telemetry.
3. **Every model.** Nothing hard-coded for the A1; what a model has comes from data.
4. **Owner's data stays the owner's.** Plain, documented files the owner can read; access
   codes only in the Keychain; exports are redacted by default.
5. **Complement, don't compete.** Live status is shown, but the polished live monitor is
   Bambu Bar's job. bambuStalk's job is history and diagnosis.

## Printer models

Driven by the profiles in Bambu Studio's `resources/printers/` and by what each printer
reports, so new models need data, not code.

| Family | Models |
|---|---|
| A | A1, A1 mini, A2L |
| P | P1P, P1S, P2S, P3C |
| X | X1, X1 Carbon, X1E, X2D |
| H | H2D, H2D Pro, H2S, H2C, H3C |

The model comes from the discovery announcement (e.g. `N2S` = A1). The error dictionary
is chosen by the first three characters of the serial. A model support table in the
README records what has been confirmed on real hardware versus untested.

## Features

### 1. Find printers (v1)
- Listen for discovery announcements (UDP 2021), and send a discovery request (UDP 1990)
  for an immediate answer. Show name, model, firmware, signal, cloud/LAN mode.
- Follow a printer by serial when DHCP gives it a new address.
- Offer to import access codes Bambu Studio already saved on this Mac, with the user's OK.

### 2. Record (v1)
- One connection per printer, kept open, reconnecting with backoff.
- Merge partial updates into full state; send `pushall` on connect and every few minutes,
  since some models send only changes.
- Store every raw message (compressed, rotated, size-capped) plus extracted events in a
  local database. How long each kind is kept is under "Data retention" below.
- Record connection events too (dropped, reconnected, login refused). Wi-Fi and
  connection drops are a common hidden cause.

### 3. Error timeline (v1)
- Every error and warning gets a start time, end time and duration, the print job, layer
  and stage, temperatures, Wi-Fi signal and AMS state at the moment it appeared.
- Decode the code: module (mainboard, AMS, toolhead, camera…), severity, message in the
  owner's language, and Bambu's suggested actions; link to Bambu's wiki page.
- Flag codes not found in the dictionary instead of hiding them.
- Mark errors that stay reported after the printer has clearly moved on
  ([#13847](https://github.com/bambulab/BambuStudio/issues/13847)).

### 4. Problems the printer doesn't report (v1)
Rules over the recorded state, each explained in plain words:
- **Stall:** printing but no progress for N minutes, e.g. stuck in "Changing filament"
  with no error ([#13011](https://github.com/bambulab/BambuStudio/issues/13011)).
- **Temperature:** nozzle or bed far from target while printing.
- **Connection:** frequent drops, or weak signal around the time of failures.
- **Repeat offender:** the same error across prints, with its frequency.

### 5. Print history (v1)
Each job with outcome (finished, failed, cancelled), duration, pauses (with layer and
height, [#12614](https://github.com/bambulab/BambuStudio/issues/12614)) and the errors
during it.

### 6. Export a diagnostic bundle (v1)
One click per incident or time range: a readable summary (Markdown/HTML), the error
timeline, state at each error, and raw messages. Serial, IP, Wi-Fi name and job names are
redacted unless the owner opts in. Made for forums, GitHub issues, or Bambu support.

### 7. App shape (v1)
- Menu bar icon showing worst current state across printers, plus a main window with the
  timeline, history and printer details.
- Notifications for new serious errors and detected stalls.
- Starts at login, no Dock icon unless the window is open.

### Later
- Firmware view: which firmware each printer ran when errors occurred, to spot
  regressions after updates.
- Several Macs or always-on recording (e.g. a small helper on a home server feeding the
  Mac app), so nothing is missed while the Mac sleeps.
- Camera snapshot saved at the moment of a serious error.
- A command-line tool over the same recorder, for scripts and bug reports.

### Not planned
- Printing, control, or clearing errors.
- Cloud features or a Bambu account login.
- Decrypting Bambu Studio's logs. Possible in principle (see #10087) but fragile,
  per-session, and outside "read what the printer reports".

## Technical direction

- **Native Swift/SwiftUI**, macOS 27 or later. Network.framework for TLS,
  a small MQTT 3.1.1 client or a maintained Swift package, SQLite for events,
  Keychain for access codes.
- **Certificates:** verify against Bambu's CA, then check the certificate names the
  expected serial; pin its fingerprint after first use.
- **Error texts (decided 2026-12-30):** read the dictionary Bambu Studio has already
  downloaded on this Mac (`~/Library/Application Support/BambuStudio/hms/`). Codes it
  doesn't have are shown as codes with a link to Bambu's wiki. Nothing from Bambu Studio
  (AGPL-3.0) or Bambu's error service is copied into this repo or bundled with the app.
  If Bambu Studio isn't installed, the app says so and explains what's missing.
- **Testing:** recorded real reports per model, replayed in tests; a mock printer for
  integration tests. (Bambu Bar's mock fleet shows the approach.)
- **Distribution:** signed and notarized download; App Store optional later.

## Data retention

Default settings, all adjustable in Settings. Sizes are estimates until real captures
are measured.

| What | Kept | Why |
|---|---|---|
| Error timeline, detected problems, print history | Forever | The diagnostic value; tiny (kilobytes per print) |
| Raw messages around each serious error or detected problem (10 minutes before and after) | 1 year | Lets an old incident be re-examined in full |
| Incidents the owner pins or exports | Forever | Owner chose to keep them |
| All other raw messages | 30 days | Enough to look back at a recent print in detail |
| Overall cap on raw data | 2 GB | Oldest unpinned raw data is removed first; events are never removed by the cap |

Rough size: a printing printer sends about one message a second, which compresses to
roughly 10 MB a day per printer, so 30 days of continuous printing is about 300 MB.
"Delete all data for this printer" is always available.

## Decisions

- **Licence:** MIT (2026-12-30).
- **Error texts:** Bambu Studio cache, then wiki link; nothing bundled (2026-12-30).
- **macOS:** 27 or later (2026-12-30).
- **Independence:** bambuStalk talks to printers directly and doesn't read from Bambu Bar
  or other tools (2026-12-30).
- **Cloud mode:** the owner reports the A1 answers local logins in cloud mode; its port
  8883 is open. Still to be confirmed by the first capture (2026-12-30).
- **Retention:** defaults as in "Data retention" (2026-12-30).

## Open questions

1. Confirm cloud-mode logins on the A1, then on other models as owners report them.
