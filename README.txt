G2500 / C1500 ALDL Python library 2026.11.28.2225 - FT232R direct USB
================================================

This release focuses ONLY on FT232R access through FTDI's D2XX API.
The existing COM reader is retained unchanged and is not the current development path.

CONFIRMED CONNECTED DEVICE
Chip: FT232R (D2XX device type 5)
USB VID/PID: 0403:6001
USB serial number: FTVMY5QN
Description: TTL232RG-VREG1V8
Installed FTDI driver version: 2.12.36.20
D2XX DLL: detected in Windows DriverStore; no DLL is bundled or downloaded.

D2XX was successfully opened by USB serial using FT_OpenEx. Normal UART mode,
4800 baud, 8N1, flow control disabled, DTR/RTS enabled, timeout 250 ms and latency
2 ms were configured successfully. No COM name/handle and no pySerial is used.
A 5-second saved capture contained 792 UART bytes and two valid 23-byte payloads.
Both decoded PROM IDs were 5861 (0x16E5), matching the existing WinALDL van log.
The engine RPM in that probe was 0. A further 3-second CLI test delivered one
valid frame, zero invalid frames, with an incomplete trailing payload retained.
The adapter handle was closed after every test. No EEPROM or persistent driver
settings were altered. Windows may continue to display COM5; D2XX does not use it.

WHY THERE IS NO 'TRUE 160-BAUD UART' MODE
This van's 160-bit/sec ALDL uses pulse-width encoding. It is not ordinary UART
160-baud 8N1. Each ALDL bit contains transitions; bytes are MSB first with special
sync framing. Setting a UART rate to 160 would not decode that waveform.
There is a separate FT232R limit: FTDI specifies a 3,000,000/divisor baud clock,
with the divisor around a 14-bit maximum of 16,384. 160 would require divisor
18,750, outside that range; the nominal low-end rate is about 183 baud.
The library therefore rejects 160 as an unsupported UART sampling setting.

The working direct mode uses the FT232R UART at 4800 (or 2400) and decodes the
160-bps ALDL pulses exactly as WinALDL did, using UART input bit 4 and software
frame assembly. 'Direct USB' removes the COM interface; it does not turn the ALDL
pulse protocol into ordinary UART bytes. FT232R bit-bang modes are a separate
possible raw-waveform approach, not implemented or claimed as verified here.

QUICK START
Python 3.10+, standard library only for FT232R D2XX on Windows. The installed
FTDI CDM/D2XX driver supplies the DLL. A 64-bit Python uses ftd2xx64.dll from the
amd64 driver directory; a 32-bit Python uses its matching i386 DLL.

From this folder:

    python -m g2500_aldl ftdi-devices
    python -m g2500_aldl ftdi-capture --serial FTVMY5QN --baud 4800 --seconds 60 --uart new-drive.uart --jsonl new-drive.jsonl

If exactly one available FT232R is connected, --serial may be omitted. The reader
refuses ambiguous choices, devices identified as another chip type, and busy devices.
Close WinALDL before direct capture; Windows drivers grant exclusive device access.
Both output filenames must be NEW. Ctrl+C safely closes the device. Exact UART
bytes are saved separately from decoded JSONL, including invalid-length events.
Neither timeout nor EOF fabricates a sync delimiter or final frame.

Replay a saved USB capture:

    python -m g2500_aldl replay-uart captures/ftdi_direct_20261128_probe.uart

Verify the original WinALDL log:

    python -m g2500_aldl log captures/20261128_184147_LOG.txt

Run the tests:

    python -m unittest discover -s tests -v

Optional package installation:

    python -m pip install ".[mqtt]"

No pySerial installation is required for these FT232R commands. It remains an
optional dependency only for the existing COM functionality, which is unchanged.

PYTHON API
    from g2500_aldl import D2XXAPI, D2XXConfig, D2XXReader
    api = D2XXAPI()
    devices = api.list_devices()
    with D2XXReader(D2XXConfig('FTVMY5QN'), api) as cable:
        events = cable.read_events()  # one bounded read; repeat as needed
        for event in events:
            if event.valid:
                from g2500_aldl import decode_frame
                print(decode_frame(event.payload).to_dict())

DATA / VALIDATION
Payload profile: WinALDL 16144288, 23 decoded bytes, for 1992 GMC G2500 5.7L L05.
Expected physical ECM 16146299 / mask $99 is an application inference. Configured
VIN 1GDEG25K8N7501591 is user metadata, not an identity read over ALDL.

29 tests pass, including:
- 2,663 original-machine-code sensor fixtures / 39,945 numerical comparisons.
- Original-machine-code UART worker parity across chunking, noise and sync cases.
- 77 real WinALDL log rows / all 4,928 sensor and flag comparisons match US units.
- Replay of the actual FT232R USB capture exactly reproduces saved payloads.
- FT232R-only selection, busy-device errors, failure cleanup and API status checks.
- Existing decoder/COM regression tests, without changes to the COM reader file.

A short live hardware probe and CLI capture passed. Extended running-engine and
road testing through this Python backend have not been performed. There is no
checksum in this extracted ALDL stream; 'valid' means the frame length is 23.
Sensor conversions, flags, diagnostic labels, byte layout and provenance are in
research/extracted-tables.json, REVERSE_ENGINEERING.txt and g2500_aldl/decoder.py.

FILES
captures/20261128_184147_LOG.txt - unchanged original WinALDL processed TSV
captures/validation-report.json - real-log comparison report
captures/ftdi_direct_20261128_probe.uart and .jsonl - actual D2XX USB capture
captures/ft232r_cli_20261128.uart and .jsonl - actual CLI hardware test
research/ftdi-hardware-probe.json - device identity, DLL path, probe results
research/FT232R_D2XX.txt - FTDI documentation and protocol findings
research/uart-worker-assembly.txt - authoritative original framing loop
tests/fixtures/ - original-machine-code reference fixtures
provenance.json / sha256-manifest.json - source and saved-file checks

The source library and test/research material are for the user's project. No new
redistribution license is asserted for material derived from WinALDL.

LICENSING
Original code and documentation owned by kj4dxk are licensed repository-wide
under Creative Commons Attribution-ShareAlike 3.0 Unported (CC BY-SA 3.0).
See LICENSING.md for scope and LICENSE-ORIGINAL-CC-BY-SA-3.0.txt for full terms.
Third-party and WinALDL-derived portions retain their existing terms.
