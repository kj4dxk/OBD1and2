# OBD1and2

[Android 10 tablet dashboard](android/) with left-side navigation, ALDL fault history, live maps, log replay and USB OBDLink diagnostics.

[1991 C1500 road-test tools](docs/C1500-Integration.md#road-tests-for-published-a058) include event marks, O2 activity, pre-stop snapshots and PROM-aware log comparisons in AI Advisor.

## Update from GitHub

Install the current Windows EXE or Android APK once. For later releases, open **Config → Update from GitHub**. The check runs only on request and sends no diagnostic recordings. Each platform checks its own published release and verifies the downloaded file against GitHub's SHA-256 digest.

Windows offers to save logs, replace the portable EXE in its writable folder and restart. Save pending configuration edits first. The previous executable is retained with a .previous suffix. Source checkouts use Git for updates.

Android verifies the package and signing certificate, then opens the Android installer. Stop USB acquisition or replay before installation. The first update may require enabling **Allow from this source** for OBD1and2. Keep the existing app installed to preserve recordings.

## Latest downloads

| Platform and project | Download |
| --- | --- |
| [Windows x64](https://github.com/kj4dxk/OBD1and2#readme) | [Windows EXE](https://github.com/kj4dxk/OBD1and2/releases/latest/download/OBD1and2.exe) |
| [Android 10+ · KIDS712](https://github.com/kj4dxk/OBD1and2/tree/main/android) | [Latest Android APK](https://github.com/kj4dxk/OBD1and2/releases/download/android-latest/OBD1and2-Android.apk) |
| [Waveshare ESP32-S3](https://github.com/kj4dxk/obd1and2s3#readme) | [Touch LCD-7 · 800 × 480](https://github.com/kj4dxk/obd1and2s3/releases/latest/download/OBD1and2-Touch7.bin) · [LCD-7B · 1024 × 600](https://github.com/kj4dxk/obd1and2s3/releases/latest/download/OBD1and2-LCD7B.bin) |

Android builds use a dedicated release signature. Export logs and uninstall any debug build before installing a release for the first time. Check the [S3 flashing instructions](https://github.com/kj4dxk/obd1and2s3/releases/latest) before writing a full flash image.

The 1991 C1500 A058 warm-idle ranges and throttle comparisons come from [Michael Donini’s ALDL project](https://github.com/michaeldonini/aldl) at `9c9ddb8` (access may be required). See the [integration notes](https://github.com/kj4dxk/OBD1and2/blob/main/docs/C1500-Integration.md) for reference conditions and Windows features.

## [Download OBD1and2.exe — latest Windows x64 release](https://github.com/kj4dxk/OBD1and2/releases/latest/download/OBD1and2.exe)

**Download and double-click. No Python or application installation needed.**

[Release notes, portable ZIP, source and checksums](https://github.com/kj4dxk/OBD1and2/releases/latest).

Current version: **2026.12.31.1615**.

Windows diagnostics for **OBD-I GM ALDL** and **generic OBD-II through OBDLink**.

Independent source copy of [ALDLai](https://github.com/kj4dxk/ALDLai), preserving its original and third-party licensing. ALDLai remains a separate project.

![OBD1and2 dashboard with demonstration data](assets/OBD1and2-dashboard.png)

*Example data for illustration; live vehicle communication depends on the selected adapter and vehicle.*

See [ALDL timing, O2 crossing rate, rolling and session REF activity by RPM and fuel learning](docs/ALDL-Stream.md) under **Maps → ALDL** for A058 and A179.

The **1227747 ECM family**, including its Manual/Not listed selection, also
offers an **AI Advisor**, estimated stumble events, TPS voltage and restart-split
logs. These additions were adapted from the 1991 C1500 application; other ECM
families keep their existing behavior. [Scope, comparison references and details](docs/C1500-Integration.md).

## Getting started

1. [Download **OBD1and2.exe**](https://github.com/kj4dxk/OBD1and2/releases/latest/download/OBD1and2.exe), save it in a writable folder, and run it. No Python or application installer needed; the adapter's Windows USB driver is still required.

2. Connect the complete OBDLink to the vehicle and turn the ignition on. USB communication alone does not establish vehicle power or ECU communication.

3. In **Config**, choose **OBD-II · OBDLink**, then tap its **USB / D2XX** row, keep **115200** for the verified adapter, and tap **Save and connect**. This opens the FT232R directly by USB serial identity through FTDI's D2XX driver; no COM port is required. A Windows COM row remains an explicit alternative. Adapter enumeration does not open devices.

4. Configured installs open **Focused**, which omits status/log headings. **Dashboard** adds that context. Each responding ECU has its own selector and each PID its own age; saved/stale values are gray.

5. **Gauges**, **Maps**, and **Log** reuse ALDLai components. Log opens the current file, its folder, or a copyable path. Closing the window stops polling, flushes the log and releases the adapter.

   Where the ALDL profile transmits an idle-speed target, the tach shows the current ECU command as a cyan dashed pointer, rim marker and labeled RPM value. Missing/zero targets show a dash; nominal idle is not substituted.

   White marks on ALDL dials show the observed minimum and maximum from saved raw logs for the selected ECU family and PROM/calibration ID. They load in the background on startup, follow new files/appended rows, and extend immediately with live readings. Engine-off values are included. INT/BLM ranges use the same fuel correction percentages as the display. Marks beyond the scale sit at the corresponding endpoint. The files are read-only; no database is required for the marks. Logs with the same family/PROM cannot independently distinguish two physical vehicles if their original metadata lacks vehicle identity.

   Gauges use larger labels/readings, adapt their layout to the window, and show green reference bands or point markers plus red dial endpoints. References use the selected ALDL vehicle's table values, with conditions such as warm idle, charging or engine stopped shown beneath each dial. A point reference is not an invented tolerance band. Red endpoints identify the display scale, rather than a universal fault threshold. Unestablished references are labeled explicitly. The 1992 G2500 5.7L tach shades 4,000 RPM upward red, sharing the existing map warning reference from the 1993 Chevrolet Blazer/Suburban tachometer. Its G-van-specific factory redline/rev limiter remains unverified; see [RPM warning provenance](docs/RPM-Warning-Reference.txt).

6. **Database** adds a separate searchable SQLite archive and timestamped annotations. It imports ALDL/OBD-II recordings in the background and follows new log rows while the app runs. Raw logs and existing maps remain in their original formats. See [database and annotation details](docs/Annotated-Database.md).

7. **Database → Store and forward** can archive raw files and consistent annotated-database backups to a network folder. Offline work stays in a durable local queue and retries when the destination returns; acquisition continues locally.

**One Config flow for both systems:** choose **OBD-I · GM ALDL** or **OBD-II · OBDLink** at the top of Config. ALDL shows the complete year, engine, application/ECU and cable chooser; OBD-II shows vehicle label, adapter and UART baud. Both USB/D2XX and COM routes are listed without opening adapters. A general FT232R cable is visible even when its USB description does not contain OBDLink. Choosing a system alone does not save it or connect. **Save and connect** persists that system. New installs begin with ALDL Config; upgrades show the shared chooser once.

Actual OBD-II PID support is discovered from the vehicle. The selected diagnostic system determines the communication protocol; an FT232R chip alone cannot distinguish a bare ALDL cable from a complete OBDLink. Use the correct vehicle cable. Switching systems drains the previous owner and file writers before rebuilding the views in the same window.

## Verified adapter

The user's **OBDLink part 408101, hardware 2.7, manufactured January 7, 2014** answered at **115200 baud** with **OBDLink r2.7**, **STN1100 v3.3.0**, and ELM compatibility ID **ELM327 v1.3a**. It is the older OBDLink family, not assumed to be a current SX/MX/EX. Live identification/USB serial numbers are not committed.

It reported **0.0V** at identification, so a live RAV4 ECU connection has not yet been verified. No firmware was flashed. The application uses automatic vehicle protocol detection rather than assuming its stored protocol matches the car.

## Implemented OBD-II support

- Prompt-delimited AT/STN communication and standard read-only request/response. This is ordinary adapter UART, unlike ALDL's 160-baud pulse sampling. Use the OBDLink's complete OBD-II cable; no ALDL resistor.

- Supported-PID discovery, independent per-ECU state, 11/29-bit CAN ISO-TP assembly and ISO/J1850 header parsing. Incomplete frames are rejected; missing data never becomes zero.

- Common Mode 01 conversions: RPM, speed, temperatures, fuel corrections, throttle/pedal, MAP, MAF, timing advance, pressures, fuel rate, voltage and narrow/wideband oxygen. Unknown supported PIDs are preserved as hex.

- MIL/readiness structured status, stored/pending/permanent DTC numbers and VIN when supported. Manufacturer-specific fault meanings are not invented.

- Identity-based direct USB/D2XX or selected-COM reconnect, default raw-reply/decoded JSONL logging, disk-error retry, newest useful log replay and graceful shutdown. Direct USB never opens a COM handle or silently falls back to COM.

- Saved LTFT/STFT/O2/TPS observed maps reuse finite exponential averages and weather-map colors. Same-ECU values must be fresh. Generic OBD-II supplies no IAC-step/target-idle PID, so IAC mapping is not offered.

- Optional Home Assistant MQTT discovery uses its own topics and explicit local credential file. No credentials are bundled or automatically imported.

Only diagnostic read services **01, 03, 07, 09 and 0A** are implemented. No ECU writes, fault clearing, active tests or firmware updates. Toyota ABS/SRS/body, proprietary transmission PIDs and cylinder misfire histories are outside the current generic implementation.

## Files and isolation

Files are relative to the EXE or repository when running source:

- `OBD1and2.toml`: USB/D2XX or COM identity, baud, vehicle and mode.

- `OBD2_*_LOG.jsonl`: raw exchanges and decoded OBD-II data, separate from WinALDL logs.

- `OBD2-maps/`: observed OBD-II maps.

- `OBD1and2-ALDL/`: independent ALDL configuration, profiles, logs and maps.
- `OBD1and2-database/`: additional local SQLite archive, recoverable annotation journal and optional network-forwarding queue/settings; excluded from releases and Git.

- Optional `OBD1and2-mqtt.json`: host/port/username/password using the inherited MQTTConfig schema. Discovery/state topics begin `obd1and2/`. Non-retained `PRESS` to `obd1and2/command/close` closes the OBD-II display when MQTT is configured.

The executable can coexist with ALDLai without overwriting its configuration. The inherited ALDL MQTT entities and close topics are separately namespaced under obd1and2/aldl/, so they do not control or overwrite the original app.

## Source and checks

Python 3.11+: install `packaging/requirements-build.txt` and run `python obd1and2_app.py`. Options: `--obd1`, `--obd2`, `--offline`. Build: `python packaging/build_obd1and2.py`.

Tests: `python -m unittest discover -s tests -v`.

Packaged tests: `OBD1and2.exe --smoke-test result.json` and `OBD1and2.exe --aldl-smoke-test aldl-result.json`.

See [protocol design](docs/OBD2.md), [provenance](docs/OBD1and2-Provenance.md), and [original ALDLai documentation](README-ALDLai.md).

Original code/documentation: **CC BY-SA 3.0**; third-party terms remain unchanged. See [LICENSING.md](LICENSING.md).
