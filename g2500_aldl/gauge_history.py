"""Read-only ALDL gauge ranges, grouped by the selected family and PROM ID."""
import csv
import io
import math
from pathlib import Path
import threading

from .configuration import read_toml
from .decoder import DecoderConfig,decode_frame
from .gauges import readings


class GaugeHistory:
    """Background saved-log scan plus live bounds; never owns a vehicle adapter."""
    def __init__(self,directory,config,interval=15,extra_directories=()):
        self.directory=Path(directory);self.config=config;self.interval=interval
        self.extra_directories=tuple(map(Path,extra_directories))
        self._lock=threading.Lock();self._stop=threading.Event();self.done=threading.Event()
        self._ranges={};self._files={};self._errors={}
        self._thread=threading.Thread(target=self._run,name='ALDL gauge recorded ranges',daemon=True)
        self._thread.start()

    def observe(self,snapshot):
        if getattr(snapshot,'profile',None)!=self.config.profile:return
        prom=getattr(snapshot,'prom_id',None)
        if not isinstance(prom,(int,float)) or not math.isfinite(prom) or prom<=0:return
        values=readings(snapshot)
        with self._lock:
            group=self._ranges.setdefault(prom,{})
            for name,value in values.items():
                if value is not None:
                    old=group.get(name,(value,value))
                    group[name]=(min(old[0],value),max(old[1],value))

    def ranges(self,snapshot):
        if snapshot is None or getattr(snapshot,'profile',None)!=self.config.profile:return {}
        with self._lock:return dict(self._ranges.get(getattr(snapshot,'prom_id',None),{}))

    def status(self):
        with self._lock:return dict(files=len(self._files),errors=dict(self._errors))

    def scan(self):
        # One owner calls scan(); readers/observe() share only bounded dictionaries.
        paths={p for folder in (self.directory,*self.extra_directories) for p in folder.glob('*_LOG.txt')}
        for path in sorted(paths):
            if self._stop.is_set():return
            try:
                stat=path.stat();stamp=(stat.st_size,stat.st_mtime_ns)
                if self._files.get(path)==stamp:continue
                metadata=path.with_suffix('.meta.toml')
                if metadata.exists():
                    selected=DecoderConfig(**read_toml(metadata)['decoder'])
                    if selected.profile!=self.config.profile:continue
                # Complete rows only; a partial writer tail is retried next scan.
                with path.open('rb') as stream:data=stream.read(stat.st_size)
                complete=data[:data.rfind(b'\n')+1]
                if not complete:continue
                reader=csv.reader(io.StringIO(complete.decode('utf-8-sig')),delimiter='\t')
                header=next(reader)
                raw=[name for name in header if name.startswith('RAW:')]
                if raw!=['RAW:'+name for name in self.config.fields]:continue
                indices=[header.index(name) for name in raw];time_index=header.index('Time')
                bad_rows=0
                for row in reader:
                    if self._stop.is_set():return
                    try:
                        if len(row)!=len(header):raise ValueError('Incomplete row')
                        elapsed=float(row[time_index])
                        if not math.isfinite(elapsed) or elapsed<0:raise ValueError('Invalid time')
                        # Current selected conversions keep TPS endpoints and fuel
                        # percentages consistent with the live gauge presentation.
                        payload=bytes(int(row[i]) for i in indices)
                        self.observe(decode_frame(payload,self.config))
                    except (ValueError,TypeError,IndexError):bad_rows+=1
                with self._lock:
                    self._files[path]=stamp
                    if bad_rows:self._errors[str(path)]=f'{bad_rows} invalid rows skipped'
                    else:self._errors.pop(str(path),None)
            except (OSError,ValueError,KeyError,TypeError,UnicodeError,StopIteration,csv.Error) as exc:
                with self._lock:self._errors[str(path)]=str(exc)

    def _run(self):
        try:
            while not self._stop.is_set():
                self.scan()
                self._stop.wait(self.interval)
        finally:self.done.set()

    def request_close(self):self._stop.set()

    def close(self,timeout=3):
        self.request_close();return self.done.wait(timeout)
