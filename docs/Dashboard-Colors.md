Dashboard and Focused share these presentation rules. These scales do not
change decoding, logs, MQTT, nominal references, or stored fault status.

- INT and BLM are green at zero correction, smoothly approaching blue for
  negative correction and orange for positive correction. Full color is reached
  at 25% magnitude. This is a display scale, not a diagnostic limit.
- Battery voltage is green within the selected vehicle's nominal range. Outside
  that range it smoothly reaches yellow at 0.5 V departure and orange at 1 V.
  This does not represent the ECM low-battery bit's unverified trip voltage.
- Knock Event Counter samples are green when unchanged or when establishing a
  baseline, orange for an increment of one, red for two, and NWS violet #9c27b0
  for three or more. Each sample retains its original classification in history.
  A near-maximum to near-zero transition is treated as an 8-bit rollover; other
  decreases establish a new baseline. Reconnects and reception gaps over four
  seconds also establish a new baseline. These are events between received
  samples, not an event rate or a measurement of knock severity.
- When readings are recorded history, disconnected, or over four seconds old,
  numeric colors are dimmed to half brightness. Stored per-sample colors remain
  intact; dimming is a rendering effect, not a reclassification.
- Reported stored fault descriptions are orange. NONE and waiting text are
  white. Orange does not claim the faults are currently active.

Existing O2 lean/rich, coolant temperature, target-idle accuracy, and binary
circle conventions remain in use. Ordinary binary nominal cells mirror the
latest state; the mixture and distributor pulse references show both states.
