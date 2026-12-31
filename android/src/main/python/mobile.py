"""Android adapter. The framing, conversions and log format belong to the desktop core."""
from g2500_aldl.road_test import report, mark, EVENTS
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

from g2500_aldl.c1500 import COMPARISON_REFERENCES, tps_calibration_color
from g2500_aldl.decoder import DecoderConfig, decode_frame
from g2500_aldl.transport import KnownProfileDetector, UARTFrameDecoder
from g2500_aldl.logging_io import format_log_row, log_header, most_recent_log
from g2500_aldl.logs import read_winaldl_log


def config(length):
    if length not in (20, 23):
        raise ValueError("Expected 20 or 23 raw fields")
    return DecoderConfig(data_standard={20: "a058", 23: "a179"}[length])


def display(s):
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
    return data


def sample(length):
    # Synthetic bench examples only. No transport or logging side effects.
    data = bytearray([196, 36, 245, 18, 36, 0, 66, 22, 28, 130, 180, 0,
                      0, 0, 194, 141, 144, 3, 124, 96, 139, 42, 1])
    return json.dumps(display(decode_frame(bytes(data[:length]), config(length))))


def rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        size = sum(c.startswith("RAW:") for c in next(csv.reader(f, delimiter="\t"), []))
    return read_winaldl_log(path, config(size))


class Replay:
    """Stream one row at a time, with bounded waits on old recording gaps."""
    def __init__(self, path):
        self.rows = rows(path)
        self.last = None

    def advance(self):
        row = next(self.rows, None)
        if row is None:
            return ""
        seconds = row.time_seconds
        wait = 0 if self.last is None else min(5, max(.05, seconds - self.last))
        self.last = seconds
        return json.dumps(dict(display(row.snapshot), delay=int(wait * 1000), elapsed=seconds))

    def close(self):
        self.rows.close()


def restore(path):
    last = None
    for row in rows(path):
        last = row.snapshot
    if last is None:
        raise ValueError("No log rows")
    return json.dumps(display(last))


def previous(folder):
    path = most_recent_log(folder)
    return restore(path) if path else ""


class Session:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.path = self.key = self.last = None
        self.count = self.bad = self.total = 0
        self.reset()

    def reset(self):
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
                result = display(s)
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
