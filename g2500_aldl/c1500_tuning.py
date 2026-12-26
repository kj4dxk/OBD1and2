"""C1500 advisory helpers adapted from michaeldonini/aldl/blm_tuner.py.

Display bins are not verified addresses/cell boundaries of the installed PROM.
These helpers do not send commands, tune the ECM or adjust fuel pressure.
"""
import math

RPM_BINS = (700, 1200, 2000)
MAP_BINS = (40, 60, 80)


def blm_cell_index(rpm, map_kpa):
    col = sum(rpm >= boundary for boundary in RPM_BINS)
    row = sum(map_kpa >= boundary for boundary in MAP_BINS)
    return row, col, row * 4 + col


def estimate_pressure_adjustment(avg_blm, current_psi):
    """Ideal injector-flow relationship only; requires a measured pressure."""
    if not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in (avg_blm, current_psi)):
        raise ValueError('Positive raw BLM counts and measured pressure are required.')
    if not 1 <= avg_blm <= 255:
        raise ValueError('BLM must be raw counts, not a correction percentage.')
    return current_psi * (avg_blm / 128) ** 2


class BLMTunerTracker:
    def __init__(self):
        self.reset()

    def reset(self):
        self.cell_sums = [0.] * 16
        self.cell_counts = [0] * 16
        self.o2_history = []

    def update(self, t_sec, rpm, map_kpa, blm, o2_cnt, closed_loop):
        _, _, cell = blm_cell_index(rpm, map_kpa)
        if closed_loop and rpm >= 450:
            self.cell_sums[cell] += blm
            self.cell_counts[cell] += 1
        if self.o2_history and not 0 < t_sec - self.o2_history[-1][0] <= 4:
            self.o2_history.clear()
        if rpm < 400:
            self.o2_history.clear()
        else:
            self.o2_history.append((t_sec, int(o2_cnt)))
        while len(self.o2_history) > 1 and self.o2_history[0][0] < t_sec - 10:
            self.o2_history.pop(0)
        rate = None
        if len(self.o2_history) >= 2:
            elapsed = self.o2_history[-1][0] - self.o2_history[0][0]
            delta = sum((b[1] - a[1]) & 0xff for a, b in zip(self.o2_history, self.o2_history[1:]))
            rate = delta * 10 / elapsed
        return dict(active_cell=cell,
                    grid=[total / n if n else None for total, n in zip(self.cell_sums, self.cell_counts)],
                    counts=list(self.cell_counts), o2_crosses_per_10s=rate)
