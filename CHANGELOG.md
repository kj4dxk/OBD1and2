# Release notes

## Unreleased

- Add Play, Pause and Stop to Android and Windows log replay for ALDL and OBD-II. Pause preserves the playback position and Stop allows playback to restart from the beginning.
- Add a saved log destination to Windows and Android configuration. Recording, library, replay and export use the selected folder across both diagnostic protocols.
- Use Android's persistent folder permission and sync a private working copy to the selected folder. Keep existing recordings in their original locations when changing folders.
- Add selected-recording analysis and cross-protocol library actions on Windows.

## Android 0.5.10

- Build the Android revision with the saved log destination picker.

## Android 0.5.9

- Replace Android log and advisor dialogs with dashboard pages, including actions for the selected recording.
- Simplify Source and automatically detect the ALDL baud rate on the selected cable.
- Move the DTC button into the Gauges header, enlarge sensor cards, and show ALDL trims as percentages with their raw values.

## Android 0.5.8

- Add portable ALDL exports with decoder settings and bookmarks, and support opening them on Android and Windows.
- Add a Windows ALDL recording library with timed replay and export, and make the offline advisor available across ALDL profiles.

## Android 0.5.7

- Read Android snapshot and Windows OBD-II event recordings across platforms, preserve complete Android snapshots during Windows export, and add recording lists with replay and export controls.
- Add offline OBD-II log advice, prompt copying, and Google AI Mode entry points on Android and Windows.

## Android 0.5.6

- Refine the full-width Gauges page dial spacing and sensor card typography.

## Android 0.5.5

- Collapse the side menu on Gauges, expand the dials and sensor readouts across the display, and keep navigation available from the header.

## Android 0.5.4

- Correct the About page builder credit to @kj4dxk.

## Android 0.5.3

- Add an About page with APK version, Android release availability, builder credit and live GitHub contributor credits.

## Android 0.5.2

- Enlarge the primary Gauges dials and readouts on compact displays.

## 2026.12.25.2208

- Fresh Windows standalone build of the current source, including white recorded gauge minima/maxima, cyan ECU idle-target markers, the vehicle-scoped RPM warning band, Focused startup and annotated database/store-and-forward.
- No functional source changes from 2026.12.23.2135; updated release/version metadata and rebuilt the portable distribution.

## 2026.12.23.2135

- Add white observed minimum/maximum marks to ALDL gauge dials, scoped to the selected decoder family and PROM/calibration. Read compatible saved logs in the background on startup and periodically; extend bounds from live samples immediately.
- Reuse the core decoder and gauge conversions, including INT/BLM correction percentages and current TPS endpoints. Include engine-off values; skip missing/non-finite data, incompatible profiles and malformed/incomplete rows without modifying captures. Out-of-scale marks use the dial endpoint.
- Stop the read-only history worker on close/profile change and keep it independent of vehicle acquisition and the optional annotated database.

## 2026.12.23.2128

- Show the decoded ECU idle-speed target on the tach in cyan, with a dashed secondary pointer, rim marker and numeric target label. Update the marker with each snapshot; retain the actual-RPM needle/readout and nominal/warning arcs.
- Support both native and legacy ALDL target fields. Missing, non-finite or zero targets show a dash without a fabricated nominal fallback. Honor stale-RPM display colors; generic OBD-II does not invent an idle-target PID.

## 2026.12.23.2124

- Shade the selected 1992 G2500 5.7L tach red from 4,000 RPM to the end of the scale and show its warning boundary. Turn fresh readings/needles red at or above that value.
- Share the existing map warning reference through one vehicle-scoped function. Label it as a contemporary GM truck reference; a G-van-specific factory redline or rev limiter remains unverified. Preserve other vehicles' references and stale-value colors.

## 2026.12.23.2053

- Enlarged gauge headings, readings and scale labels with adaptive card layout. Added green vehicle-conditioned reference arcs/point markers, captions and red display endpoints. Unknown references remain explicit; display scales do not claim universal fault limits.
- Configured ALDL and OBD-II installs now open Focused; first-run configuration remains available.
- Distinguished stopped RPM on power-up or after a data gap from a newly observed powered engine stop. Added historical classification reviews while preserving original observations, evidence and raw samples; included the reviews in forwarded database backups.

## 2026.12.23.1102

- Added a separate SQLite diagnostic archive that imports ALDL text logs and OBD-II JSONL captures and follows new complete rows in the background. Existing raw logs, maps, acquisition and MQTT behavior remain in place.
- Added a Database page for historical reports, timestamped user notes, provenance and conservative engine-stop/RPM-dip/power-down observations. Notes have a separate recovery journal; historical inferences remain distinct from driver reports.
- Preserved source artifacts and revisions, exact sample links, timing-quality flags and unresolved decoding. Imports tolerate incomplete tails, retain malformed rows, deduplicate exact session copies and preserve rewritten source generations.
- Added optional store-and-forward for existing raw captures, decoder sidecars, the note journal and verified SQLite backups. A durable local outbox survives offline operation/restarts and retries independently of acquisition; interrupted uploads preserve the last complete remote file.
- Verified importer restart/retry behavior and isolation from raw logging failures; packaged tests exercise the added database and annotations.

## 2026.12.22.2356

- Compare REF assertion percentages and high/total counts by 500 RPM band for the last 30 running frames and the full session in Maps → ALDL.
- Keep the instantaneous REF bit and 60-second Reference Activity on Dashboard. Remove the nominal range derived from one recording.
- Hide the ALDL PROM ID and OBD-II ECU selector in Focused. Dashboard keeps both and the selected ECU is preserved.

## 2026.12.22.2343

### OBD-I · Maps → ALDL

- See O₂ crossings per second with 8-bit wrap handling and distributor REF activity by RPM over the last 30 running frames.
- Inspect raw words and estimated acquisition times relative to MAP and frame receipt for A058 and A179.
- Compare BLM corrections in a 4×4 session map. Stable closed-loop samples are paired across frames. Only A058 PROM 0x24F5 uses estimated ASDU boundaries and hysteresis. Other PROMs, including A179, use descriptive bins.
- Existing saved maps, logs and OBD-II operation remain separate. No changes to ECU communication.

## 2026.12.01.0951

- Increased the SVG outer stroke from 3 to 9 units (3×). Verified visible thickness with actual 24px/32px comparisons; regenerated all ICO sizes and PNG.

## 2026.12.01.0938

- Replaced the raster-wrapper SVG with an original editable vector engine drawing.
- Tripled the outer black outline to 3 SVG units; retained yellow fill, black block details and no lettering.
- Regenerated PNG and all ten native Windows ICO sizes from SVG, with a documented reproducible renderer.

## 2026.12.01.0936

- FTDI-without-ECU-data status now says "USB FTDI connected" and separately waits for valid ECU frames. COM uses "COM adapter open". Adapter access no longer implies an ECU connection.

## OBD1and2 2026.11.30.1854

- Integrated ALDL and OBD-II under a shared Config diagnostic-system selector in one native window.
- New installs start in the full ALDL vehicle/ECU/cable chooser; existing installs visit unified Config once. Save and connect persists the selected system.
- All FT232R USB adapters are listed, including generic USB UART descriptions; adapter listing does not open devices or guess the diagnostic protocol.
- Removed separate sidebar mode-switch buttons. Switching drains acquisition, maps, MQTT and logs before the next protocol view starts.

## OBD1and2 2026.11.30.1150

- First public standalone Windows x64 release; yellow engine icon without lettering.
- Generic OBD-II read-only diagnostics through selected OBDLink USB/D2XX or Windows COM, with identity-based reconnect.
- Dashboard, focused table, gauges, observed maps, logging, log replay and optional MQTT.
- Preserved OBD-I ALDL decoder families and interface, with separate settings/logging.
- Adapter identity verified; live Toyota ECU data has not yet been validated.
- Validation: 184 tests, 179 passed and five capture-dependent skips; packaged OBD-II UI/parser/log/close checks passed.

## Inherited ALDLai release history

## 2026.11.29.2338

- Public standalone release combining the recent dashboard, mapping and adapter updates.
- Smooth coolant, fuel-correction and voltage colors; per-sample knock increments; mirrored binary nominals and dimmed stale readings on Dashboard and Focused.
- Recent map averages use a 15-second exponential window with a three-second half-life; untouched cells remain saved, new visits replace old estimates. Steady-idle IAC waits for settling; return-to-idle events remain separate.
- Paired TPS, IAC and O2 maps, readable five-value legends and corrected axes.
- Unified USB/COM adapter selection, explicit replacement Connect shortcut, reliable FT232R handle checks and automatic reconnect. Manual/Not listed years use engine N/A.
- Save at bottom right; navigation cancels unsaved choices. Open WinALDL notes in the default text-file app. Update portable instructions to match.
- Validation: 154 tests completed, five capture-dependent checks skipped; standalone EXE smoke test required before publishing.

## 2026.11.29.2322

- Remove the embedded WinALDL application/bit-notes area from Config. Keep a button that opens the selected ECU notes as a TXT in the Windows default app.
- Generate WinALDL-Application-and-Bit-Notes.txt beside the EXE/settings, retaining reference content and source link. Replace atomically and preserve the existing file on write failure.
- Give the freed space to the vehicle chooser; keep Save at bottom right. 154 tests completed; five capture-dependent checks skipped.

## 2026.11.29.2319

- Hide the adapter-list scrollbar when every row fits. Show it automatically when hot-plug changes or resizing cause vertical overflow.
- Verify short and long lists, resizing, and shrinking a scrolled list. 153 tests completed; five capture-dependent checks skipped.

## 2026.11.29.2318

- Offer Connect beside the missing-adapter status when exactly one replacement physical adapter is clear. Prefer the current connection method for FT232R USB/COM aliases.
- Require a click, revalidate inventory, persist the selected connection and restart gracefully without changing the vehicle. Hide ambiguous/busy offers and remove the notice when connected.
- Validate selection, duplicate paths, disappearance before click, persistence and vehicle preservation. 152 tests completed; five capture-dependent checks skipped.

## 2026.11.29.2313

- Add Manual to the year chooser with the same ECU options as Not listed. Both use engine N/A.
- Preserve compatibility with earlier saved Not listed engine selections.
- Verify both chooser paths and configuration round trips. 150 tests completed; five capture-dependent checks skipped.

## 2026.11.29.2312

- Merge direct FT232R USB and Windows COM paths into one refreshing adapter list. Select the desired connection by its row; remove backend switch buttons.
- Place Save and connect at bottom right; remove Cancel. Leaving Config discards the draft and returning reloads saved choices.
- Keep Save visible when the sidebar collapses. Verify adapter selection, navigation cancellation and button placement. 148 tests completed; five capture-dependent checks skipped.

## 2026.11.29.2308

- Verify an open FT232R through FT_GetDeviceInfo on its own handle. Windows enumeration can hide the serial/type of an already-open device; this must not trigger a false unplug.
- Explain hidden/busy identities in Config and disconnected status.
- Hardware check: open FT04J5EK through D2XX at 4800 and confirm its identity after the periodic-check interval. 147 unit tests completed, five local-capture tests skipped.

## 2026.11.29.2306

- Distinguish a missing selected FT232R identity from another FT232R being present.
- Add a refreshing touch USB-serial chooser for direct D2XX; explicitly save replacement cable identities without switching adapters automatically.
- Keep COM inventory and direct USB selection separate. Verify hot-plug, explicit replacement, persistence and status wording.

## 2026.11.29.2302

- Use finite exponential map averages: 15-second window, three-second weight half-life, fresh visits after ten seconds; retain untouched saved cells.
- Gate steady-idle IAC samples with a five-second delay and three-second RPM/TPS stability check. Separate return-to-idle events.
- Include paired O2 RPM/MAP and RPM/TPS maps, five-tick legends, corrected axes, gray single-sample variation, and all pending dashboard color and nominal updates.
- Validate recent averaging, held cells, persistence, settling, event separation and Dashboard/Focused sample colors.

## 2026.11.28.2225

- Automatically select between the known 20-byte A058 C1500 and 23-byte A179 G2500 profiles.
- Require three consecutive complete frames of matching length and PROM ID; preserve confirmation samples and original receipt times.
- Reset confirmation after malformed frames, reception gaps, or USB reconnects.
- Switch dashboard labels, history, specification, log metadata and MQTT topics together; close previous outputs first.
- Keep the saved startup profile unchanged. Set transport auto_profile=false to use fixed-profile operation.
- This assumes the two known applications and does not uniquely identify an ECM service number.

Validation: 70 tests run; 65 passed, 5 local-capture tests skipped. Tests cover noise,
PROM changes, gaps, mixed lengths, confirmation-frame retention, separate log replay,
and MQTT handover in both directions. GUI smoke test switches 23/20/23 with separate logs.
No live FT232R was connected for this release test.

## 2026.11.28.2217

- Add a self-contained Windows x64 EXE with Python, Tk, MQTT support, profiles, and specifications included.
- Create safe first-run configuration automatically, with MQTT disabled and single-FT232R selection.
- Preserve existing settings and show connection status when hardware is absent.
- Include licensing notices and a reproducible build script. No application installer or Python install is needed.
- The FTDI Windows USB driver remains a hardware prerequisite and is not bundled.

Validation: 64 tests run; 59 passed, 5 local-capture tests skipped. Source and packaged-EXE smoke tests open the real Tk dashboard, round-trip a log,
check bundled MQTT support, and close cleanly. The EXE is tested with Python removed
from PATH and a fresh temporary configuration. No FT232R was connected for this
release test, so live vehicle capture was not retested.

## 2026.11.28.2211

- License kj4dxk-owned original code and documentation under CC BY-SA 3.0 Unported.
- Include full license text and repository-wide scope, preserving all third-party terms and previous grants.
- Include licensing files in Python package distributions.

Licensing and documentation update; runtime behavior unchanged.

## 2026.11.28.2205

- Identify the 1992 GMC G2500 Vandura, 5.7L TBI, 700R4 by vehicle specifications throughout source, profiles, and documentation.
- Keep the G2500 profile selected and preserve decoder behavior.

Validation: 62 tests run; 57 passed, 5 local-capture tests skipped.

## 2026.11.28.2204

- Make versioning documentation self-contained and remove references to unrelated projects.
- Retain the YYYY.MM.DD.HHmm version format in Eastern time.

Documentation-only update; decoder behavior unchanged.

## 2026.11.28.2203

- Identify the 1991 GMC C1500 2WD, 5.7L TBI, 700R4 by vehicle specifications throughout source, profiles, and documentation.
- Preserve decoder behavior, provisional ECM identification, and the active G2500 profile.

Validation: 62 tests run; 57 passed, 5 local-capture tests skipped.

## 2026.11.28.2146

- Restore the newest compatible nonempty recording at dashboard startup.
- Display the latest 60 complete samples with their recorded time and filename.
- Skip empty/corrupt/incompatible logs and preserve complete rows before an incomplete tail.
- Let live data replace historical data without publishing or logging old samples.

Validation: 62 tests run; 57 passed, 5 local-capture tests skipped.

## 2026.11.28.2143

- Implement A058 / 1227747 20-byte decoding for the provisional 1991 GMC C1500 2WD 5.7L TBI / 700R4 profile.
- Reuse the existing conversion, snapshot, framing, logging, display and MQTT paths.
- Preserve an explicit WinALDL 1227747 compatibility mode and document conflicts with published A058.
- Hide unavailable sensors, keep metadata with logs, and separate C1500 MQTT discovery and close topics.
- Keep the active 1992 GMC G2500 Vandura 5.7L TBI / 700R4 A179 configuration unchanged.

Validation: 58 tests run; 53 passed, 5 local-capture tests skipped. Numeric compatibility
checked against 1,895 frames emulated through WinALDL's original 1227747 x86 decoder.
No capture from the 1991 GMC C1500 2WD 5.7L TBI / 700R4 is available yet. Source-only release.

## 2026.11.28.2053

First public source release with date-based versioning.

- A179 decoding for the 1992 GMC G2500 5.7L TBI application, with the GM stream specification included for reference.
- FT232R direct USB communication through FTDI D2XX, using the working 4800-baud sampling mode.
- Dark dashboard with decoded sensors, individual status indicators, fault codes, history, nominal values, and reference-pulse sampling percentage.
- Green and red circle symbols, special oxygen-sensor colors, and gray indicators for irrelevant states.
- Automatic WinALDL-compatible logging with decoder metadata and graceful shutdown.
- Optional Home Assistant MQTT discovery and a remote Close Program button.
- TOML vehicle profiles; the second vehicle profile is provisional and its decoder is not implemented.

Validation: 51 unit tests run; 46 passed and 5 local-capture tests skipped.
Source-only release; no executable or driver binaries are included.
