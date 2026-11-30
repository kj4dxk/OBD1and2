# WinALDL decoder coverage

All 14 families dispatched by WinALDL 1.10a's `0x41a8c0` decoder switch are
implemented. Unused ECM strings elsewhere in that executable do not establish
another implemented decoder. These additions preserve WinALDL's interpretations;
they do not establish physical vehicle compatibility or identify an installed ECM.

| WinALDL selection | Frame bytes | Decoded sensor rows |
| --- | ---: | ---: |
| 1227747 / 1228062 | 20 | 13 |
| 1227170 | 25 | 16 |
| 1228746 | 20 | 13 |
| 1225550 / 1225570 / 1225610 | 20 | 12 |
| 1227808 | 20 | 13 |
| CLCC 1984 truck | 20 | 12 |
| CLCC 1984 car, 1985, 1986 | 20 | 13 |
| 1985 2.8 litre MPI | 25 | 15 |
| 1986 2.8 litre MPI | 25 | 16 |
| 1226870 | 25 | 16 |
| 1227165 | 25 | 15 |
| 1227148 | 25 | 19 |
| 1226026 | 20 | 12 |
| 16144288 | 23 | 16 |

The existing published A179 G2500 and A058 C1500 decoders remain separate choices.
Common coolant conversions, TPS conversion, snapshot handling, FT232R reception,
logging, display, and MQTT publication are reused across the additional families.
No original executable, emulator, or decompiler is needed at runtime.

## Selection and the website reference

The Config page filters the factual application rows in
[WinALDL's supported ECM list](https://winaldl.joby.se/aldldata.htm) by year and
engine size, then requires an application/ECU choice. There are 176 expanded
year/application rows from that page, plus the existing researched vehicle
choices and manual access to all 14 families. The website does not list a year
or displacement for its Holden entry; it remains under **Not listed**.
The source's complete family application notes are scrollable in the page.
Its incomplete/ambiguous-ECM qualification is retained. TBI/PFI uses ALDL pin E;
CLCC/carburetor streams use pin D, per that reference.

The `[selection]` section of `Documents/ALDLai/config.toml` records year, engine,
application, decoder, ECU family, and configuration location. There is no
registry/sidecar memory of the choice. A missing file or a different configuration
location requires setup again. Existing configurations get the chooser once to
establish this selection. Config reopens it on demand in the main right pane.
Saving uses a validated temporary TOML file and atomic replacement; failure
preserves the previous file and keeps the chooser open. Cancel does not save.

An explicit selection disables the earlier 20/23-byte automatic guess. Multiple
families have identical lengths, and no reliable identity signature has been
established. Fixed 25-byte reception was added to the FT232R path; the COM reader
was not changed. Changing ECU drains the old logger and releases USB/MQTT before
connecting with the new profile. Separate logs carry the decoder in metadata.

## Validation and interpretation limits

`research/extract_all_profiles.py` translates sensor computations preceding
WinALDL's statistics calls and extracts raw-field, flag, DTC, and sensor labels.
`research/verify_all_profiles.py` runs the original x86 code with Unicorn,
extracts sensor locations from the logger arguments, and compares calculations.
Both tools require a local original WinALDL executable; neither is a runtime dependency.

The checked-in independent oracle contains 103 frames per family: zero, all 255,
an ascending frame, and 100 deterministic random frames, totaling 1,442.
Tests also exercise display rows, real Tk painting/navigation, the actual chooser,
25-byte reception, every family's log/metadata round trip, MQTT discovery,
configuration persistence/reset, failed saves, and graceful reconfiguration.
These are software tests; the newly added families have not been road-tested.

Known inherited issues are kept visible rather than presented as verified GM facts:

- Some WinALDL DTC tables repeat code numbers across registers. New-family MQTT
  DTC keys include the register and bit so independent bits cannot overwrite one another.
- Several original logger calls pass a floating-point argument to an integer
  formatting string. ALDLai logs the computed value with the correct numeric type.
- 1227148 multiplexes its final five received bytes using MW2 bit 5. Mode-specific
  readings are blank when unavailable. WinALDL's `MCUIO3 (Not in 10k mode)` label
  conflicts with its code: that diagnostic-status object field receives byte 23
  when bit 5 is set, and is cleared otherwise. The original label is retained;
  the data and applicability follow the extracted branch, not the label's prose.
- WinALDL's combined/application-dependent flag names remain such. The website's
  bit notes are available for comparison; these families are not newly researched
  per-calibration GM definitions. Unscaled BPW fields have no invented millisecond unit.
- Nominals researched for the G2500 are not copied onto other engines.

WinALDL-derived conversions, labels, tables, fixtures, and website reference facts
retain their existing provenance/third-party status under `LICENSING.md`.
