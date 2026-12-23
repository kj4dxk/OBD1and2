"""Observed averages by RPM and manifold pressure; these are not ECM tune tables."""
import bisect
import json
import math
import os
from pathlib import Path
import re
import tempfile
import threading
import time
from collections import deque
from .stream_analysis import StreamAnalysis
from .recent_average import RecentAverages,weighted_value

RPM_BINS=tuple(range(0,5001,250))
MAP_BINS=tuple(range(0,111,10))
METRICS={'BLM':('block_learn','counts'),'INT':('integrator','counts'),
         'O2':('oxygen_voltage','V'),'Samples':(None,'samples')}
IAC_AXES={
    'IAC_Idle':(tuple(range(40,241,10)),(0,1,2),'Coolant °F','Transmission'),
    'IAC_Return':(tuple(range(0,3001,250)),tuple(range(0,31,2)),'RPM','Seconds since throttle closed'),
}
TPS_AXES={metric:(RPM_BINS,MAP_BINS,'RPM','MAP kPa') for metric in ('TPS_Average','TPS_Variation')}
O2_AXES={'O2_TPS':(RPM_BINS,tuple(range(0,101,5)),'RPM','TPS %')}
PAIR_AXES={**IAC_AXES,**TPS_AXES,**O2_AXES}


def cell_value(metric,entry):
    if 'weight_sum' in entry:return weighted_value(metric,entry)
    if metric=='TPS_Variation':
        return math.sqrt(max(0,entry['m2'])/(entry['count']-1)) if entry['count']>=2 else None
    return entry['sum']/entry['count']


class ObservedMaps:
    def __init__(self,directory,standard):
        self.directory=Path(directory);self.standard=standard;self.context=None
        self.tables={};self.updated={};self.error='';self.load_errors=[]
        self.lock=threading.Lock();self.dirty=set();self.wake=threading.Event()
        self.stream = StreamAnalysis()
        self.reset_transients()
        self.stopping=threading.Event();self.done=threading.Event()
        try:
            self.directory.mkdir(parents=True,exist_ok=True)
            for path in sorted(self.directory.glob('map-*.json'),key=lambda p:p.stat().st_mtime):
                try:
                    data=json.loads(path.read_text(encoding='utf-8'))
                    self.validate(data)
                    key=(data['standard'],data['prom_id'],data['metric'])
                    self.tables[key]=data
                    if data['standard']==standard:self.context=key[:2]
                except (OSError,ValueError,KeyError,TypeError) as exc:
                    self.load_errors.append(f'{path.name}: {exc}')
                    # Keep damaged originals for recovery; never silently overwrite.
                    try:path.rename(path.with_suffix(f'.corrupt-{time.time_ns()}'))
                    except OSError:pass
        except OSError as exc:self.error=str(exc)
        self.thread=threading.Thread(target=self._writer,daemon=True,name='ALDLai-map-writer')
        self.thread.start()

    @staticmethod
    def validate(data):
        if data['version']!=1 or data['metric'] not in (*METRICS,*PAIR_AXES):raise ValueError('Unknown map format')
        if not re.fullmatch(r'[a-z0-9_]+',data['standard']) or type(data['prom_id']) is not int:raise ValueError('Invalid map identity')
        if data['metric'] in PAIR_AXES:
            rows,columns,*_=PAIR_AXES[data['metric']]
            if data['row_bins']!=list(rows) or data['column_bins']!=list(columns):raise ValueError('Unsupported IAC axes')
        else:
            rows,columns=RPM_BINS,MAP_BINS
            if data['rpm_bins']!=list(rows) or data['map_bins']!=list(columns):raise ValueError('Unsupported map axes')
        for cell,value in data['cells'].items():
            r,c=map(int,cell.split(','))
            if not (0<=r<len(rows)-1 and 0<=c<len(columns)-1):raise ValueError('Invalid cell')
            if type(value['count']) is not int or value['count']<1 or not math.isfinite(value['sum']):raise ValueError('Invalid value')
            if data['metric'] in TPS_AXES and (not math.isfinite(value['mean']) or not math.isfinite(value['m2']) or value['m2']<0):raise ValueError('Invalid TPS statistics')
            if 'weight_sum' in value:
                if any(not math.isfinite(value[n]) for n in ('mean','m2','weight_sum','weight_squared_sum')) or value['weight_sum']<=0 or value['weight_squared_sum']<=0 or value['m2']<0:
                    raise ValueError('Invalid recent statistics')

    def observe(self,snapshot,received,metrics=None):
        rpm=snapshot.rpm;pressure=snapshot.map_kpa
        if rpm is None or pressure is None or not math.isfinite(rpm) or not math.isfinite(pressure):
            self.stream.reset()
            return
        self.stream.observe(snapshot,received)
        if not (0<rpm<RPM_BINS[-1] and 0<=pressure<MAP_BINS[-1]):
            self.recent=RecentAverages()
            self._reset_iac()
            return
        context=(snapshot.data_standard,int(snapshot.prom_id or 0))
        cell=f'{bisect.bisect_right(RPM_BINS,rpm)-1},{bisect.bisect_right(MAP_BINS,pressure)-1}'
        with self.lock:
            self.context=context;self.standard=snapshot.data_standard
            for metric,(attribute,unit) in METRICS.items():
                if metrics is not None and metric not in metrics:continue
                value=1 if attribute is None else getattr(snapshot,attribute,None)
                if value is None or not math.isfinite(value):continue
                key=(*context,metric)
                data=self.tables.setdefault(key,dict(version=1,standard=context[0],prom_id=context[1],metric=metric,
                    unit=unit,rpm_bins=list(RPM_BINS),map_bins=list(MAP_BINS),cells={}))
                if metric=='Samples':
                    entry=data['cells'].setdefault(cell,dict(sum=0,count=0))
                    entry['sum']+=value;entry['count']+=1
                else:data['cells'][cell]=self.recent.add(key,cell,value,received)
                self.updated[(key,cell)]=received;self.dirty.add(key)
            if metrics is None or 'IAC' in metrics:self._observe_iac(snapshot,received,context)
            if metrics is None or 'TPS' in metrics:self._observe_tps(snapshot,received,context)
            tps=getattr(snapshot,'tps_percent',None)
            oxygen=getattr(snapshot,'oxygen_voltage',None)
            if (metrics is None or 'O2' in metrics) and tps is not None and oxygen is not None and math.isfinite(tps) and math.isfinite(oxygen) and 0<=tps<=100:
                self._pair_add(context,'O2_TPS',rpm,min(tps,math.nextafter(100,0)),oxygen,received)
        self.wake.set()

    def reset_transients(self):
        self.stream.reset()
        self.recent=RecentAverages()
        self._reset_iac()

    def _reset_iac(self):
        self.iac_context=None;self.iac_last=None;self.closed_tps=None
        self.was_closed=None;self.throttle_closed_at=None
        self.idle_since=None;self.idle_load=None;self.idle_window=deque()

    def _observe_iac(self,s,received,context):
        if s.data_standard not in ('a179','a058') or not hasattr(s,'raw_fields'):
            return
        if self.iac_context!=context or self.iac_last is None or not 0<received-self.iac_last<=4:
            self._reset_iac();self.iac_context=context
            self.recent.forget_metric('IAC_Idle');self.recent.forget_metric('IAC_Return')
        self.iac_last=received
        idle=bool(s.raw_fields['MW2']&128)
        if idle and s.speed_mph==0:
            self.closed_tps=s.tps_voltage if self.closed_tps is None else min(self.closed_tps,s.tps_voltage)
            load=s.raw_fields['MCU2IO']&0x90  # P/N and A/C request states.
            if self.idle_since is None or self.idle_load!=load or (self.idle_window and
                    (abs(s.tps_voltage-self.idle_window[-1][2])>.03 or abs(s.rpm-self.idle_window[-1][1])>75)):
                self.idle_since=received;self.idle_load=load;self.idle_window.clear()
                self.recent.forget_metric('IAC_Idle')
            self.idle_window.append((received,s.rpm,s.tps_voltage))
            while len(self.idle_window)>1 and self.idle_window[1][0]<=received-3:self.idle_window.popleft()
            stable=(len(self.idle_window)>=3 and received-self.idle_window[0][0]>=3 and
                    max(x[1] for x in self.idle_window)-min(x[1] for x in self.idle_window)<=75 and
                    max(x[2] for x in self.idle_window)-min(x[2] for x in self.idle_window)<=.03)
            if received-self.idle_since>=5 and stable:
                self._pair_add(context,'IAC_Idle',s.coolant_f,0 if s.raw_fields['MCU2IO']&16 else 1,s.iac_steps,received)
        else:
            self.idle_since=None;self.idle_window.clear()
        if self.closed_tps is None:return
        closed=s.tps_voltage<=self.closed_tps+.03
        if closed and self.was_closed is False:
            self.throttle_closed_at=received;self.recent.forget_metric('IAC_Return')
        if not closed:self.throttle_closed_at=None
        self.was_closed=closed
        if closed and self.throttle_closed_at is not None:
            self._pair_add(context,'IAC_Return',s.rpm,received-self.throttle_closed_at,s.iac_steps,received)

    def _pair_add(self,context,metric,row_value,column_value,value,received):
        rows,columns,row_axis,column_axis=PAIR_AXES[metric]
        if not (rows[0]<=row_value<rows[-1] and columns[0]<=column_value<columns[-1]):return
        cell=f'{bisect.bisect_right(rows,row_value)-1},{bisect.bisect_right(columns,column_value)-1}'
        key=(*context,metric)
        data=self.tables.setdefault(key,dict(version=1,standard=context[0],prom_id=context[1],metric=metric,unit='V' if metric in O2_AXES else 'steps',
            row_bins=list(rows),column_bins=list(columns),row_axis=row_axis,column_axis=column_axis,cells={}))
        data['cells'][cell]=self.recent.add(key,cell,value,received)
        self.updated[(key,cell)]=received;self.dirty.add(key)

    def _observe_tps(self,s,received,context):
        value=getattr(s,'tps_percent',None)
        if getattr(s,'speed_mph',0)<=0 or value is None or not math.isfinite(value):return
        rows,columns=RPM_BINS,MAP_BINS
        cell=f'{bisect.bisect_right(rows,s.rpm)-1},{bisect.bisect_right(columns,s.map_kpa)-1}'
        for metric in TPS_AXES:
            key=(*context,metric)
            data=self.tables.setdefault(key,dict(version=1,standard=context[0],prom_id=context[1],metric=metric,
                unit='%' if metric=='TPS_Average' else 'percentage points',row_bins=list(rows),column_bins=list(columns),
                row_axis='RPM',column_axis='MAP kPa',cells={}))
            data['cells'][cell]=self.recent.add(key,cell,value,received)
            self.updated[(key,cell)]=received;self.dirty.add(key)

    def view(self,metric):
        with self.lock:
            key=(*(self.context or (self.standard,0)),metric)
            data=self.tables.get(key,{})
            cells={cell:dict(value) for cell,value in data.get('cells',{}).items()}
            flashes={cell:t for (k,cell),t in self.updated.items() if k==key}
            return key,cells,flashes

    def _save(self):
        with self.lock:
            pending={key:json.dumps(self.tables[key],allow_nan=False,indent=2) for key in self.dirty}
            self.dirty.clear()
        errors=[]
        for key,content in pending.items():
            temporary=None
            try:
                self.directory.mkdir(parents=True,exist_ok=True)
                fd,temporary=tempfile.mkstemp(prefix='.aldlai-map-',dir=self.directory)
                with os.fdopen(fd,'w',encoding='utf-8') as stream:
                    stream.write(content);stream.flush();os.fsync(stream.fileno())
                os.replace(temporary,self.directory/f'map-{key[0]}-{key[1]}-{key[2].lower()}.json')
            except OSError as exc:
                errors.append('Map save failed: '+str(exc))
                with self.lock:self.dirty.add(key)
            finally:
                if temporary and Path(temporary).exists():
                    try:Path(temporary).unlink()
                    except OSError:pass
        if pending:self.error='; '.join(errors)

    def _writer(self):
        try:
            while not self.stopping.is_set():
                self.wake.wait(2);self.wake.clear()
                self._save()
                self.stopping.wait(1)
            self._save()
        finally:self.done.set()

    def request_close(self):
        self.stopping.set();self.wake.set()
