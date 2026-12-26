"""Vehicle-scoped log advisor and estimated disturbance detector.

Adapted from Michael Donini's ai_advisor.py; see docs/C1500-Integration.md.
The slow ALDL stream cannot confirm individual combustion misfires or causes.
"""
from collections import deque
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
import statistics
import urllib.error
import urllib.request

from .c1500 import supports_vehicle, measurements
from .logs import read_winaldl_log


class MisfireDetector:
    """Count RPM/MAP disturbances at steady TPS; these are estimated events."""
    def __init__(self, window=8):
        self.rpm_window = deque(maxlen=window)
        self.map_window = deque(maxlen=window)
        self.reset()

    def reset(self):
        self.rpm_window.clear()
        self.map_window.clear()
        self.prev_tps = self.previous_time = None
        self.count = 0
        self.active = False

    def update(self, rpm, map_kpa, tps_pct, o2_volts=None, received=None):
        values = (rpm, map_kpa, tps_pct)
        valid = all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)
        gap = (received is not None and self.previous_time is not None
               and not 0 < received - self.previous_time <= 4)
        self.previous_time = received
        if gap or not valid or rpm < 400:
            self.rpm_window.clear()
            self.map_window.clear()
            self.prev_tps = None
            self.active = False
            return False, self.count
        steady = self.prev_tps is not None and abs(tps_pct - self.prev_tps) <= 1.5
        self.prev_tps = tps_pct
        missed = False
        if steady and len(self.rpm_window) >= 4:
            drop = statistics.median(self.rpm_window) - rpm
            rise = map_kpa - statistics.median(self.map_window)
            if tps_pct <= 2:
                missed = drop >= 45 and rise >= 2.5
                if isinstance(o2_volts, (int, float)) and math.isfinite(o2_volts):
                    missed |= drop >= 35 and rise >= 2 and o2_volts < .20
            else:
                missed = drop >= 65 and rise >= 3.5
        if missed and not self.active:
            self.count += 1
        self.active = bool(missed)
        if not missed:
            self.rpm_window.append(rpm)
            self.map_window.append(map_kpa)
        return self.active, self.count


def require_vehicle(settings):
    if not supports_vehicle(settings.decoder, settings.vehicle):
        raise ValueError('This advisor requires the 1227747 ECM family (including A058 and Manual family 0).')


@dataclass
class LogSummary:
    file_name: str
    total_rows: int = 0
    running_rows: int = 0
    closed_loop_rows: int = 0
    warm_idle: list = field(default_factory=list)
    trim_rows: list = field(default_factory=list)
    dtcs: set = field(default_factory=set)
    knock_changes: int = 0
    misfire_events: int = 0
    peak_coolant: float | None = None
    warning: str = ''

    @property
    def closed_loop_pct(self):
        return 100 * self.closed_loop_rows / self.running_rows if self.running_rows else None


def parse_winaldl_log(log_path, settings):
    """Use the shared RAW-byte decoder, not labels, units or guessed trim units."""
    require_vehicle(settings)
    path = Path(log_path)
    metadata = path.with_suffix('.meta.toml')
    selected = settings.decoder
    if metadata.exists():
        from .configuration import read_toml
        from .decoder import DecoderConfig
        selected = DecoderConfig(**read_toml(metadata)['decoder'])
        if not supports_vehicle(selected):
            raise ValueError('The recording uses a different ECM family.')
    data = LogSummary(path.name)
    detector = MisfireDetector()
    previous_time = previous_knock = None
    previous_count = 0
    try:
        for row in read_winaldl_log(path, selected):
            snapshot, t = row.snapshot, row.time_seconds
            s = measurements(snapshot)
            if previous_time is not None and t <= previous_time:
                detector.reset()
                previous_knock = None
                previous_count = 0
            gap = previous_time is not None and not 0 < t - previous_time <= 4
            data.total_rows += 1
            active, count = detector.update(s.rpm, s.map_kpa, s.tps_percent, s.oxygen_voltage, t)
            # Preserve totals across a time reset in concatenated legacy captures.
            data.misfire_events += max(0, count - previous_count)
            previous_count = count
            if s.rpm >= 400:
                data.running_rows += 1
                closed = bool(snapshot.raw_fields['MWAF1'] & 0x80)
                data.closed_loop_rows += int(closed)
                data.peak_coolant = max(data.peak_coolant or s.coolant_f, s.coolant_f)
                if previous_knock is not None and not gap:
                    data.knock_changes += (s.knock_count - previous_knock) & 0xff
                previous_knock = s.knock_count
                if s.rpm <= 1200 and s.speed_mph == 0 and s.coolant_f >= 175 and s.tps_percent <= 2:
                    data.warm_idle.append(s)
                    if closed:
                        data.trim_rows.append(s)
            else:
                previous_knock = None
            for fault in snapshot.trouble_codes:
                if fault.code != 12 and not fault.reserved:
                    data.dtcs.add(f'{fault.code}: {fault.label}')
            previous_time = t
    except (OSError, ValueError, UnicodeError):
        if not data.total_rows:
            raise
        data.warning = 'Incomplete/unreadable tail; only complete decoded rows were analyzed.'
    if not data.total_rows:
        raise ValueError('No complete recorded data rows yet.')
    return data


def analyze_log_locally(log_path, settings):
    from .c1500 import COMPARISON_REFERENCES
    from .fuel_trim import correction_percent
    data = parse_winaldl_log(log_path, settings)
    vehicle = settings.vehicle
    lines = [f"{vehicle.get('year', '')} {vehicle.get('make', '')} {vehicle.get('model', '')} · {vehicle.get('engine', '')}",
             'ECM family: 1227747 / 1228062',
             f'LOG: {data.file_name} · {data.total_rows} complete frames',
             'Comparison references contributed for this truck; not verified factory limits.',
             'Warm idle: stationary, TPS ≤2%, coolant ≥175°F, 400–1200 RPM.', '']
    if data.warning:
        lines += [data.warning, '']
    loop = f'{data.closed_loop_pct:.1f}%' if data.closed_loop_pct is not None else 'N/A (no running samples)'
    lines += [f'Closed-loop oxygen feedback: {loop} of running frames (MWAF1 b7).',
              f'Estimated stumble events: {data.misfire_events}. RPM/MAP heuristic; not confirmed misfires.',
              f'Knock counter increments: {data.knock_changes}. Counter activity alone does not prove detonation.',
              'Codes seen: ' + (', '.join(sorted(data.dtcs)) or 'none other than engine-not-running indication.'), '']
    if len(data.warm_idle) < 5:
        lines.append('Insufficient warm-idle data for idle/IAC/charging comparisons; driving averages are not substituted.')
    else:
        lines.append(f'WARM-IDLE COMPARISONS ({len(data.warm_idle)} frames)')
        for name, attr, unit in [('RPM', 'rpm', 'RPM'), ('IAC', 'iac_steps', 'steps'),
                                 ('MAP', 'map_kpa', 'kPa'), ('Coolant Temp', 'coolant_f', '°F'),
                                 ('Battery Voltage', 'battery_voltage', 'V')]:
            mean = statistics.mean(getattr(s, attr) for s in data.warm_idle)
            lines.append(f'{name}: {mean:.1f} {unit} average; comparison {COMPARISON_REFERENCES[name]}.')
    if len(data.trim_rows) >= 5:
        blm = statistics.mean(correction_percent(s.block_learn) for s in data.trim_rows)
        integrator = statistics.mean(correction_percent(s.integrator) for s in data.trim_rows)
        lines += ['', f'Closed-loop warm-idle BLM: {blm:+.1f}%; INT: {integrator:+.1f}% (0% = 128 counts).']
        for name, value in [('BLM', blm), ('INT', integrator)]:
            meaning = 'subtracting fuel' if value < -8 else 'adding fuel' if value > 8 else 'within the contributor’s ±8% comparison window'
            lines.append(f'{name}: {meaning}.')
    else:
        lines.append('Insufficient closed-loop warm-idle samples for fuel-trim comparisons.')
    lines += ['', 'A disturbance may reflect load, ignition, fuel, airflow or sampling. This report does not determine its cause.',
              'IAC is a commanded step count, not feedback confirming pintle movement.',
              'Check measured fuel pressure and vehicle-specific service information before mechanical adjustments.']
    return '\n'.join(lines)


def build_ai_prompt(log_path, settings):
    return ('Review this GM TBI telemetry summary. Separate observations, hypotheses and missing measurements. '
            'The disturbance counter is a slow-sampled heuristic, not a confirmed misfire. '
            'The comparison ranges are contributed references, not verified factory specifications. '
            'Do not claim measured fuel pressure, actual IAC position, spark advance or root cause from unavailable data. '
            'Give prioritized diagnostic checks and explain uncertainty.\n\n'
            + analyze_log_locally(log_path, settings))


def query_gemini_api(prompt_text, api_key, model='gemini-2.5-flash'):
    key = str(api_key).strip().strip('"').strip("'")
    if not key:
        raise ValueError('No Gemini API key configured.')
    if not model or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._' for c in model):
        raise ValueError('Invalid Gemini model name.')
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    payload = json.dumps({'contents': [{'parts': [{'text': prompt_text}]}],
                          'generationConfig': {'temperature': .3}}).encode('utf-8')
    request = urllib.request.Request(url, data=payload,
        headers={'Content-Type': 'application/json', 'x-goog-api-key': key}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            body = json.loads(response.read().decode('utf-8'))
        parts = body['candidates'][0]['content']['parts']
        text = '\n'.join(part['text'] for part in parts if 'text' in part)
        if not text:
            raise ValueError('Gemini returned no text.')
        return text
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'Gemini API HTTP {exc.code}. Check the configured key and model.') from None
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as exc:
        raise RuntimeError(f'Gemini request failed: {type(exc).__name__}.') from None
