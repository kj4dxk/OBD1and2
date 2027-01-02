"""Android adapter. The framing, conversions and log format belong to the desktop core."""
from g2500_aldl.road_test import report, mark, EVENTS
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

from g2500_aldl.c1500 import COMPARISON_REFERENCES, tps_calibration_color
from g2500_aldl.decoder import DecoderConfig, decode_frame
from g2500_aldl.transport import KnownProfileDetector, UARTFrameDecoder
from g2500_aldl.logging_io import format_log_row, log_header
from g2500_aldl.logs import read_winaldl_log


def config(length):
    if length not in (20, 23):
        raise ValueError("Expected 20 or 23 raw fields")
    return DecoderConfig(data_standard={20: "a058", 23: "a179"}[length])


class Diagnostics:
    """One session, replay or restored recording. Never mix PROMs or streams."""
    def __init__(self):
        self.profile = None
        self.seen = {}
        self.first = {}
        self.recent = []
        self.bins = {}
        self.frames = 0

    def observe(self, s):
        key = s.data_standard, s.prom_id
        if self.profile != key:
            self.__init__()
            self.profile = key
        self.frames += 1
        for c in s.trouble_codes:
            if not c.reserved:
                k = (c.register, c.bit)
                self.first.setdefault(k, f'Frame {self.frames}  /  {s.rpm} rpm  /  {s.speed_mph} mph  /  '
                                        f'{s.coolant_f:.1f} F  /  {s.battery_voltage:.1f} V')
                self.seen[k] = self.seen.get(k, 0) + 1
        self.recent.insert(0, [s.rpm, s.speed_mph, round(s.coolant_f, 1), round(s.battery_voltage, 1),
                               round(s.map_kpa, 1), round(s.tps_percent, 1), round(s.oxygen_voltage, 3),
                               s.iac_steps, s.integrator, s.block_learn, s.knock_count, s.oxygen_cross_count,
                               round(s.tps_voltage, 2), round(s.map_voltage, 2), s.idle_rpm, s.switch_voltage])
        del self.recent[4:]
        if s.rpm:
            cell = min(20, s.rpm // 250), min(11, int(s.map_kpa // 10))
            totals = self.bins.setdefault(cell, [0, 0, 0, 0])
            totals[0] += 1
            totals[1] += s.block_learn
            totals[2] += s.integrator
            totals[3] += s.oxygen_voltage

    def fields(self, s):
        active = {(c.register, c.bit) for c in s.trouble_codes}
        dtcs = []
        for reg, definitions in s.definitions[1].items():
            for bit, definition in enumerate(definitions):
                if 'not used' in definition.lower():
                    continue
                number, label = definition.split(None, 1)
                hits = self.seen.get((reg, bit), 0)
                dtcs.append([number, label, f'{reg}.{bit}', (reg, bit) in active, hits, self.first.get((reg, bit), "")])
        dtcs.sort(key=lambda row: (not row[3], not row[4], int(row[0])))
        return dict(dtcs=dtcs, frames=self.frames, recent=self.recent,
                    flags=[[f'{f.register}.{f.bit}', f.label, f.set] for f in s.flags],
                    fields=list(s.raw_fields), octets=list(s.raw),
                    bins=[[r, m, n, round(b/n, 1), round(i/n, 1), round(o/n, 3)]
                          for (r, m), (n, b, i, o) in self.bins.items()])


def display(s, diagnostics=None):
    if diagnostics is None:
        diagnostics = Diagnostics()
        diagnostics.observe(s)
    data = dict(rpm=s.rpm, mph=s.speed_mph, coolant=round(s.coolant_f, 1),
                volts=round(s.battery_voltage, 1), throttle=round(s.tps_percent, 1),
                map=round(s.map_kpa, 1), oxygen=round(s.oxygen_voltage, 3),
                iac=s.iac_steps, int=s.integrator, blm=s.block_learn, knock=s.knock_count,
                cross=s.oxygen_cross_count, loop="Closed" if s.closed_loop else "Open",
                stream=s.data_standard.upper(), prom=f"{s.prom_id:04X}",
                codes=[f"{c.code} {c.label}" for c in s.trouble_codes if not c.reserved],
                raw=s.raw.hex(" ").upper())
    if s.data_standard == "a058":
        refs = COMPARISON_REFERENCES
        data["notes"] = {
            "rpm": "Idle " + refs["RPM"], "coolant": "Idle " + refs["Coolant Temp"],
            "volts": "Idle " + refs["Battery Voltage"], "map": "Idle " + refs["MAP"],
            "iac": "Idle " + refs["IAC"], "throttle": f"{s.tps_voltage:.2f} V",
            "int": f"{(s.integrator - 128) * 100 / 128:+.1f}%",
            "blm": f"{(s.block_learn - 128) * 100 / 128:+.1f}%",
        }
        data["tpsColor"] = tps_calibration_color(s.tps_percent, s.tps_voltage)
    data.update(diagnostics.fields(s))
    return data


def sample(length):
    # Synthetic bench examples only. No transport or logging side effects.
    data = bytearray([196, 36, 245, 18, 36, 0, 66, 22, 28, 130, 180, 0,
                      0, 0, 194, 141, 144, 3, 124, 96, 139, 42, 1])
    data[11] = 1
    data[12] = 64 if length == 20 else 0
    return json.dumps(display(decode_frame(bytes(data[:length]), config(length))))


def log_config(path):
    metadata=Path(path).with_suffix('.meta.toml')
    if metadata.is_file():
        import tomllib
        with metadata.open('rb') as stream:return DecoderConfig(**tomllib.load(stream)['decoder'])
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        size = sum(c.startswith("RAW:") for c in next(csv.reader(f, delimiter="\t"), []))
    return config(size)


def rows(path):
    return read_winaldl_log(path, log_config(path))


def idle_outliers(samples):
    """Learn the local warm-idle cluster with a bounded 5-nearest-neighbor model."""
    from statistics import median
    if len(samples) < 24:
        return "Idle pattern check needs at least 24 warm idle frames."
    # Robust scaling with minimum steps so quantization does not dominate.
    columns = list(zip(*(values for _, values in samples)))
    centers = [median(col) for col in columns]
    scales = [max(floor, 1.4826 * median(abs(x - mid) for x in col))
              for col, mid, floor in zip(columns, centers, (50, 3, 5, .3))]
    points = [[(x - mid) / scale for x, mid, scale in zip(values, centers, scales)]
              for _, values in samples]
    scores = []
    for a, b, c, d in points:
        distances = sorted((a-x)**2 + (b-y)**2 + (c-z)**2 + (d-v)**2 for x,y,z,v in points)
        scores.append(distances[5] ** .5)  # index zero includes the point itself
    typical = median(scores)
    threshold = max(4, typical + 4 * 1.4826 * median(abs(x - typical) for x in scores))
    unusual = [i for i, score in enumerate(scores) if score > threshold]
    if not unusual:
        return f"No isolated patterns among {len(samples)} warm idle frames. This does not rule out faults."
    idx = max(unusual, key=scores.__getitem__)
    t, values = samples[idx]
    return (f"{len(unusual)} unusual frames in the last {len(samples)} warm idle samples. "
            f"Most isolated at {t:.1f} s: {values[0]} rpm, MAP {values[1]:.1f} kPa, "
            f"IAC {values[2]} steps, {values[3]:.1f} V. Check for load changes before inferring a fault.")


def advisor(path):
    """Analyze a private ALDL log. Only decoded, allowlisted fields enter the query."""
    import zipfile, tempfile
    if zipfile.is_zipfile(path):
        from g2500_aldl.log_bundle import unpack_bundle
        with tempfile.TemporaryDirectory() as folder:
            return advisor(str(unpack_bundle(path, folder)))
    from collections import deque
    from types import SimpleNamespace
    from g2500_aldl.c1500_advisor import analyze_log_locally
    cfg = log_config(path)
    pickup = cfg.data_standard == "a058"
    vehicle = "1991 GMC C1500 A058" if pickup else "1992 GMC G2500 A179"
    codes, idle = set(), deque(maxlen=256)
    prom = None
    count = 0
    running = closed = 0
    for row in read_winaldl_log(path, cfg):
        s = row.snapshot
        if prom is not None and prom != s.prom_id:
            raise ValueError("Select a log with a single PROM.")
        prom = s.prom_id
        count += 1
        codes.update(int(c.code) for c in s.trouble_codes if not c.reserved and c.code != 12)
        if s.rpm >= 400:
            running += 1
            closed += int(s.closed_loop)
            if s.rpm <= 1200 and not s.speed_mph and s.coolant_f >= 175 and s.tps_percent <= 2:
                idle.append((row.time_seconds, (s.rpm, s.map_kpa, s.iac_steps, s.battery_voltage)))
    if not count:
        raise ValueError("No complete frames.")
    summary = (f"{vehicle}, 5.7L TBI, {count} frames. Closed loop in {closed}/{running} running frames. "
               f"DTCs excluding 12: {', '.join(map(str,sorted(codes))) or 'none'}. "
               f"Last frame: {s.rpm} rpm, {s.speed_mph} mph, coolant {s.coolant_f:.1f} F, "
               f"MAP {s.map_kpa:.1f} kPa, TPS {s.tps_percent:.1f}%, {s.battery_voltage:.1f} V, "
               f"O2 {s.oxygen_voltage:.3f} V, BLM {s.block_learn}, INT {s.integrator} (128 neutral).")
    if idle:
        means = [sum(v)/len(v) for v in zip(*(values for _, values in idle))]
        summary += (f" Last {len(idle)} warm idle averages: {means[0]:.0f} rpm, MAP {means[1]:.1f} kPa, "
                    f"IAC {means[2]:.1f} steps, {means[3]:.1f} V.")
    pattern = idle_outliers(idle)
    report_text = summary
    if pickup:
        settings = SimpleNamespace(decoder=cfg, vehicle=dict(year=1991, make="GMC", model="C1500", engine="5.7L TBI"))
        report_text = analyze_log_locally(path, settings)
    prompt = ("Review this GM ALDL summary. Separate observations from possible causes, "
              "prioritize diagnostic checks and state missing measurements. Do not infer misfires "
              "from slow sampling or treat IAC steps as actual position. " + summary + " " + pattern)
    return json.dumps(dict(report=report_text + "\n\nOffline idle pattern check (5 nearest neighbors)\n" + pattern,
                           prompt=prompt))



class Replay:
    """Stream one row at a time, with bounded waits on old recording gaps."""
    def __init__(self, path):
        import zipfile, tempfile
        self.bundle_temp=None
        if zipfile.is_zipfile(path):
            from g2500_aldl.log_bundle import unpack_bundle
            self.bundle_temp=tempfile.TemporaryDirectory()
            path=unpack_bundle(path,self.bundle_temp.name)
        self.diagnostics = Diagnostics()
        # Document providers may give the cached copy a .txt name.
        with Path(path).open('rb') as probe:
            prefix=probe.read(256).lstrip(b'\xef\xbb\xbf \r\n\t')
        self.obd = str(path).endswith('.jsonl') or prefix.startswith(b'{')
        self.rows = Path(path).open(encoding='utf8') if self.obd else rows(path)
        self.last = None
        self.event_pids = {}
        self.event_dtcs = []
        self.event_ecus = []
        self.event_start = None

    def advance(self):
        while True:
            row = next(self.rows, None)
            if row is None:return ""
            if self.obd:
                try:data=json.loads(row)
                except (ValueError,UnicodeError):continue
                if not isinstance(data,dict):continue
                if 'stream' not in data:  # Desktop OBD1and2 event JSONL
                    kind = data.get('type')
                    if kind == 'snapshot' and isinstance(data.get('frame'), dict):
                        frame = data['frame'];seconds = frame.get('elapsed',0)
                        frame['delay'] = 0 if self.last is None else int(1000*min(5,max(.05,seconds-self.last)))
                        self.last = seconds
                        return json.dumps(frame)
                    if kind == 'pid':
                        self.event_pids[(data.get('ecu','ECU'), data.get('pid',0))] = data
                    elif kind == 'dtc':
                        self.event_dtcs = [[code, data.get('category',''), data.get('ecu','ECU'), True, 1]
                                           for code in data.get('codes', [])]
                    elif kind == 'support':
                        ecu = data.get('ecu')
                        if ecu and ecu not in self.event_ecus:self.event_ecus.append(ecu)
                    else:continue
                    try: seconds = datetime.fromisoformat(data.get('time','').replace('Z','+00:00')).timestamp()
                    except (ValueError, AttributeError): seconds = 0 if self.last is None else self.last + .1
                    if self.event_start is None:self.event_start=seconds
                    frame = dict(utc=data.get('time',''), stream='OBD-II', elapsed=seconds,
                        pids=[[r.get('ecu','ECU'),f"{r.get('pid',0):02X}",r.get('name',''),str(r.get('value','')),r.get('unit',''),r.get('raw_hex','')]
                              for r in self.event_pids.values()], dtcs=self.event_dtcs,
                        codes=[c[0]+' '+c[1] for c in self.event_dtcs], unread=[], flags=[],
                        ecus=[[e,0,''] for e in self.event_ecus], raw='Desktop OBD-II recording',
                        log=Path(self.rows.name).name)
                    frame['delay'] = 0 if self.last is None else int(1000*min(5,max(.05,seconds-self.last)))
                    frame['elapsed'] = max(0,seconds-self.event_start)
                    self.last = seconds
                    return json.dumps(frame)
                seconds = data.get("elapsed",0)
                data["delay"] = 0 if self.last is None else int(1000*min(5,max(.05,seconds-self.last)))
                self.last = seconds
                return json.dumps(data)
            else:break
        seconds = row.time_seconds
        wait = 0 if self.last is None else min(5, max(.05, seconds - self.last))
        self.last = seconds
        self.diagnostics.observe(row.snapshot)
        return json.dumps(dict(display(row.snapshot, self.diagnostics), delay=int(wait * 1000), elapsed=seconds))

    def close(self):
        self.rows.close()
        if self.bundle_temp:self.bundle_temp.cleanup()


def export_aldl(source,destination):
    from g2500_aldl.log_bundle import export_bundle
    export_bundle(source,destination)


def restore(path):
    last = None
    diagnostics = Diagnostics()
    for row in rows(path):
        last = row.snapshot
        diagnostics.observe(last)
    if last is None:
        raise ValueError("No log rows")
    return json.dumps(display(last, diagnostics))


def previous(folder):
    folder = Path(folder)
    candidates = [p for pattern in ('*_LOG.txt', '*_OBD2.jsonl', 'startup-history.txt')
                  for p in folder.glob(pattern) if p.is_file()]
    for path in sorted(candidates, key=lambda p:p.stat().st_mtime_ns, reverse=True):
        try:
            if path.suffix == '.jsonl':
                with path.open('rb') as f:
                    f.seek(max(0, path.stat().st_size - 524288))
                    for line in reversed(f.readlines()):
                        try:
                            frame = json.loads(line)
                        except (ValueError, UnicodeError):
                            continue
                        if isinstance(frame, dict) and frame.get('stream') == 'OBD-II' and 'pids' in frame:
                            return json.dumps(frame)
            else:
                frame = json.loads(restore(path))
                frame['log'] = path.name
                return json.dumps(frame)
        except (ValueError, OSError, csv.Error, OverflowError):
            continue
    return ""


def startup(folder):
    saved = previous(folder)
    if saved:
        return saved
    # Same four synthetic A179 warm-idle frames as the Waveshare dashboard.
    # Keep these separate from the fault-injection samples and live recordings.
    history = Diagnostics()
    for j in (3, 2, 1, 0):
        raw = bytes([196 - 4*(j==2), 36, 245, 18+j, 36+j, 0, 66+j, 22-j%2,
                     28, 130+j, 41+j if j%2 else 178+j, 0, 0, 0,
                     130 if j%2 else 194, 141-j%2, 144, 3, 124, 96-4*j, 139, 42, 1])
        sample_frame = decode_frame(raw, config(23))
        history.observe(sample_frame)
    return json.dumps(dict(display(sample_frame, history), example=True, log='Built-in G2500 example'))


def install_history(folder, path):
    """Validate the whole file before replacing the private startup copy."""
    import os
    from shutil import copyfile
    frame = json.loads(restore(path))
    destination = Path(folder) / 'startup-history.txt'
    pending = destination.with_suffix('.tmp')
    try:
        copyfile(path, pending)
        os.replace(pending, destination)
    finally:
        pending.unlink(missing_ok=True)
    return json.dumps(dict(frame, log=destination.name))


class Session:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.path = self.key = self.last = None
        self.count = self.bad = self.total = 0
        self.reset()

    def reset(self):
        self.diagnostics = Diagnostics()
        self.frames = UARTFrameDecoder(frame_length=None)
        self.detector = KnownProfileDetector()
        self.last = self.key = self.path = None

    def record(self, s, now):
        key = (s.data_standard, s.prom_id)
        if self.key != key:
            base = datetime.now()
            for offset in range(100):
                stamp = (base + timedelta(seconds=offset)).strftime("%Y%m%d_%H%M%S")
                path = self.folder / (stamp + "_LOG.txt")
                try:
                    with path.open("xb") as f:
                        f.write(log_header(config(len(s.raw))))
                except FileExistsError:
                    continue
                self.path, self.key, self.start = path, key, now
                break
            else:
                raise OSError("No available log filename")
        with self.path.open("ab") as f:
            f.write(format_log_row(s, now - self.start))

    def feed(self, chunk, now):
        if self.last is not None and now - self.last > 5:
            self.reset()
        data = bytes(v & 255 for v in chunk)
        self.total += len(data)
        result = {}
        for event in self.frames.feed(data):
            if not event.valid or event.received_length not in (20, 23):
                self.bad += 1
            for raw, stamp in self.detector.feed(event, now):
                s = decode_frame(raw, config(len(raw)))
                self.count += 1
                interval = stamp - self.last if self.last is not None else 0
                self.last = stamp
                self.diagnostics.observe(s)
                result = display(s, self.diagnostics)
                try:
                    self.record(s, stamp)
                    result["log"] = self.path.name
                    result["seconds"] = stamp - self.start
                except OSError:
                    result["log"] = "Write failed"
                result["hz"] = round(1 / interval, 2) if interval > 0 else 0
        result.update(count=self.count, bad=self.bad, samples=self.total,
                      verifying=len(self.detector.pending))
        return json.dumps(result)
