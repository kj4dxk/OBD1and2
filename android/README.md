# Android ALDL dashboard

This Android 10+ variant targets the KIDS712 in landscape. The APK bundles Python and supports 32-bit and 64-bit ARM. No Termux, root, network connection or Google services are required. The custom ROM must support USB host mode for live input.

## Latest downloads

| Platform and project | Download |
| --- | --- |
| [Windows x64](https://github.com/kj4dxk/OBD1and2#readme) | [Windows EXE](https://github.com/kj4dxk/OBD1and2/releases/latest/download/OBD1and2.exe) |
| [Android 10+ · KIDS712](https://github.com/kj4dxk/OBD1and2/tree/main/android) | [Latest Android APK](https://github.com/kj4dxk/OBD1and2/releases/download/android-latest/OBD1and2-Android.apk) |
| [Waveshare ESP32-S3](https://github.com/kj4dxk/obd1and2s3#readme) | [Touch LCD-7 · 800 × 480](https://github.com/kj4dxk/obd1and2s3/releases/latest/download/OBD1and2-Touch7.bin) · [LCD-7B · 1024 × 600](https://github.com/kj4dxk/obd1and2s3/releases/latest/download/OBD1and2-LCD7B.bin) |

Android builds use a dedicated release signature. Export logs and uninstall any debug build before installing a release for the first time. Check the [S3 flashing instructions](https://github.com/kj4dxk/obd1and2s3/releases/latest) before writing a full flash image.

The 1991 C1500 A058 warm-idle ranges and throttle comparisons come from [Michael Donini’s ALDL project](https://github.com/michaeldonini/aldl) at `9c9ddb8` (access may be required). See the [integration notes](https://github.com/kj4dxk/OBD1and2/blob/main/docs/C1500-Integration.md) for reference conditions and Windows features.

![Android 10 gauges showing synthetic A179 readings](gauges.png)

On A058, Sensors shows the warm-idle references, TPS voltage and percentage corrections alongside the INT and BLM counts. Amber TPS voltage indicates a reading outside the contributor's comparison window at closed or wide-open throttle.

## 1991 road tests

Open Source and choose 1991 C1500 to mark live events, review recorded A058 logs, set a known-good baseline or compare two runs. Export the log and matching .marks.jsonl separately. [How to read the reports](../docs/C1500-Integration.md#road-tests-for-published-a058).

## Using it

- The dashboard opens on Gauges. Tap the readings to cycle through Gauges, Sensors and Connection, or tap a tab directly. Source opens the input menu.
- Try either synthetic sample without a cable. SAMPLE, REPLAY and SAVED data never enter the live logs.
- Connect a compatible WinALDL sampling cable through USB OTG. Select the specific device and port in Source, then grant Android USB access. Default sampling is 4800 baud, 8N1 with DTR and RTS asserted. Select 2400 from Source if the cable requires it. The app does not write diagnostic commands. After unplugging, explicitly reselect the adapter.
- The Windows detector requires three matching frames and PROM IDs for A179 (1992 G2500) or A058 (1991 C1500). A profile identifies the stream format. After five seconds without a reading, the last values remain marked STALE.
- Live sessions write WinALDL tab-separated logs in private app storage. Use Source to export before clearing data or uninstalling. The latest recorded reading is restored at startup. Replay a Windows log containing 20 or 23 RAW columns with the file picker. Replay uses default published conversions, ignores sidecars and limits long gaps to five seconds.
- Keep the dashboard open for acquisition. This version covers GM 160-baud ALDL. Windows OBD-II, maps, MQTT and direct D2XX access are outside its scope.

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
