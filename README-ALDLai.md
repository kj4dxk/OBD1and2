# ALDLai

## [Download ALDLai.exe — latest Windows x64 release](https://github.com/kj4dxk/ALDLai/releases/latest/download/ALDLai.exe)

**Download and double-click. No Python or application installation needed.**
[Release notes and other downloads](https://github.com/kj4dxk/ALDLai/releases/latest).

Source repository for a 1992 GMC G2500 5.7L TBI ALDL reader.
Current version: **2026.11.30.0007**. Connections: **FT232R direct USB through FTDI D2XX**, or a compatible WinALDL sampling cable through **Windows COM**.

In **Config**, tap the desired adapter row in the combined USB/COM list, then
**Save and connect** at bottom right. An FTDI cable can appear once for direct
USB/D2XX and once for its Windows COM connection. The list refreshes every
second as adapters are plugged in or removed; it never opens ports to identify
them. Both backends reconnect automatically with interruptible 1–5 second
retry delays. USB COM adapters with unique serial numbers are matched by USB
identity even if their COM number changes; missing or ambiguous adapters wait
instead of selecting another one. Adapters without a serial number use their
saved COM assignment and available hardware ID. A disconnected selection stays
visible. [Connection behavior and validation](docs/Connections.md).

**Vehicle configuration:** All 14 WinALDL 1.10a decoder families are available.
An optional **VIN** field narrows Year, Engine, and Application / ECU choices
offline; **Clear VIN** restores the full catalog. VIN engine codes have
application-specific descriptions, with named 1985 Pontiac Parisienne 305
four-barrel and 1991 GMC C1500 2WD 350 TBI / 700R4 entries. The wiring notice
above the adapter list explains receive pins, diagnostic-resistor requirements,
and ECU versus software sampling baud rates. Confirm the installed ECM/PROM;
VIN filtering does not identify replacement hardware.
[VIN filtering](docs/VIN-Filtering.md) · [Receive wiring](docs/Receive-Wiring-Notice.md).
Use the Windows Settings style sidebar: **Config** opens year, engine-size, and
application/ECU choices in the right pane. **Open WinALDL application and bit notes**
opens the selected ECU's notes as a text file in the default Windows app.
**Save and connect** remembers the selection in
`config.toml beside the EXE`. Moving, renaming, or deleting that file brings
setup back on the next launch. [Decoder coverage and validation](docs/WinALDL-Profiles.md).
The small square hamburger button at the top collapses the sidebar to icons;
click it again to expand. Hover an icon for its name. The current page stays open.
**Config is first in the sidebar.** Year, engine, and application/ECU are
always-visible, directly tappable lists, with no dropdowns. Rows and controls use
48-DIP touch targets scaled for display DPI. Swipe lists to scroll;
swiping a choice list does not select another item. Changing year updates the
available engines and ECUs immediately.
**Save and connect** pulses while Config is open and returns to Dashboard after
a successful save. **Nominal** references are available for every vehicle choice,
with shared references and engine/family overrides; unknown values stay blank.
[Reference conditions and sources](docs/Nominals-Per-Profile.md).
**Focused**, immediately after Dashboard, shows the same sensor/flag table,
nominals, colors, and history without vehicle headings, fault-code block,
logging footer, or MQTT status. Logging and publication continue while viewing it.
**Gauges** shows ten responsive dials with numeric insets: RPM, speed, coolant,
TPS, MAP, O2, system voltage, IAC, BLM, and INT. It uses the same live or recorded
snapshot. Missing readings show a dash; stale readings are identified above the
dials. Dial scales are display ranges, not diagnostic limits.
Flag acronyms use the WinALDL register and bit, such as `MW2 b2` and `MWAF1 b6`;
expanded descriptions stay in the Full Name column.
Rows marked **Not used** retain their labels but leave Nominal and sample-history
cells empty. Original raw bits remain available in logs and MQTT.
Ordinary labels use readable capitalization, such as **Speed** and **Knock Counter**;
true acronyms and register identifiers retain their uppercase spelling. Full names
use consistent title capitalization while preserving units such as `ms` and `kPa`.
Clear Faults contains the complete G2500 manual-reset instructions, including
ECM B versus ECM I, the 30-second disconnect, stored intermittent codes, and
learned fuel corrections.
**Log** opens the newest timestamped `_LOG.txt` in the default app or its Explorer
folder, and provides a selectable path plus **Copy file path**. The path updates
automatically as new logs appear. The Windows EXE and window use the amber
[GM engine icon](assets/README.md), exported at sizes from 16 to 256 pixels.

![ALDLai Config page with Windows Settings style sidebar, year and engine choosers, ECU applications, and source notes](docs/images/config-page.png)

![ALDLai dashboard showing decoded sensors, fault codes, status indicators, and sample history](docs/images/aldlai-dashboard.png)

*Dashboard data from a recorded test drive. The Config screenshot above shows the current sidebar layout.*

## FT232R cable and ALDL pinout

### Option 1: FT232R module harness shown in the photo

![Reference photo of an FT232R USB-serial module harness spliced to a diagnostic cable](docs/images/aldl-ftdi-reference.jpeg)

The photo documents this harness arrangement:

| Module harness wire | Connection shown in the photo |
| --- | --- |
| Black, ground | Black ground wire from the diagnostic cable |
| Green, TXD, and white, RXD | Both joined to the diagnostic cable's brown/tan data wire |
| Red wire on the diagnostic cable | Unused |

This option describes the pictured interface. Its connector-pin mapping,
electrical interface, and resistor arrangement have not been verified for the
G2500. The TXD/RXD splice shown is specific to that design; it is not a general
instruction for arbitrary push-pull TTL adapters.

### Option 2: FTDI TTL-232RG cable signal pinout

Product reference: [FTDI TTL-232RG-VIP-WE at DigiKey](https://www.digikey.com/en/products/detail/ftdi-future-technology-devices-international-ltd/TTL-232RG-VIP-WE/2441358).

For the **FTDI TTL-232RG cable identified during testing**, the saved cable
diagram and [FTDI datasheet](https://ftdichip.com/wp-content/uploads/2023/07/DS_TTL-232RG_CABLES.pdf)
identify these signals. ALDL letters below refer to the G2500's **12-pin**
connector; use the molded letters rather than guessing connector orientation.

| FTDI wire color | Signal | G2500 ALDL connection / use |
| --- | --- | --- |
| Black | GND | ALDL **A**, ground |
| Yellow | RXD, receive input | Receives the 160-baud signal from ALDL **E**, through any required interface components |
| Orange | TXD, transmit output | Not needed for this receive-only application |
| Brown | CTS#, handshake input | Not used by this application |
| Green | RTS#, handshake output | Not needed for the receive-data connection |
| Red | VCC / VCCIO, variant-dependent | VREG1V8: power output, not needed for receive data. VIP: external I/O-voltage reference input, required for its interface. Never connect to vehicle 12 V. |

The linked **VIP-WE** variant requires an external **1.8–5.25 V VCCIO reference**
to set its logic levels; its red wire is an **input**, unlike the power-output
wire on the VREG1V8 variant. See [FTDI's VIP product description](https://ftdichip.com/products/ttl-232rg-vip-we/)
and the cable datasheet. The shared RXD/TXD wire colors do not make the two
variants' power wiring interchangeable.

These are signal assignments, not a verified as-built schematic of the tested
cable. Any series resistor, pull-up, level protection, or inversion circuitry
still needs physical verification. The USB description reported
`TTL232RG-VREG1V8`; do not infer its electrical limits from another cable variant.
WinALDL's 160-baud receive path does not send serial data to the ECM.

### Choosing between the options

Use the signal names and documentation for your actual cable. The photo's
**green TXD / white RXD** and the TTL-232RG cable's **orange TXD / yellow RXD**
are different color schemes; do not combine them.

The optional **10 kΩ resistor between ALDL A and B** selects an ECM diagnostic
mode rather than connecting receive data. The 10 kΩ mode indication was clear
in all 458 samples across the initial recording and test drive; that does not
prove the absence of a resistor elsewhere in the cable.

## Getting started

**Vehicle support:** A179 for the 1992 GMC G2500 Vandura 5.7L TBI / 700R4 and
A058 / ECM 1227747 / mask $42 for the 1991 GMC C1500 2WD 5.7L TBI / 700R4 application. The
1991 GMC C1500 2WD 5.7L TBI / 700R4 profile now has an implemented 20-byte
decoder, checked against published stream definitions and WinALDL's original
1227747 numeric decoder. The installed ECM/PROM and actual stream still need
confirmation; implementation and simulated tests do not establish vehicle fit.
The G2500 application is preselected in first-run setup; confirm it before connecting.

### 1. Download and run (Windows x64)

Download **ALDLai.exe** from [the latest release](https://github.com/kj4dxk/ALDLai/releases/latest)
and double-click it. No Python, pip, application installation, or administrator
access is required. The runtime extracts automatically to Windows' temporary
folder. The optional portable ZIP includes the EXE, instructions, and notices.

Connect your compatible FT232R ALDL cable. Its Windows FTDI USB driver is still
required; Windows normally installs it automatically. If missing, obtain it from
[FTDI](https://ftdichip.com/drivers/d2xx-drivers/). A generic USB serial cable
alone is not an ALDL electrical interface. The EXE does not install USB drivers.

On first run the app opens **Config** without connecting to the cable. Choose
year, engine size, and the matching application/ECU, then **Save and connect**.
Setup creates `config.toml beside the EXE` and profiles with
MQTT disabled and `serial_number = "auto"`. Exactly
one available FT232R is selected automatically. Existing files are preserved.
With no cable or driver, the dashboard still opens and displays connection status.
The executable is unsigned; Windows may display a download/security prompt.

For Python source users and build instructions, see
[portable packaging](packaging/PORTABLE-README.txt). To run source:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[serial,mqtt]"
.\.venv\Scripts\python.exe van_display.py
```

### 2. Create your local configuration

Keep the EXE in a writable folder. Settings, logs and maps are saved beside it.
Existing Documents settings are copied once if no config.toml exists beside the EXE;
old recordings stay in their original folder. For manual setup, copy:

- `config/config.example.toml` to `config.toml beside the EXE`.
- The `config/profiles` folder to `profiles/ beside the EXE`.

Edit `config.toml` in a text editor. Set `[transport].serial_number` to your cable's
USB serial (or keep `"auto"` for one FT232R); use `backend = "ft232r_d2xx"` and `baudrate = 4800`.
For COM, use Config's Windows COM port choice; it saves the port and USB identity.
The 4800 setting is the UART sampling mode for the 160-baud vehicle stream.
The **Config** page saves `[selection]`, which controls the selected decoder and
startup recording view. It takes precedence over the older `active_profile`
setting. Your original transport settings and optional MQTT credentials are
preserved. Choosing a vehicle disables the old two-profile automatic guess:
many of the new ECU families share the same frame length. Use **Config** again
to change ECU. Keep installed ECM/PROM verification fields truthful.

Home Assistant is optional. To use it, put your own broker address and credentials
in the `[mqtt]` section. To run without MQTT, remove the entire `[mqtt]` section;
the dashboard reports an MQTT configuration error but display/logging continue.
Keep this plaintext configuration out of Git and public downloads. Do not use another installation's broker or credentials.

### 3. Run a supported vehicle

With a compatible ALDL cable connected to the supported vehicle and USB, double-click
`ALDLai.exe`. Source users can instead run:

```powershell
.\.venv\Scripts\python.exe van_display.py
```

Use this console launch first so startup errors remain visible. For later launches,
double-click `launch_display.pyw` to use the same local environment without a console.
The dashboard opens on the right half of the screen and connects automatically.
At startup it reads the newest compatible recording with complete data from
`the EXE folder` and displays its last 60 samples, newest at the left.
Empty or unreadable newer files are skipped. A RECORDED banner shows the file
and sample date/time until live frames replace the recorded history. Historical
samples are never republished to MQTT or appended to a new recording.
Turn the ignition on; the dashboard waits when the ECM sends no frames.
Logging starts automatically in `the EXE folder`. Keep each `.meta.toml` file
with its matching `_LOG.txt` recording. Close the window normally to flush the log
and release the cable. The Clear Faults button displays manual instructions;
it does not electronically clear the ECM.

### 1991 GMC C1500 vehicle verification

Confirm the installed ECM service number and PROM/calibration identification,
and identify the cable's chip and USB serial. Confirm those details before
confirming decoded use on the C1500. Its implemented profile is
[`config/profiles/1227747.toml`](config/profiles/1227747.toml).

## Releases

Download the source ZIP and checksum from [GitHub Releases](https://github.com/kj4dxk/ALDLai/releases/latest).
Version format: **YYYY.MM.DD.HHmm**, Eastern time.
See [versioning](docs/Versioning.md) and [release notes](CHANGELOG.md).
Releases include the portable Windows x64 EXE, an optional portable ZIP with
instructions/notices, the matching Python source ZIP, and SHA-256 checksums.

```powershell
python -m unittest discover -s tests -v
python -m g2500_aldl ftdi-devices
python -m g2500_aldl ftdi-capture --serial FTVMY5QN --seconds 60 --uart drive.uart --jsonl drive.jsonl
```

Windows and its FTDI D2XX driver are required for direct USB. Python 3.10+ is needed only for source use. No COM-port name or pySerial is required for the FT232R path.

See [README.txt](README.txt) for detailed operation and [the tab legend](docs/WinALDL-Legend.txt) for sample names and acronyms. Extraction evidence is in `research/`.

## Legacy two-profile detector (core/API)

The earlier detector remains available to core/API callers and legacy configurations
without `[selection]`. The current UI requires an explicit saved choice and keeps
that decoder fixed. For the legacy detector, three consecutive complete frames
with the same length and PROM ID select:

| Frame length | Known profile | Decoder |
| --- | --- | --- |
| 20 bytes | 1991 GMC C1500 2WD 5.7L TBI / 700R4, expected 1227747 | A058 |
| 23 bytes | 1992 GMC G2500 Vandura 5.7L TBI / 700R4, expected 16146299 | A179 |

Confirmation frames retain their original reception times and are logged after
selection. Malformed frames, changing candidates, and reception gaps reset
confirmation. A single different-length frame cannot change profiles. Other
lengths are rejected. Detection resets on USB reconnect.

A confirmed change closes the previous log and MQTT publisher, starts a new log
with matching decoder metadata, changes MQTT discovery/device topics, clears old
history, and updates the dashboard's labels and specification. The saved startup
profile and both profiles' calibrations are preserved. Earlier log errors remain
visible. The Config page disables this detector when saving a vehicle selection.

This deliberately assumes only these two known applications. Frame length and
PROM ID do not uniquely identify an ECM service number or exclude other GM stream
layouts. This feature is profile selection, not verification of an installed ECU.

## Decoder selection and reuse

Both profiles call the same `decode_frame`, snapshot, coolant interpolation,
flag/DTC, UART framing, logging, and MQTT functions. Definitions select the
frame length, conversions, and labels. Use `DecoderConfig(data_standard="a058")`
for published A058 decoding; `winaldl1227747` is a separate legacy compatibility
mode. CLI decode, log, replay-uart and ftdi-capture accept `--standard a058`.
The 1991 GMC C1500 uses `aldlai/c1500` MQTT topics and a separate discovered device; the G2500
retains `aldlai/g2500` unchanged.

## Source and test data

Raw van recordings, installers, DLLs, distributions and Ghidra databases remain local/on Synology and are ignored by Git. Synthetic and derived machine-code test fixtures are included. Five tests requiring local recordings explicitly skip in a clean clone; copy the local files into `captures/` to run the capture-dependent tests.

Earlier versions remain in the existing Synology archives. Git history begins with the current 0.3.0 source snapshot; earlier commit history has not been fabricated. Future source changes will be committed here.

## Licensing

Original code and documentation owned by **kj4dxk** are licensed repository-wide
under **CC BY-SA 3.0 Unported**. See [licensing scope and third-party exclusions](LICENSING.md)
and the [full license](LICENSE-ORIGINAL-CC-BY-SA-3.0.txt).
WinALDL-derived material, GM specifications, TunerPro definitions, and other
third-party portions retain their existing terms and attribution. No additional
third-party redistribution permission is asserted.

## Display-only van dashboard

Run `pythonw van_display.py` from the repository folder. It connects using the saved FTDI or COM configuration, opens on the right half of the primary screen at full usable height, and shows the selected decoder's sensors, flags and fault codes. Newest readings appear at the left of the history columns. The sidebar switches Config, Dashboard, Focused, Gauges, Log and reference pages. Closing the window releases the adapter. Logging starts automatically; no ECM commands are transmitted.

The display shows only decoded data: 16 sensor rows, all 24 individual operating flags, and set trouble codes. Full-name labels use a font 25% smaller than the numeric font. Units appear only in the newest reading column.

Status flags are displayed as filled green circles for 1 and red rings with black centers for 0, across all history columns. Labels use spaces instead of underscores.


## Default WinALDL-compatible logging

The dashboard automatically logs into the Windows personal Documents folder under `WinALDL`, using `YYYYMMDD_HHMMSS_LOG.txt` and the original tab-separated RAW/SENSOR/flag/error schema (US units). Filename collisions advance the filename timestamp to the next unused second; existing files are never overwritten. Each complete valid frame is flushed and fsynced. An independent writer thread keeps file errors off the display/USB thread; unconfirmed rows stay queued for retry and partial rows are rolled back. The footer shows the file, save count, queue, and errors.

Closing the window stops USB reception, drains the log queue, closes the file and releases the USB handle. If Documents remains unavailable during shutdown, pending rows are written to `ALDLai-recovery` under the local temporary directory. The queue is bounded at 10,000 pending frames; overflow and unrecoverable storage failures are explicitly reported, not silently treated as saved. Abrupt process termination, total storage failure or a permanently hung OS I/O call cannot guarantee recovery. Raw records remain local and are not committed to GitHub.

The top-right **Clear Faults** button displays the manual ECM memory-power reset procedure. No verified electronic erase command is available for this 160-baud connection; the button does not transmit, hide codes or claim to reset the ECM. Code status continues to reflect received frames. The procedure is based on the adjacent-year G-van factory manual: https://charm.li/GMC/1991/G%201500%201%2F2%20Ton%20Van%20V8-350%205.7L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Testing%20and%20Inspection/Reading%20and%20Clearing%20Diagnostic%20Trouble%20Codes/Accessing%20and%20Reading%20Diagnostic%20Trouble%20Codes/


### Home Assistant MQTT

Run `launch_display.pyw` to use the project-local `.venv` Python environment.
Install dependencies there with `.venv\Scripts\python.exe -m pip install -e ".[serial,mqtt]"`.
The separate `g2500_aldl/mqtt.py` module accepts decoded core `Snapshot` objects
through `submit()`. The dashboard feeds the same stream used for display/logging;
it never opens a second FTDI connection. Broker failures do not stop the van display
or logging. The display shows MQTT connection/publish status.

Credentials are read from the plaintext `config.toml beside the EXE`
`[mqtt]` section. Use your own broker address and credentials. The old
`ALDLai-mqtt.json` file is supported only when explicitly loaded by a caller;
it is no longer the dashboard default. Keep credential files outside Git.

Retained discovery: `homeassistant/<sensor|binary_sensor>/aldlai_g2500/<key>/config`.
JSON snapshots: `aldlai/g2500/state` (non-retained, one packet per received sample).
Availability: `aldlai/g2500/availability` (retained, with an offline last will).
The device is ALDLai GMC G2500: 16 sensor readings, 24 status bits, 24 stored DTC
bits, stored fault-code list and count (68 entities including the Close Program button and Uptime sensor). Unused DTC bits are disabled
by default. Fault descriptions are attributes of the fault-code sensor. Stored
DTCs are not represented as a claim that the fault is currently active.

Discovery is sent on broker connect and HA's `homeassistant/status` online message.
No telemetry is replayed after a long outage: the publisher holds only the latest
sample, marks the van offline after 5 seconds without frames, and each entity also
expires after 10 seconds without a state packet. Closing the display disconnects
MQTT and publishes offline. The only command topic is the application Close Program button; no ECM commands are provided.

**Uptime** reports seconds since ALDLai started, using one monotonic process
clock. It continues through cable/MQTT reconnects and Config changes, and resets
on application restart. It appears in the display header and publishes every
five seconds on `aldlai/g2500/app/state` (or the selected profile's equivalent),
even without ECU data. This diagnostic duration sensor uses application-only
availability and expires after 15 seconds without a heartbeat. Its seconds,
duration and total-increasing metadata follows [ESPHome's uptime sensor](https://esphome.io/components/sensor/uptime/).

The exact 1992 G2500 factory fuse-block diagram identifies 10 A ECM B as battery
feed and 10 A ECM I as ignition feed. Clear Faults help now specifies ECM B, key
OFF, at least 30 seconds. Source:
https://charm.li/GMC/1992/G%202500%203%2F4%20Ton%20Van%20V8-350%205.7L/Repair%20and%20Diagnosis/Locations/Fuse%20and%20Fusible%20Link%20Locations/Fuse%20Block%20Details/


### Closing without screen control

Publish payload `PRESS` to `aldlai/g2500/command/close` with retain=false
(QoS 1), or press the discovered Home Assistant **Close Program** button.
The MQTT callback queues a normal application close on the Tk UI thread,
which stops FTDI, drains/closes logging and disconnects MQTT. Retained close
messages are ignored. The button follows application availability, independent
of whether van data is fresh. Sensors require both application-online and
fresh-stream availability. The app's last will marks the application offline.
An older running version requires one manual restart to load this handler.


### ALDLai TOML configuration (format version 1)

The active application config is now `config.toml beside the EXE`, with shared
`[transport]` FT232R settings and `[mqtt]` credentials. `active_profile` selects a
relative vehicle profile. Current selection remains `profiles/16146299.toml`
for the 1992 GMC G2500 Vandura 5.7L TBI / 700R4. The application reads the selected vehicle identity, decoder TPS
calibration, cable serial and baud rate from these TOML files. MQTT now reads
the same TOML; the old `Documents/ALDLai-mqtt.json` is no longer the default.
Its contents remain untouched as a legacy copy. Credentials stay local.

`config/config.example.toml` is a placeholder-only source template. The two
profiles in `config/profiles/` are also installed in `profiles/` beside the EXE.
`16146299.toml` is the active 1992 GMC G2500 Vandura 5.7L TBI / 700R4 profile (WinALDL decoder 16144288).
`1227747.toml` records the 1991 GMC C1500 2WD 5.7L TBI and
transmission 700R4 (owner-confirmed). The C1500's ECM is provisional pending label/PROM confirmation;
this profile remains inactive on the G2500 installation. Selecting it uses the shared decoder with
the 20-byte A058 definition and hides the three values absent from that stream.
See [the 1227747 source audit](docs/1227747-Audit.md) for published/WinALDL disagreements.
See `docs/Vehicles.txt`. Python 3.11 uses standard-library tomllib; Python 3.10
uses the conditional tomli dependency. Restart the app to apply config edits.

### A179 reference specification

The unchanged [A179.DS](research/A179.DS) reference is copied from [rchipka/Arduino-ALDL-160-baud on GitHub](https://github.com/rchipka/Arduino-ALDL-160-baud/blob/master/datastreams/A179.DS). Retrieval and source details are in [A179-SOURCE.txt](research/A179-SOURCE.txt).


### A179 application-specific decoding

The active van profile selects `data_standard = "a179"`. Published A179 voltage,
rescaled-TPS and interpolated coolant-table conversions now feed the display,
MQTT and new logs. The library's `DecoderConfig()` default remains legacy
WinALDL numeric behavior for compatibility; use
`DecoderConfig(data_standard="a179")` explicitly in other callers. Application
flag labels and reserved DTC meanings follow A179. In particular, MW2 bit6 means
**regular idle when 1, first-time idle when 0**; MCU2IO bit2 is the governor
overspeed light, and bit6 is unused. See [A179-Audit.txt](docs/A179-Audit.txt).

New live logs use application-specific flag/DTC headers in the same 88-column
TSV structure and have a `.meta.toml` sidecar recording the decoding standard
and TPS endpoints. Keep the sidecar with its log. The parser reads it
automatically; old logs without a sidecar retain legacy interpretation.

## Building the portable EXE

Use 64-bit Python 3.11 on Windows:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r packaging/requirements-build.txt
.\.venv\Scripts\python.exe packaging/build_windows.py
```

Output: `dist/ALDLai.exe`. Build inputs explicitly include only public profiles,
reference specifications, licenses, and runtime dependencies. User configuration,
MQTT credentials, and recordings are not bundled. The build does not bundle or
install the FTDI Windows driver. `ALDLai.exe --smoke-test report.json` exercises
first-run setup, the actual Tk dashboard, bundled MQTT support, logging, and
normal close in a temporary configuration without opening USB or MQTT connections.

### Observed maps

Config shows direct FT232R USB and Windows COM connections together in one
adapter list. An FTDI cable can have two rows, one for each connection method.
Select a row and use **Save and connect** at the bottom right. Leaving Config
discards unsaved edits; returning reloads the saved choices. There is no Cancel
button or separate USB/COM switch.

When the selected cable is unavailable and exactly one replacement adapter is
clear, a **Connect** button appears beside its name in a status notice. Clicking
it rechecks availability, saves that connection and restarts reception using the
same vehicle. USB/COM paths for one identified FT232R count as one physical
adapter, preferring the current connection method. Nothing switches without a
click; ambiguous, busy or hidden identities do not trigger a replacement offer.

**Maps** builds recent BLM and INT averages (counts), O2 averages (volts), and sample counts
from running-engine frames, including open-loop operation. Rows are RPM bins;
columns are manifold absolute pressure in kPa. These are observed data, not
ECM tune tables. Tap a map button; drag or scroll the grid to see all cells.
Cells invert their background and text colors briefly as samples arrive.

Each map is saved atomically to its own `map-<decoder>-<PROM>-<metric>.json`
file beside the EXE, restored at startup, and updated during live reception.
Decoder/PROM identities stay separate. Blank cells have no samples. Recording
playback is not accumulated again. Logs and config.toml now share the EXE folder;
source runs use the project folder. Keep the EXE and its data together when moving it.

Averages use exponentially weighted observations from the latest 15 seconds
within each cell, with a three-second weight half-life. A revisit after more
than ten seconds, reconnect, or restart starts fresh and replaces the previous
estimate. Untouched saved cells remain visible. Sample-count maps remain lifetime
counts. See [map averaging and settling](docs/Map-Averaging.md).

INT and BLM are displayed and published as fuel correction percentages:
(counts / 128 - 1) * 100, with nominal 0%. Event counters remain counts.
WinALDL logs and saved map accumulators retain original counts; loaded maps
are converted for display so existing observations remain compatible.

Map cells use the Lovelace ALDL weather-map palette: blue, cyan, green, yellow,
orange, red, purple. Each map automatically scales from its lowest to highest populated cell.
Blank cells are excluded; equal values use the middle color. The legend updates
with live values. Colors are relative to that map, not diagnostic limits. Updating cells swap their normal background/text colors.

Maps > IAC shows two tables side by side, saved separately beside the EXE.
Idle IAC: coolant temperature rows (40-240 F, 10 F bins) and Park/Neutral or
Drive columns, using stationary ECM-indicated idle samples after a five-second
settling delay and a three-second RPM/TPS stability check. Return-to-idle IAC:
RPM rows (0-3000, 250 RPM bins) and seconds since throttle closure columns
(0-30 seconds, 2-second bins). Each cell is average commanded IAC steps.
The A179/A058 decoder must first observe stationary idle to establish closed
TPS; closure means within 0.03 V of that learned position. A transition from
open to closed throttle starts the timer. Reopening, engine stop, reconnects,
and timing discontinuities/gaps over 4 seconds reset the return state. These
are sampled observations, not exact subsecond throttle-release measurements.
Each table has its own smooth dynamic color scale and update inversion.

Maps > TPS shows two side-by-side maps with shared RPM rows (250 RPM bins)
and MAP pressure columns (10 kPa bins). The left is average TPS (%); the right
is TPS sample standard deviation in percentage points. Both include only moving,
engine-running frames. Each cell shows its retained sample count n; n < 2 shows
gray N/A. Weighted statistics persist for display; the first new visit replaces
the saved result after reload. Each pane uses its own dynamic smooth color scale. Variation
reflects the spread of observations, including mixed gears/conditions, and does
not by itself establish hesitation. Maps > Samples remains the coverage map.

The Idle Speed Target readings use a smooth color gradient based on absolute
actual-RPM error during stationary ECM-indicated idle: green at 0 RPM error,
yellow at 50, orange at 100, red at 150 and above. Smoothstep interpolation
blends between those colors. These are display references, not factory fault limits. Engine-off, moving
or non-idle readings are gray. Each historical cell uses its own sample state.
