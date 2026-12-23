"""Session-only observations of the normal GM 160 bit/s data stream."""
from bisect import bisect_right
from collections import deque
from dataclasses import dataclass
import math
from threading import Lock


WORD = 9 / 160
LENGTH = {'a058': 20, 'a179': 23}
ASDU = ('a058', 0x24F5)
RPM_EDGES = (750, 1800, 2600)
LOAD_EDGES = (20, 128, 192)
REF_WIDTH = 500
WINDOW = 30


def field_times(received, size):
    """Nominal word starts on a monotonic clock, anchored to NEXT sync end."""
    return tuple(received - (size + 1 - i) * WORD for i in range(size))


def band(value, edges, previous=None, margin=0):
    if previous is not None:
        lower = previous == 0 or value >= edges[previous-1] - margin
        upper = previous == len(edges) or value <= edges[previous] + margin
        if lower and upper:
            return previous
    return bisect_right(edges, value)


def fuel_cell(key, rpm, pressure, adc, previous=None):
    if key == ASDU:
        # $42 E593, FC1C. ALDL gives raw MAP, the internal filtered value
        # isn't exposed. Approximate it only for steady observations.
        load = min(255, (max(0, adc - 26) * 302 + 128) >> 8)
        row, col = previous or (None, None)
        return (band(load, LOAD_EDGES, row, 8), band(rpm, RPM_EDGES, col, 75))
    # Descriptive bins only. A179 has no verified cell thresholds here.
    return bisect_right((30, 50, 75), pressure), bisect_right((1000, 1800, 2600), rpm)


@dataclass(frozen=True)
class Frame:
    key: tuple
    received: float
    times: tuple
    raw: bytes
    rpm: int
    pressure: float
    cell: tuple


class StreamAnalysis:
    def __init__(self):
        self.lock = Lock()
        self.refs = deque(maxlen=WINDOW)
        self.reset()

    def reset(self):
        with self.lock:
            self._clear()

    def _clear(self):
        self.last = self.rate = self.updated = None
        self.refs.clear()
        self.cells = {}
        self.ref_counts = {}

    def observe(self, snapshot, received):
        raw = getattr(snapshot, 'raw', ())
        key = (snapshot.data_standard, snapshot.prom_id)
        if LENGTH.get(key[0]) != len(raw) or not math.isfinite(received):
            self.reset()
            return
        times = field_times(received, len(raw))
        with self.lock:
            old = self.last
            period = (len(raw)+1)*WORD
            if (not old or old.key != key or not old.rpm or not snapshot.rpm or
                    not 0.5*period <= received-old.received <= 1.6*period):
                if not old or old.key != key:
                    self._clear()
                self.rate = None
                self.refs.clear()
                old = None
            cell = fuel_cell(key, snapshot.rpm, snapshot.map_kpa, raw[6],
                             old.cell if old else None)
            self.last = Frame(key, received, times, bytes(raw), snapshot.rpm,
                              snapshot.map_kpa, cell)
            self.updated = None
            if not snapshot.rpm:
                return
            band_id = snapshot.rpm // REF_WIDTH
            asserted = bool(raw[0] & 4)
            self.refs.append((band_id, asserted))
            high, total = self.ref_counts.get(band_id, (0, 0))
            self.ref_counts[band_id] = high + asserted, total + 1
            if old:
                elapsed = times[19] - old.times[19]
                self.rate = ((raw[19] - old.raw[19]) & 255) / elapsed
                # Word 19 is later than MAP and RPM. Wait for the next
                # frame to bracket the previous BLM with two observations.
                if (old.cell == cell and old.times[18] < times[6]
                        and abs(old.rpm-snapshot.rpm) <= 75
                        and abs(old.pressure-snapshot.map_kpa) <= 3
                        and old.raw[14] & raw[14] & 0x80):
                    total, count = self.cells.get(cell, (0, 0))
                    self.cells[cell] = total + old.raw[18], count + 1
                    self.updated = cell

    def read(self):
        with self.lock:
            return (self.last, self.rate, tuple(self.refs), self.cells.copy(),
                    self.updated, self.ref_counts.copy())
