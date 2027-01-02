# OBD1and2 project instructions

- This repository is public at the owner's explicit request.
- This is an independent source copy of kj4dxk/ALDLai. Keep credentials, VINs, USB serial identifiers, live configuration and raw captures out of Git. Preserve original and third-party licensing. Do not modify the separate ALDLai working tree as part of this project.
- Commit source changes here; use version tags for concrete releases. Do not invent historical commits.
- Keep `CHANGELOG.md` updated under `Unreleased` as work is completed. Replace the placeholder with concise entries describing the changes. Open or update a GitHub pull request only when the owner explicitly requests it.
- Supported connections are FT232R through FTDI D2XX and compatible WinALDL sampling cables through Windows COM, explicitly authorized by the owner. Keep both reconnecting automatically; never scan ports by opening them or silently switch physical adapters.
- Raw vehicle/USB captures remain local or on Synology in the ignored captures folder. Do not commit credentials, driver DLLs, executables, build outputs or Ghidra databases.
- Run `python -m unittest discover -s tests -v` for relevant changes. Recording-dependent tests may skip when local captures are unavailable; report those skips.

- Do not use screen/UI automation to close the dashboard. Publish non-retained PRESS to obd1and2/aldl/g2500/command/close (QoS 1), or use the Home Assistant Close Program button. If the running version predates the handler, ask for one manual close; never force-kill it and risk the log.
- The new OBD-II display uses non-retained PRESS at obd1and2/command/close when its optional MQTT connection is configured. Its window close also drains the acquisition/log owner. Never send service 04, ECU writes, active tests or firmware updates without a new explicit request.
- OBD-II: open only the explicitly selected OBDLink port. Reading ATI/STI/STDI identity on that selected port is authorized. Do not scan unrelated ports by opening them.
- Direct FTDI D2XX access to the explicitly selected OBDLink USB identity is authorized and preferred by the owner. Use its normal 115200-baud UART commands, never the ALDL sampling decoder. Do not silently fall back to COM or change VCP/EEPROM/driver settings.
