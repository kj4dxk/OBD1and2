# Reading Maps → ALDL

This view uses the normal A058 (20 bytes) and A179 (23 bytes) profiles. It runs in memory alongside the existing saved maps. Reconnecting, changing PROM/profile or restarting clears the session. Raw logs and MQTT payloads stay unchanged.

## What the numbers mean

- **O₂ crossings/s** comes from the change in word 20 modulo 256 divided by elapsed reception time. A dash means there is no continuous pair of running frames or the last reading is stale. A counter reset during a running interval can resemble a wrap. The counter records rich/lean transitions, not complete oscillations.
- **REF high** shows the percentage of running frames with word 1 (MW2) bit 2 set in the last 30 running frames. Each 500 RPM band compares that window with the full session. Both columns show 100 × high frames / total frames in that band and the counts used. A dash means no recent samples. Session counts survive stops and timing gaps, excluding zero RPM frames. The dashboard keeps the instantaneous bit and **Reference Activity** over the last 60 seconds of received frames, including engine stops. A low sample can occur during normal operation and by itself does not indicate a missed spark or ignition fault.
- **BLM** shows mean correction as a percentage of 128, with the accepted sample count. Green outlines the latest accepted cell. To reduce errors from serial timing, the previous BLM is held until the next MAP and RPM samples arrive. Both samples must be in closed loop and in the same estimated cell, within 75 RPM and 3 kPa. These stability limits are application choices. Quick changes between frames are still possible.
- **Word timing** shows nominal word starts. The receiver reports a frame at the next sync. At 160 bits/s each 9-bit word takes 56.25 ms. Subtract the displayed Before RX interval from the frame receipt time. Word 19 (BLM) starts 675 ms after MAP. These estimates exclude USB buffering and scheduling delay. The ECM may have calculated a value earlier.

Timing gaps outside 0.5–1.6 nominal frame periods or zero RPM restart the rate and REF window and prevent pairing across the break. Previously accepted session cells remain. A stale display is marked after five seconds.

## Interpreting the 4×4 grid

For A058 with PROM ID 0x24F5, the ASDU $42 model estimates the active cell. RPM boundaries are 750, 1800 and 2600 with 75 RPM hysteresis. Load boundaries are 20, 128 and 192 with 8 counts of hysteresis. These are **internal counts**, not kPa. The model approximates filtered MAP with raw word 7 and applies the E593/FC1C scaling. Boundaries and hysteresis come from D2AC–D2B3 and DC3E–DCE3. The serial stream does not report the active cell index, and PROM ID alone cannot authenticate a calibration.

For all other A058 and A179 PROMs the grid uses ordinary display bins at 1000, 1800 and 2600 RPM and 30, 50 and 75 kPa. The 1992 G2500's $99 cell thresholds remain unverified. Do not use the observed grid as a replacement calibration.

See [A058](../research/A058.DS), [A179](../research/A179.DS) and the [A058 source audit](1227747-Audit.md).
