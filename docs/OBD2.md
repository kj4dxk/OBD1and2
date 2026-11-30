# OBD-II implementation

## Direct USB

The verified OBDLink contains an FT232R. `usb.py` opens its explicitly selected
USB serial identity using FT_OpenEx and exchanges bytes with FT_Read/FT_Write
through FTDI D2XX. No Windows COM port/handle is required. The same prompt parser,
AT/ST commands, normal 115200-baud UART and read-only OBD-II polling are shared
between direct USB and the explicit COM alternative. This is not ALDL pulse
sampling or a raw USB CAN implementation. The STN1100 still handles vehicle buses.

Config lists USB/D2XX and COM as separate routes in one adapter table. Direct USB
does not silently fall back to COM. Driver packages and EEPROM/VCP settings are
not altered. Device identity is verified after open and during polling; failed
setup and shutdown release the handle. Tests prove a complete synthetic USB
session works with both COM enumeration and COM construction forbidden.

References: [FTDI direct-driver overview](https://ftdichip.com/Drivers/) and
[D2XX programming guide](https://ftdichip.com/wp-content/uploads/2025/06/D2XX_Programmers_Guide.pdf).

## Primary references

- [OBD Solutions programming manual](https://www.scantool.net/scantool/downloads/678/obdlink_frpm_e.pdf): prompt-delimited UART, AT/ST commands and identity queries.
- [Manufacturer's older OBDLink firmware page](https://www.scantool.net/downloads/updates/obdlink/): older OBDLink/OBDLink S family. No update performed.
- [python-OBD command catalog](https://python-obd.readthedocs.io/en/latest/Command%20Tables/) and [decoder source](https://github.com/brendan-w/python-OBD/blob/master/obd/decoders.py): standard PID/service formulas cross-check only; implementation is independent, with no copied code.

## Architecture

protocol.py owns one outstanding command until the > prompt, accepts fragmented reads, supports cancellation and fails/reopens after timeout instead of confusing a late reply with a new command. Configuration uses ATE0, ATL0, ATS1, ATH1 and ATSP0. STI/STDI/STSN collect identification. No persistent baud/NVM settings are written.

11/29-bit CAN responses are separated by sender. PCI lengths and continuation sequences are enforced, including interleaved senders. ISO/J1850 retains its three-byte sender header and discards its check byte. The adapter handles physical-bus checksums/CRC; application checks framing and lengths. Header-off short replies are accepted for replay, but runtime enables headers to distinguish ECUs.

pids.py independently decodes common Mode 01 numeric values, PID support masks and P/C/B/U DTC numbers. Unknown supported PID bytes remain hex. Wideband equivalence ratio and voltage are separate from narrowband oxygen voltage. MIL/readiness/fuel-system status retain structured status bits/codes rather than claiming every manufacturer interpretation.

session.py discovers supported PID pages, polls fast engine PIDs plus round-robin slower/unknown PIDs, and polls stored/pending/permanent DTCs at startup and every 30 seconds. VIN is optional. No data, negative and unsupported replies remain raw exchange records rather than zero readings. Each value has its own ECU/PID and UTC receipt timestamp. These are sequential polls, not simultaneous snapshots. Fifteen seconds without a valid PID triggers reconnect; retry waits are interruptible. Only the explicitly selected COM identity is opened.

JSONL capture retains raw replies plus decoded values, opens with collision-resistant exclusive filenames, line-flushes, surfaces/retries write failures, and fsyncs on close. Startup replay skips empty new files and malformed trailing lines. Restored data remain marked stale. OBD-II logs intentionally do not use the incompatible fixed WinALDL row format.

The map bridge converts trim percentages into the inherited map engine's centered internal representation; public UI/log/MQTT values remain percentages. Same-ECU RPM/MAP and values must be at most three seconds old. No IAC counts or target RPM are fabricated.

## Verification limits

Verified actual device: OBDLink r2.7 / STN1100 v3.3.0 / ELM327 v1.3a at 115200 baud. It reported zero vehicle voltage during identification. The stored protocol was 3; that does not establish the RAV4 bus. ATSP0 is used before discovery.

Synthetic tests cover partial prompts, cancellation, timeout, 11/29-bit CAN, interleaved senders, ISO headers, sequence/length failures, formulas, bitmap discovery, DTCs, selected-port ownership, capture/replay and graceful stop. Both OBD-II and inherited ALDL standalone smoke tests are required. Live RAV4 PID support/polling speed and Toyota enhanced data remain unverified.
