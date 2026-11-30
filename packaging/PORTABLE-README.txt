ALDLai - portable Windows x64 application

Download ALDLai.exe and double-click it. No Python installation, pip commands,
application installer, administrator access, or extraction step is required.
The single EXE contains Python, Tk, MQTT support, profiles, and specifications.
It extracts its runtime to your Windows temporary folder while running.

Connect a compatible FT232R ALDL cable. Its FTDI Windows USB driver is required;
Windows normally obtains it automatically. If the driver is missing, use the
official driver from https://ftdichip.com/drivers/d2xx-drivers/ . The EXE does not
install drivers or change Windows COM configuration. Config also supports
compatible WinALDL sampling cables through Windows COM. Select the desired
connection row in the combined USB/COM adapter list, then Save and connect.
Both direct FTDI and COM automatically reconnect after cable/driver errors.
USB COM serial identity follows the adapter when its COM number changes.

First run shows Config in the right pane, with navigation on the left.
Choose year, engine size, and the matching vehicle application / ECU. The
three lists are always visible: tap to select; swipe or scroll to browse.
There are no dropdowns. Rows and navigation controls use DPI-scaled 48-DIP touch
targets. Config is the first navigation item. The hamburger button collapses it.
An Open WinALDL application and bit notes button opens the selected ECU notes
as a TXT beside the EXE, using the Windows default text-file app. Confirm
your installed ECM/PROM: year and engine alone do not uniquely identify a stream.
Save and connect stores the choice in config.toml beside the EXE. Setup only
appears again if that file is moved, renamed, or deleted, or Config is clicked.
All 14 original WinALDL 1.10a families are implemented; the separately researched
A179 G2500 and A058 C1500 interpretations remain available. G2500 is preselected.
The saved selection takes precedence over active_profile and disables the old
two-family automatic guess. Frame length alone cannot distinguish all families.
Manual and Not listed years expose the same ECU list with engine N/A. Leaving
Config discards unsaved edits; Save and connect is at bottom right. Select USB
or COM by choosing its adapter row; there is no separate connection switch.
The adapter scrollbar appears only when rows overflow. When the selected cable
is missing and exactly one replacement is clear, an explicit Connect shortcut
offers it; nothing switches without a click. Existing MQTT settings are preserved.
Changing ECU closes the previous log and USB handle, then reconnects using the
new selection. Dashboard, Config, Specification, and Clear Faults switch the
right-pane content; logging continues while browsing configuration and help.
Focused follows Dashboard and shows only its data table and history, with the
vehicle header, fault block, logging footer, and MQTT status hidden. Log opens
the newest recording in its default app or Explorer, and offers a copyable path.
Clear Faults includes the complete G2500 manual reset reference. The executable
and window use the amber engine icon with large GM lettering.

MQTT is optional and disabled in fresh configurations. To enable it, add your
own [mqtt] section to config.toml. No account credentials are embedded.
Logs are created beside the EXE. Settings (config.toml and profiles), logs,
and map-*.json files travel with the EXE. Use a writable folder. Old Documents
settings are copied once when no config.toml exists beside the EXE; old logs
are left intact in their original folder. The latest compatible recording is
displayed at startup until fresh vehicle data arrives. Close normally to flush
the log and release USB. Do not run another reader against the same cable.

Windows 10/11 x64 is the target. The executable is not digitally signed, so
Windows may display a download/security prompt. No security settings need to
be changed by the application. GitHub releases provide SHA-256 checksums.

Original portions owned by kj4dxk: CC BY-SA 3.0 Unported, with third-party
terms preserved; see LICENSING.md and LICENSE-ORIGINAL-CC-BY-SA-3.0.txt.
Bundled third-party notices are in third_party_licenses inside the executable
and alongside it in the optional portable ZIP. Python/Tk retain their notices;
Paho MQTT retains its Eclipse licenses. PyInstaller's bootloader is distributed
under its license exception. The FTDI driver is not bundled or relicensed.

Maps shows observed BLM, INT and O2 averages and sample counts by RPM and MAP
pressure. These are measurements, not tune tables. Only running-engine samples
within the displayed axes are included, including open-loop operation. Separate
files for decoder/PROM/metric prevent mixing calibrations. Inverted cells are
receiving new samples. Drag the grid or use the scrollbars to see all cells.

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
Drive columns, using stationary ECM-indicated idle samples. Return-to-idle IAC:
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
engine-running frames. Each cell shows its sample count n; n < 2 leaves standard
deviation blank. Online Welford statistics persist with each map and resume
after reload. Each pane uses its own dynamic smooth color scale. Variation
reflects the spread of observations, including mixed gears/conditions, and does
not by itself establish hesitation. Maps > Samples remains the coverage map.
