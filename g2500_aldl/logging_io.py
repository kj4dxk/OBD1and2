"""Fault-tolerant WinALDL-compatible logging, isolated from USB/UI threads."""
from collections import deque
from datetime import datetime,timedelta
import ctypes
import os
from pathlib import Path
import tempfile
import threading
import time
from ._tables import FIELDS,FLAG_LABELS,DTC_LABELS
from .logs import _sensor_columns, flag_column

SENSOR_NAMES=('PROMID','IAC','Coolant Temp','SPEED','MAP','RPM','TPS','INT','O2',
              'Battery Voltage','Knock counter','BLM','rich / lean counter',
              'FP / PS Switch Voltage','Idle RPM','Scaled TPS')
HEADER=('Time',*('RAW:'+n for n in FIELDS),*('SENSOR:'+n for n in SENSOR_NAMES),
        *(register+':'+label for groups in (FLAG_LABELS,DTC_LABELS)
          for register,labels in groups.items() for label in labels))
HEADER_BYTES=('\t'.join(HEADER)+'\r\n').encode('utf-8')

def documents_directory():
    if os.name=='nt':
        buffer=ctypes.create_unicode_buffer(32768)
        # Same Windows personal Documents known-folder mechanism used by WinALDL.
        if ctypes.windll.shell32.SHGetFolderPathW(None,5,None,0,buffer)==0:
            return Path(buffer.value)
    return Path.home()/'Documents'

def most_recent_log(directory):
    """Newest WinALDL timestamp-named file, including the current open log."""
    import re
    return max((p for p in Path(directory).glob('*_LOG.txt')
                if re.fullmatch(r'\d{8}_\d{6}_LOG\.txt',p.name) and p.is_file()),
               key=lambda p:p.name,default=None)

def format_log_row(snapshot,elapsed,derived_values=()):
    values=[f'{elapsed:.1f}',*(str(value) for value in snapshot.raw_fields.values())]
    sensors=_sensor_columns(snapshot,'us')
    for name in (sensors if snapshot.data_standard.startswith('legacy_') else SENSOR_NAMES):
        value,decimals=sensors[name]
        values.append('' if value is None else f'{value:.{decimals}f}')
    values.extend(str(value) for value in derived_values)
    for groups in snapshot.definitions:
        for register,labels in groups.items():
            raw=snapshot.register(register) if snapshot.data_standard.startswith('legacy_') else snapshot.raw_fields[register]
            values.extend(str(int(bool(raw&(1<<bit)))) for bit in range(len(labels)))
    return ('\t'.join(values)+'\r\n').encode('utf-8')


def log_header(config=None,derived_columns=()):
    if config is None and not derived_columns:return HEADER_BYTES
    fields=config.fields if config else FIELDS
    if config is not None and config.data_standard.startswith('legacy_'):
        from .legacy import profile
        sensor_names=profile(config.data_standard)['sensors']
    else:sensor_names=SENSOR_NAMES
    definitions=config.definitions if config else (FLAG_LABELS,DTC_LABELS)
    columns=('Time',*('RAW:'+n for n in fields),*('SENSOR:'+n for n in sensor_names),
             *('DERIVED:'+n for n in derived_columns),
             *(flag_column(register,label,bit,labels) for groups in definitions
               for register,labels in groups.items() for bit,label in enumerate(labels)))
    return ('\t'.join(columns)+'\r\n').encode('utf-8')

class WinALDLLogger:
    """Default-on async logging. Existing files are never overwritten.

    Only the writer thread owns files. Unconfirmed rows stay queued on failure;
    an incomplete row is truncated before retry. Errors are exposed via status().
    Close drains/retries, then attempts a local TEMP recovery file if necessary.
    At most max_pending frames are retained; overflow is explicitly counted.
    """
    def __init__(self,directory=None,retry_seconds=2,max_pending=10000,decoder_config=None,started=None):
        self.decoder_config=decoder_config
        from .storage import application_directory
        self.directory=Path(directory) if directory else application_directory()
        self.retry_seconds=retry_seconds
        self.max_pending=max_pending
        self.started=time.monotonic() if started is None else started
        self.timestamp=datetime.now()-timedelta(seconds=max(0,time.monotonic()-self.started))
        self._lock=threading.Lock();self._wake=threading.Event();self.done=threading.Event()
        self._pending=deque();self._closing=False;self._deadline=None
        self._file=None;self.path=None;self.error='';self.written=0;self.dropped=0
        self._thread=threading.Thread(target=self._run,name='WinALDL-log-writer',daemon=True)
        self._thread.start()

    def submit(self,snapshot,received=None):
        if len(snapshot.raw)!=(self.decoder_config.frame_length if self.decoder_config else 23):
            raise ValueError('Snapshot frame length does not match logger configuration')
        row=format_log_row(snapshot,max(0,(time.monotonic() if received is None else received)-self.started))
        with self._lock:
            if self._closing:return False
            if len(self._pending)>=self.max_pending:
                self.dropped+=1;self.error='Log queue full - frame not saved';return False
            self._pending.append(row)
        self._wake.set();return True

    def status(self):
        with self._lock:
            return dict(path=str(self.path) if self.path else '',pending=len(self._pending),
                        written=self.written,dropped=self.dropped,error=self.error,closed=self.done.is_set())

    def request_close(self,grace_seconds=4):
        with self._lock:
            if not self._closing:
                self._closing=True;self._deadline=time.monotonic()+grace_seconds
        self._wake.set()

    def close(self,timeout=10):
        self.request_close();return self.done.wait(timeout)

    @staticmethod
    def _write_all(file,data):
        view=memoryview(data)
        while view:
            n=file.write(view)
            if n is None or n<=0:raise OSError('Log write made no progress')
            view=view[n:]

    def _open(self,directory):
        directory.mkdir(parents=True,exist_ok=True)
        for offset in range(10000):
            # Collision-safe while preserving WinALDL's exact timestamp naming pattern.
            path=directory/((self.timestamp+timedelta(seconds=offset)).strftime('%Y%m%d_%H%M%S_LOG.txt'))
            try:file=path.open('xb',buffering=0)
            except FileExistsError:continue
            try:
                if self.decoder_config is not None:
                    cfg=self.decoder_config
                    metadata=(f'format_version = 1\n[decoder]\ndata_standard = "{cfg.data_standard}"\n'
                              f'tps_min_voltage = {cfg.tps_min_voltage}\ntps_max_voltage = {cfg.tps_max_voltage}\n')
                    with path.with_suffix('.meta.toml').open('x',encoding='utf-8') as meta:
                        meta.write(metadata);meta.flush();os.fsync(meta.fileno())
                header=log_header(self.decoder_config,getattr(self,'derived_columns',()))
                self._write_all(file,header);file.flush();os.fsync(file.fileno())
            except BaseException:
                try:file.close()
                except OSError:pass
                raise
            with self._lock:self.path=path
            self._file=file
            return
        raise OSError('Could not allocate a unique WinALDL log filename')

    def _disconnect_file(self):
        file,self._file=self._file,None
        if file:
            try:file.close()
            except OSError as exc:
                with self._lock:self.error=f'Log close error: {exc}'

    def _drain_once(self):
        if self._file is None:self._open(self.directory)
        while True:
            with self._lock:row=self._pending[0] if self._pending else None
            if row is None:return
            start=self._file.tell()
            try:
                self._write_all(self._file,row)
                self._file.flush();os.fsync(self._file.fileno())
            except OSError:
                try:self._file.seek(start);self._file.truncate(start)
                except OSError:pass
                raise
            with self._lock:
                self._pending.popleft();self.written+=1;self.error=''

    def _recover(self):
        self._disconnect_file()
        fallback=Path(tempfile.gettempdir())/'ALDLai-recovery'
        self._open(fallback)
        # Reuse the ordinary row writer without selecting the unavailable Documents path.
        self._drain_once()
        with self._lock:self.error='Recovered pending frames to '+str(self.path)

    def _run(self):
        try:
            while True:
                try:self._drain_once()
                except (OSError,ValueError) as exc:
                    with self._lock:self.error=f'Logging error; retrying: {exc}'
                    self._disconnect_file()
                with self._lock:
                    closing=self._closing;pending=len(self._pending);deadline=self._deadline
                    failed=bool(self.error)
                if closing and not pending:break
                if closing and time.monotonic()>=deadline:
                    if pending:
                        try:self._recover()
                        except (OSError,ValueError) as exc:
                            with self._lock:self.error=f'LOG SAVE FAILED: {pending} frames unsaved: {exc}'
                    break
                self._wake.wait(self.retry_seconds if failed else 0.25)
                self._wake.clear()
        except Exception as exc:
            with self._lock:self.error=f'LOG WRITER FAILED: {exc}'
        finally:
            self._disconnect_file();self.done.set()
