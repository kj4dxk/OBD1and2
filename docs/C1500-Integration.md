# 1227747-family additions from the 1991 C1500 application

Adapted from [michaeldonini/aldl, commit 9c9ddb8](https://github.com/michaeldonini/aldl/commit/9c9ddb8026d3ca011bf5df1fb5b0c1a5854ba366).
Credit: Michael Donini, additions to the original ALDLai implementation.
The integration retains upstream attribution and existing licensing; it does
not claim additional rights over another contributor's work.

## Follow-up comparison

Michael Donini's replacement repository starts at [d5b6b73](https://github.com/michaeldonini/aldl/commit/d5b6b7344) and may require access. The earlier commit above identifies the original integration. The replacement has matching A058 conversions and serial framing.

The Windows Advisor now shows the configured COM selection, log directory access and the latest recording's profile metadata. It refreshes when opened and before analysis. A configured port does not confirm a live connection. Existing family checks still reject incompatible recordings. Device details stay out of generated prompts.

## Road tests for published A058

Based on Michael Donini's ALDL 0.4 work. On Windows select A058 and open AI Advisor. On Android open Source and choose 1991 C1500. The tools run locally. They leave the WinALDL rows intact.

- Mark event records the time of the latest live sample. Keep the matching .marks.jsonl beside the log. Android exports these files separately.
- Road report shows the PROM, estimated fuel cells, O2 activity, loop changes, events and five frames before each of the last five running-to-zero transitions. Key-off also counts. Gaps over four seconds break continuity.
- Set baseline saves the chosen recording as A058-baseline.json in its folder. Choose a known-good run. Compare logs selects the current log first and the reference second. Differences are current minus reference. Different PROMs suppress cell comparisons.
- Closed-loop O2 statistics require at least 400 rpm. Percentages count samples below 0.20 V or above 0.80 V. Crossings use the wrapping ECM counter over continuous intervals. These are clues, not sensor fault determinations.
- Estimated BLM cells average closed-loop counts from 450 rpm. MAP rows split at 40, 60 and 80 kPa. RPM columns split at 700, 1200 and 2000. A star marks changes of six counts or more. Compare similar operating conditions. Empty cells stay blank.

Windows can open A058 logs from Android and the S3 card. Keep the original sidecar filenames. Android analyzes its own recorded logs. The S3 live page keeps session statistics in RAM and saves event marks to SD.

## Selection and isolation

At the owner's request these additions are enabled by the **ECM family**, not
by a vehicle name, VIN, frame length alone, or engine size. They apply to:

- Published A058 / 1227747, including the named 1991 GMC C1500 2WD pickup,
  Chevrolet 350 (5.7L) TBI, 700R4 automatic application.
- Explicit WinALDL 1227747 compatibility mode.
- WinALDL family 0, shown as **1227747, 1228062**, including Manual and Not listed.
  The existing chooser lists those ECMs together; this does not establish that
  every calibration or engine in that family is identical to the C1500.

The selected decoder and its conversions remain in use. A179 / 16146299 /
16144288, the 1992 G2500, other legacy families and OBD-II retain their existing
display rows, nominal references, transport and logging behavior. A committed
baseline fixture checks the unaffected families' rows, displayed values,
references and raw log rows. No ECU writing or tuning command was added.

## Display and advisor

The enabled family gets an **AI Advisor** sidebar page, TPS voltage beside its
latest percentage, contributor TPS comparison colors, and an estimated stumble
counter. The counter follows the source's median-window RPM-drop/MAP-rise
heuristic at steady throttle, with optional lean-O2 evidence. Gaps longer than
four seconds and nonrunning samples clear its window. It is not a measured
combustion-misfire counter, does not identify cylinders, and cannot distinguish
all ordinary load changes from a fault. Restart resets the count; reception
gaps clear its comparison window. The UI and log share the live counter.

Local analysis reuses the selected RAW-byte decoder. Closed-loop percentage
uses MWAF1 b7 and excludes nonrunning samples. Warm-idle comparisons require
at least five stationary samples at 400–1200 RPM, TPS at most 2%, coolant at
least 175°F. Driving averages are not substituted. Fuel corrections come from
raw INT/BLM counts with 128 = 0%; knock differences handle byte wrap and gaps.
Trouble codes retain the selected decoder's meanings.

The **Ask Gemini** button sends the generated summary to Google's Gemini API;
neither opening the page nor local analysis sends it. The optional `[ai]`
section of the existing ALDL config supports `gemini_api_key` and
`gemini_model` (default `gemini-2.5-flash`). `GEMINI_API_KEY` is also accepted.
No credentials are bundled or committed. Parsing and network work run away
from Tk and acquisition. Copy AI Prompt works without credentials.

## Contributed nominal references

These are the source contributor's warm-idle comparison ranges, **not newly
verified GM factory limits**: RPM 550–650, IAC 10–40 steps, coolant 195–215°F,
MAP 28–42 kPa and battery 13.5–14.5 V. They replace nominal presentation only
for the enabled ECM family. MAP here is an idle comparison, unlike the other
families' existing engine-off atmosphere reference. Consult the selected
vehicle's calibration, transmission/gear and service conditions before using
the ranges to assess a different 1227747/1228062 application.

The published 1991 truck controlled-idle references in
[Nominals-Per-Profile.md](Nominals-Per-Profile.md) remain documented separately;
the contributed range is not presented as a replacement factory specification.

## Logging, existing database and forwarding

New enabled-family logs go under
`OBD1and2-ALDL/1227747/logs` beside the EXE. Old logs are not moved or edited.
The WinALDL RAW/SENSOR/flag columns retain their meanings. Two extra columns,
`DERIVED:TPS_V` and `DERIVED:MISFIRE_CNT`, preserve the source's derived-column
names; the latter means the estimated disturbance count described above.

Files start on the first valid frame. A transition from zero RPM back to
positive RPM after a running period begins a new file and resets elapsed time
and the derived counter. All intervening zero-RPM frames remain in the preceding
recording. RPM zero alone is not labeled a key-off or a confirmed stall. The
writer drains the old session before changing anchors; queued rows cannot be
reassigned to a newer session. Shutdown retains flush/retry/recovery behavior.

Startup history, saved gauge extrema, the annotated database and store-and-forward
include the new folder. Existing other-family destinations are unchanged.

The separate `c1500_tuning` module retains the advisory 4×4 BLM display bins,
O2 crossing-rate tracker and the ideal pressure relationship
`P_new = P_measured × (BLM / 128)^2`. It does not connect to an ECU or control
hardware. The bins are not verified PROM cell boundaries, and the pressure
relationship is not a diagnosis or an instruction to adjust a regulator.
Unlike the source's assumed 13 PSI, it requires a caller-supplied measured
pressure. No tuning controls are exposed in the interface.

The existing Intake maps in that repository were inherited unchanged from
ALDLai; this integration does not introduce the G2500-only intake model into
other vehicles.
