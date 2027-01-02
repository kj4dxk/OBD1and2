"""Restart-split logging for the explicitly selected 1227747 ECM family.

Adapted from Michael Donini's session-logging addition. Shared WinALDL writing,
retries, exclusive filenames, rollback and shutdown recovery remain in use.
Every queued row carries an immutable session/time anchor. Zero-RPM tails stay
with the preceding session, preserving evidence of stalls and ECU reporting.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import os
import tempfile
import time

from .c1500 import supports_vehicle, measurements
from .c1500_advisor import MisfireDetector
from .logging_io import WinALDLLogger, format_log_row


def log_directory(settings, directory=None):
    from .storage import application_directory
    base = Path(directory) if directory is not None else application_directory()
    return base / '1227747' / 'logs' if supports_vehicle(settings.decoder) else base


def make_logger(settings, directory=None, started=None, flat=False):
    if supports_vehicle(settings.decoder):
        target = Path(directory) if flat and directory is not None else log_directory(settings, directory)
        return C1500Logger(target, decoder_config=settings.decoder, started=started)
    return WinALDLLogger(directory=directory, decoder_config=settings.decoder, started=started)


@dataclass(frozen=True)
class SessionRow:
    session: int
    timestamp: datetime
    data: bytes


class C1500Logger(WinALDLLogger):
    derived_columns = ('TPS_V', 'MISFIRE_CNT')

    def __init__(self, directory, *, decoder_config, **kwargs):
        if not supports_vehicle(decoder_config):
            raise ValueError('Restart-split logging requires the 1227747 ECM family.')
        self.detector = MisfireDetector()
        self._session = 0
        self._session_start = self._session_timestamp = None
        self._writer_session = None
        self._write_directory = Path(directory)
        self._seen_running = self._stopped = False
        self._state = 'armed'
        self._latest_features = None
        super().__init__(directory, decoder_config=decoder_config, **kwargs)

    def submit(self, snapshot, received=None):
        if len(snapshot.raw) != self.decoder_config.frame_length or snapshot.data_standard != self.decoder_config.data_standard:
            raise ValueError('Snapshot does not match logger decoder.')
        now = time.monotonic() if received is None else received
        s = measurements(snapshot)
        with self._lock:
            if self._closing:
                return False
            if len(self._pending) >= self.max_pending:
                self.dropped += 1
                self.error = 'Log queue full - frame not saved'
                return False
            restart = s.rpm > 0 and self._seen_running and self._stopped
            if self._session_start is None or restart:
                if restart:
                    self._session += 1
                    self.detector.reset()
                self._session_start = now
                self._session_timestamp = datetime.now() - timedelta(seconds=max(0, time.monotonic() - now))
            if s.rpm > 0:
                self._seen_running, self._stopped, self._state = True, False, 'recording'
            else:
                self._stopped = self._seen_running
                self._state = 'engine_stopped'
            active, count = self.detector.update(s.rpm, s.map_kpa, s.tps_percent, s.oxygen_voltage, now)
            self._latest_features = now, (s.tps_voltage, (active, count))
            voltage = '' if s.tps_voltage is None else f'{s.tps_voltage:.2f}'
            data = format_log_row(snapshot, max(0, now - self._session_start), (voltage, count))
            self._pending.append(SessionRow(self._session, self._session_timestamp, data))
        self._wake.set()
        return True

    def marker_target(self):
        with self._lock:
            if (not self.path or self._writer_session != self._session or not self._latest_features
                    or time.monotonic() - self._latest_features[0] > 5 or self.error):
                raise ValueError('Wait for a live recording')
            return self.path, self._latest_features[0] - self._session_start

    def live_features(self, received):
        """The UI and logger use the same computed event count for this frame."""
        with self._lock:
            if self._latest_features is not None and self._latest_features[0] == received:
                return self._latest_features[1]
        return None

    def status(self):
        status = super().status()
        with self._lock:
            status['state'] = self._state
        return status

    def _drain_once(self):
        while True:
            with self._lock:
                row = self._pending[0] if self._pending else None
            if row is None:
                return  # No header-only files while waiting for ECU frames.
            if self._writer_session != row.session:
                self._disconnect_file()
                self.timestamp = row.timestamp
                self._writer_session = row.session
            if self._file is None:
                self._open(self._write_directory)
            start = self._file.tell()
            try:
                self._write_all(self._file, row.data)
                self._file.flush()
                os.fsync(self._file.fileno())
            except OSError:
                try:
                    self._file.seek(start)
                    self._file.truncate(start)
                except OSError:
                    pass
                raise
            with self._lock:
                self._pending.popleft()
                self.written += 1
                self.error = ''

    def _recover(self):
        self._disconnect_file()
        self._writer_session = None
        self._write_directory = Path(tempfile.gettempdir()) / 'ALDLai-recovery'
        self._drain_once()
        with self._lock:
            self.error = 'Recovered pending frames to ' + str(self.path)
