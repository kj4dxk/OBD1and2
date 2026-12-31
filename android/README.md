# Android ALDL dashboard

This Android 10+ variant targets the KIDS712 in landscape. The APK bundles Python and supports 32-bit and 64-bit ARM. No Termux, root, network connection or Google services are required. The custom ROM must support USB host mode for live input.

![Android 10 gauges showing synthetic A179 readings](gauges.png)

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
