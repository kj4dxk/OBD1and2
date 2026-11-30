# Connections and reconnect behavior

Config offers large direct-tap backend buttons and a scrollable, 48-DIP COM
list with adapter descriptions. No dropdowns. Inventory runs on a background
thread once per second and never opens ports. UI updates are applied on the
Tk thread. Destroying Config stops its monitor and cancels its UI timer.
Disappeared selections remain visible; attaching a cable does not silently
change the saved backend. Save and connect writes the vehicle and connection
together using validated, atomic TOML replacement and preserves MQTT settings.

## Common receiver

Both backends use one worker, decoder, logger, MQTT publisher and stop event.
They never open the same adapter through D2XX and COM concurrently. Reads have
bounded timeouts; errors close the current reader before waiting 1, 2, 4, then
5 seconds between retries. Waiting is interruptible on program close. A valid
decoded frame resets retry delay. Reconnect creates a fresh frame decoder and
profile detector and clears message-rate/reference-pulse averaging across the
gap. Empty reads alone are normal with the ignition off and do not cycle the
connection. Logging stays open across transport interruptions.

D2XX remains FT232R-only. Automatic selection requires exactly one available
FT232R and pins its USB serial for the session, including subsequent retries.
An explicit FTDI serial in TOML remains supported. Driver/API errors trigger
reopen; a busy adapter is retried without bypassing its owner.

COM uses pySerial at the existing WinALDL sampling rate (4800 by default),
8N1, no software/hardware flow control, RTS/DTR enabled as before. No bytes or
ECM commands are transmitted. This is the existing sampled ALDL waveform
decoder, not ordinary 160-baud UART or 8192-baud ALDL support. Only compatible
cables can supply its required samples. All selected 20/23/25-byte decoder
families work through either backend.

USB COM identity uses serial number, VID/PID, and interface when available.
Exactly one matching adapter is required. COM reassignment is followed on
retry; a two-second inventory check also catches disappearance/reassignment
when the driver returns empty reads instead of an error. Devices without a
unique USB serial use the selected port and saved hardware ID; identical or
incomplete Windows identities cannot prove which physical adapter is attached.
The UI shows that a different adapter occupies the old number and requires an
explicit tap to replace the selected identity. There is no probing of unrelated
ports. Port errors, permission/busy errors and enumeration failures are surfaced
in status and retried. A configured adapter may be absent when saving.

The portable EXE includes pySerial and its license. Source users can install
`.[serial,mqtt]`. Windows adapter drivers are still required.

Implementation follows the upstream [pySerial port inventory API](https://pyserial.readthedocs.io/en/latest/tools.html)
and [serial API](https://pyserial.readthedocs.io/en/latest/pyserial_api.html).
Inventory availability does not mean a port is free to open. Drivers may briefly
assert RTS/DTR while opening, as described in the upstream API documentation.

Validation covers identity changes/ambiguity, selected-port disappearance,
atomic saves and preservation of unrelated settings, both receiver retry loops,
cleanup and bounded reads, reopened frame-state isolation, all three frame
lengths, and the touch chooser. Mock disconnect tests exercise failure paths;
they are not a claim of a physical unplug/replug test on every cable/driver.
