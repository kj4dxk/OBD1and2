# Android ALDL and OBD-II dashboard

This Android 10+ variant targets the KIDS712 in landscape. The APK bundles Python and supports 32-bit and 64-bit ARM. No Termux, root or Google services are required. Diagnostics work offline. The custom ROM must support USB host mode for live input.

## Update from GitHub

If Android 10 shows a package, version or certificate mismatch in 0.4.0 or 0.5.0, [download the signed APK](https://github.com/kj4dxk/OBD1and2/releases/download/android-latest/OBD1and2-Android.apk) in a browser. Open it and choose **Update**. Keep the installed app and its logs. If Android itself rejects the update, stop and check which build is installed.

After installing Android 0.5.1 or newer, tap **Config → Update from GitHub** for later updates. The app checks regular Android releases on demand and downloads a newer signed APK if available. Android may ask for **Allow from this source** for OBD1and2. Return to the app and confirm the installation. Keep the app installed to preserve logs. If the first check reports EPERM, restart the tablet once.

## Latest downloads

| Platform and project | Download |
| --- | --- |
| [Windows x64](https://github.com/kj4dxk/OBD1and2#readme) | [Windows EXE](https://github.com/kj4dxk/OBD1and2/releases/latest/download/OBD1and2.exe) |
| [Android 10+ · KIDS712](https://github.com/kj4dxk/OBD1and2/tree/main/android) | [Latest Android APK](https://github.com/kj4dxk/OBD1and2/releases/download/android-latest/OBD1and2-Android.apk) |
| [Waveshare ESP32-S3](https://github.com/kj4dxk/obd1and2s3#readme) | [Touch LCD-7 · 800 × 480](https://github.com/kj4dxk/obd1and2s3/releases/latest/download/OBD1and2-Touch7.bin) · [LCD-7B · 1024 × 600](https://github.com/kj4dxk/obd1and2s3/releases/latest/download/OBD1and2-LCD7B.bin) |

Android builds use a dedicated release signature. Export logs and uninstall any debug build before installing a release for the first time. Check the [S3 flashing instructions](https://github.com/kj4dxk/obd1and2s3/releases/latest) before writing a full flash image.

The 1991 C1500 A058 warm-idle ranges and throttle comparisons come from [Michael Donini’s ALDL project](https://github.com/michaeldonini/aldl) at `9c9ddb8` (access may be required). See the [integration notes](https://github.com/kj4dxk/OBD1and2/blob/main/docs/C1500-Integration.md) for reference conditions and Windows features.

![Android 10 gauges showing synthetic A058 readings](gauges.png)

On A058, Sensors shows the warm-idle references, TPS voltage and percentage corrections alongside the INT and BLM counts. Amber TPS voltage indicates a reading outside the contributor's comparison window at closed or wide-open throttle.

## 1991 road tests

Open Source and choose 1991 C1500 to mark live events, review recorded A058 logs, set a known-good baseline or compare two runs. Export the log and matching .marks.jsonl separately. [How to read the reports](../docs/C1500-Integration.md#road-tests-for-published-a058).

## Startup without a cable

Gauges restores the newest readable recording or imported history as **SAVED**. If there is no usable history, **SAMPLE** shows the four G2500 warm-idle example frames used on the Waveshare. The example is simulated and never written to live logs. Selecting a cable keeps the displayed readings until real data arrives.

Choose **Logs → Use WinALDL log at startup** to keep a private copy of an A058 or A179 recording on the tablet. A newer live recording takes priority on the next launch. Ordinary replay does not replace the startup copy.

## Using it

The left tabs fit a 1024 × 600 landscape display. Gauges opens first. Tap the DTC count or the fault strip to inspect codes. Swipe vertically or use Previous and Next on long lists.

![DTC history from a synthetic A058 replay](dtc-history.png)

- **ALDL** — Select Source, the USB OTG port and the ALDL sampling cable. Receive-only, 4800 baud by default, 8N1 with DTR and RTS asserted. Choose 2400 in Source if required. Three matching frames and PROM IDs select A058 or A179. A match identifies the stream format. After five seconds without a new frame, STALE means the log is paused. Unplugging the selected USB device stops acquisition and displays OFFLINE after live data. The last readings stay visible. Use Source to reconnect.
- **DTCs** — Reported means the bit is set in the displayed frame. Earlier means the code was seen previously in this recording. The last column counts frames with that bit set. Tap a row for the first observed frame, RPM, speed, coolant and voltage. This is app history, not an ECM freeze frame. No clear commands are sent.
- **Focused, Flags and Raw data** — Compare the latest four frames, inspect status bits and see each byte in decimal, hexadecimal and binary.
- **Maps** — Select sample counts, BLM, INT or O2. Running frames are grouped by RPM and MAP for the current recording and PROM. A new session resets the map.
- **OBD-II** — Explicitly select an OBDLink USB adapter at 115200 baud. The Windows parser handles supported Mode 01 PIDs, readiness and stored, pending and permanent codes by ECU. Missing service replies are identified. No automatic adapter probing. Sampling cables must use the ALDL option.
- **Logs** — Replay private recordings or import WinALDL files with 20 or 23 RAW columns. Imported text uses published conversions without sidecars. Replay compresses pauses longer than five seconds. Export logs and bookmarks separately before uninstalling. OBD-II recordings are JSON lines. Keep the app open during acquisition and reselect the cable after unplugging.
- **Source** — Choose a synthetic sample for either truck or OBD-II without a cable. Sample, replay and restored readings never enter live logs.

## Advisor and log transfer

Choose **Advisor → Analyze latest** or a specific ALDL file. To analyze an external capture, use **Logs → Use WinALDL log at startup** first. The 1991 A058 report uses the Windows offline analyzer. The 1992 A179 report summarizes the recording separately. Both profiles check for unusual warm-idle readings with a five-nearest-neighbor model using RPM, MAP, IAC and battery voltage from the last 24–256 qualifying frames. The model compares observations within one recording. It cannot establish a healthy baseline or diagnose a failed component.

The report is local. **Ask Google** sends the displayed summary as a browser search and requests AI Mode where available. The query can be saved in search or browser history. **Copy prompt** works without opening a browser. Neither option includes the log file, filename, VIN or PROM ID.

For Windows, use **Logs → Export log or bookmarks**. Keep the original WinALDL filename and select the matching A058 or A179 profile when needed. For OBD-II, select **Windows OBD1and2** to convert Android snapshots into desktop PID and fault records, or save the original Android JSONL for replay. The conversion preserves sampled values, not full adapter exchanges. Cached PIDs can repeat. Older recordings use estimated local timestamps from the filename and elapsed time.

Windows-only functions include MQTT forwarding, desktop database sync, direct D2XX access, additional legacy profiles and the Gemini API integration.

## Building

From a checkout of this repository, use JDK 17, Gradle 8.2, Android SDK 34 and build tools 34.0.0. Set ANDROID_HOME and run from the repository root:

    gradle -p android assembleDebug

Install android/build/outputs/apk/debug/OBD1and2-debug.apk on your tablet. For an x86-64 emulator add -PemulatorTest. Use a short, local checkout on Windows if a synced folder locks Gradle outputs.

The Gradle shareDecoder task packages an allowlist from ../g2500_aldl including the Windows UART decoder, profile detector, conversion tables, flag definitions and log reader/writer. It omits desktop configuration and strips the vehicle identifier. Android supplies the touch UI, file picker and USB host transport through [usb-serial-for-android](https://github.com/mik3y/usb-serial-for-android). [Chaquopy](https://chaquo.com/chaquopy/doc/16.1/android.html) embeds CPython. See [licensing](../LICENSING.md).

Run the Android bridge tests from the repository root with:

    python -m unittest discover -s tests -p test_android.py -v

The dashboard, saved data and replay were exercised on an Android 10 emulator at 1024 × 600. Verify the tablet's USB host capability and the cable's signal timing on hardware.

## Publishing updates

Increment versionCode and versionName, build assembleRelease and sign with the existing OBD1and2 release key. Verify the signer SHA-256 fingerprint is `73c3c38f8fc20e22dab262f7c0bf76a9c5250a301aa0b0299ddbf56d8d1d6f4b`. Keep the private key outside the repository.

Publish a regular `android-vX.Y.Z` release with `--latest=false` to preserve the Windows shortcut. Attach `OBD1and2-Android.apk` and `SHA256SUMS.txt` before publishing. The Refresh Android download workflow mirrors the highest regular Android version to `android-latest` on publication and daily. Run it manually for releases created with GITHUB_TOKEN.
