Binary nominal cells mirror the latest state and relevance, including A/C and
torque-converter status. Rich mixture and distributor reference pulses retain
their two-state references. Unused rows remain empty.

Coolant table/history and gauge colors share one smooth interpolation. For the
196–222 °F vehicle reference, the anchors are blue at 136 °F and below, green
from 196 through 212 °F, yellow at 222 °F, orange at 232 °F, and red at 247 °F
and above. Interpolation uses smoothstep between RGB anchors. Other vehicles
use their own nominal range: low minus 60, low, high minus 10 (at least low),
high, high plus 10, high plus 25. Unknown ranges retain the existing green.
These are display references, not verified manufacturer overheat thresholds.

The published A179 specification identifies MWAF1 bit 2 as LOW BATTERY (1=LOW)
but supplies no switching voltage. WinALDL decodes the reported bit; its
decoder cannot establish the ECM's calibrated threshold. The full name says
“Low battery (trip voltage unverified)” until a matching calibration or factory
specification establishes the value. No voltage threshold is invented.

Source: https://github.com/rchipka/Arduino-ALDL-160-baud/blob/master/datastreams/A179.DS
