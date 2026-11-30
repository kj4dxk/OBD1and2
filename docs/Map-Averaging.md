# Recent map observations and IAC settling

Previously every cell used a lifetime arithmetic mean. A sample collected after
an ECM reset was mixed equally with every later sample, however old. There was
no steady-idle settling delay.

## Steady-idle IAC

Require a running engine, zero road speed and the ECM idle indication. Wait at
least five seconds after entering idle, changing P/N or A/C request, a TPS step
over 0.03 V, or an RPM step over 75 RPM between frames. Also require at least
three observations spanning three seconds, with RPM spread no more than 75 RPM
and TPS spread no more than 0.03 V. Unstable operation waits longer. Do not filter
on agreement with the target RPM: that would hide a stable idle-control error.

These are application sampling choices, not GM calibration constants. Review of
the available 69 local log files found a median contiguous frame interval near
1.4 seconds. Episodes that established a three-second/75-RPM stable window often
took about four seconds, with some taking about ten seconds. A fixed short delay
alone cannot prove the engine has settled. Timing is limited by sampled frames.

The return-to-idle map intentionally describes the transient after throttle
release. Do not discard its early time bins. Each throttle-release event starts
fresh per-cell statistics while retaining previous values in cells it does not
visit. Steady-idle statistics similarly start fresh on a new idle/load episode.
The closed-TPS baseline and event timer reset on engine stop, reconnect or gaps
over four seconds as before.

## Recent finite exponential average

All mean maps (IAC, TPS, O2, INT and BLM) use a shared finite exponential window.
For the newest accepted sample time t, retain observations in that cell with
t - sample_time <= 15 seconds. Weight each by:

    w = 2 ** (-(t - sample_time) / 3)
    mean = sum(w * value) / sum(w)

An observation has half its original weight after three seconds, a quarter
after six seconds and an eighth after nine seconds. Observations older than
15 seconds have exactly zero influence. This is an exponentially weighted
moving window, with a hard cutoff, rather than an infinite-tail recursive EMA.
The time is measured from accepted frame receipt, not wall-clock repaint time.

A per-cell gap over ten seconds starts a new visit. The first new sample then
replaces the entire previous estimate; old and new visits are not averaged.
Restart and reconnect likewise clear transient averaging windows. When a cell
has no new samples, its last saved result remains unchanged indefinitely.
Existing lifetime-average files remain readable; their cells are held as saved
until new accepted data replaces them. No log is re-imported automatically.

TPS mean/variation keep moving-engine samples, including acceleration: removing
those transients would defeat the variation map. TPS variation uses the weighted
sample standard deviation, denominator sum(w) - sum(w*w)/sum(w); it is gray N/A
when only one sample is available. Cell n is the number of retained observations
in the current window. The Samples map remains a lifetime count, not a decaying
average. Log and MQTT data are unchanged.

New weighted statistics are saved atomically in the existing per-map JSON files.
Transient sample windows are not carried across runs; the saved result stays
visible until its first new accepted update.

Exponential weighting reference:
[NIST: What is Exponential Smoothing?](https://itl.nist.gov/div898/handbook/pmc/section4/pmc43.htm).
The window, half-life and settling choices above are ALDLai design choices.
