# Nominal references for all vehicle selections

The Dashboard and Focused tables use the selected decoder's sensor names and
units. Every catalog application and all 14 manual WinALDL families receive the
applicable shared references. Values alone appear in the Nominal column.
These are comparison references under the conditions below, not diagnostic
pass/fail limits or a substitute for the installed calibration's service manual.

## Shared references

- Speed 0 MPH: stationary. TPS and scaled TPS 0%: closed throttle, subject to
  configured voltage endpoints.
- MAP 101.325 kPa: standard sea-level atmosphere, engine stopped; not an idle
  manifold-pressure target. [BIPM standard atmosphere](https://www.bipm.org/en/committees/cg/cgpm/10-1954/resolution-4).
- O2 / O2AVG 0.450 V: rich/lean crossover reference, not a voltage to hold.
  [GM oxygen-sensor description](https://charm.li/GMC/1992/G%202500%203%2F4%20Ton%20Van%20V8-350%205.7L/Repair%20and%20Diagnosis/Sensors%20and%20Switches/Sensors%20and%20Switches%20-%20Powertrain%20Management/Sensors%20and%20Switches%20-%20Computers%20and%20Control%20Systems/Oxygen%20Sensor/Description%20and%20Operation/).
- INT / BLM 128 counts: neutral fuel correction, not an allowable-range limit.
  [GM integrator/block-learn bulletin](https://charm.li/Oldsmobile/1986/Delta%2088%20V6-231%203.8L/Repair%20and%20Diagnosis/Technical%20Service%20Bulletins/All%20Technical%20Service%20Bulletins/ECM%20-%20Integrator%2FBlock%20Learn%20Information%20and%20Operation/).
- Battery 13.5–14.5 V: conventional charging at running idle.
- EGR duty 0%: idle. Knock retard 0 degrees: no active retard; not a nominal
  for cumulative knock counters or spark advance.

## Family references and overrides

The [GM 1988 Firebird 5.7L scan-data table](https://charm.li/Pontiac/1988/Firebird%20V8-350%205.7L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Testing%20and%20Inspection/Scan%20Tool%20Testing%20and%20Procedures/Typical%20Sensor%20%22Scan%22%20Data%20Values/)
provides general North American GM warm-idle references: coolant 185–221 °F,
IAC 5–50 steps, and charging voltage above. These are broad comparison values,
not a claim that every engine/calibration has identical specifications.
The 1226870 / 1227165 TPI families additionally use its MAT 50–194 °F,
MAF 4–7 g/s, pulse width 1–4 ms, and LV8 30–60 counts where those fields exist.

The [GM 1986 Firebird 2.8L table](https://charm.li/Pontiac/1986/Firebird%20V6-173%202.8L/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Testing%20and%20Inspection/Scan%20Tool%20Testing%20and%20Procedures/Typical%20Sensor%20%22Scan%22%20Data%20Values/)
provides the adjacent 1985/1986 2.8 MPI family comparison: 825–975 RPM,
IAC 1–50 steps, MAT 50–140 °F, pulse width 0.7–2.0 ms. Both GM tables
assume warm engine, closed throttle, Park/Neutral, closed loop, accessories off.
The 1985 family's exact calibration can differ from this 1986 reference.

For 1991 TBI trucks, the controlled-idle table on printed page 4-45 of the
[GM 1991 fuel/emissions manual](https://www.73-87chevytrucks.com/techinfo/7387CKMans/Fuel_Emissions/X9136_1991_GMC_Light_Duty_Truck_Fuel_and_Emissions_Including_Driveability.pdf)
supplies engine-specific references. Where transmission/GVWR are not selected,
ranges span its listed variants: 2.8L 800 RPM; 4.3L 525–650;
5.0L 500–600; 5.7L 525–600; 7.4L 750–800.
IAC is 5–20 steps for 2.8L, 2–35 for the listed 4.3L variants,
and 5–30 for the V8s. Automatic specifications are in Drive; manual in Neutral.
Some listed engines command open-loop idle normally. These are controlled idle,
not the mechanical minimum-air adjustment.

The published table gives the named 1991 C1500 5.7L / 700R4 selection
525 RPM and IAC 5–30 steps under its stated conditions. The 1227747-family
integration displays contributed comparison ranges of 550–650 RPM and
10–40 steps instead; these are not newly verified factory limits. Its other
references, selection scope and limitations are described in
[the integration notes](C1500-Integration.md).
The named 1992 G2500 selection retains its previously researched references;
see [existing source details and conditions](Nominal-References.txt).
For other profiles that transmit an Idle RPM target, that command is used as
the RPM reference when no researched fixed reference is assigned.

The Holden 1227808 selection receives shared references only: the North American
coolant/IAC assumptions are not applied. No Holden-specific idle setting has
been established. Unscaled BPW counts in 1227170 / 1225550 families have no
millisecond nominal. Calibration identifiers, cumulative counters, unverified
switch voltages, and other unresolved quantities remain blank.

Generic flag references follow each decoder's recovered label, never another
ECU's bit position. They assume stationary warm idle, Park/Neutral, A/C off,
diagnostic mode off. Closed-loop is a comparison state, not mandatory at every
idle. Distributor-reference sampling can show either state and displays both
icons. The G2500's observed 60-second pulse percentage is not extrapolated to
other vehicles. Original G2500 flag conditions remain in the earlier document.
