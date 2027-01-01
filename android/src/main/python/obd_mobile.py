"""Android USB wrapper around the Windows OBDLink parser and SAE conversions."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import time

from obd1and2.protocol import OBDLink, AdapterError
from obd1and2.pids import PIDS, decode_pid, decode_dtcs, supported_pids


class Transport:
    def __init__(self, bridge):
        self.bridge = bridge

    def command(self, command, timeout=None):
        return str(self.bridge.exchange(command, int((timeout or 4)*1000)))


class Scan:
    def __init__(self, bridge, folder):
        self.adapter = OBDLink(Transport(bridge))
        self.adapter.initialize()
        self.support = {}
        for base in (0, 32, 64):
            _, messages = self.adapter.request(1, base, timeout=15 if not base else 4)
            for m in messages:
                self.support.setdefault(m.ecu, set()).update(supported_pids(base, m.payload))
            if not any(base+32 in p for p in self.support.values()):
                break
        if not self.support:
            raise AdapterError('No ECU response to 0100')
        self.primary = max(self.support, key=lambda ecu: (12 in self.support[ecu], len(self.support[ecu])))
        self.pids = sorted(set().union(*self.support.values()) & PIDS.keys())
        self.fast = [p for p in (12,13,5,11,17,66,6,7) if p in self.pids]
        self.slow = [p for p in self.pids if p not in self.fast]
        self.index = self.frames = 0
        self.next_scan = 0
        self.readings = {}
        self.raw = {}
        self.codes = []
        self.monitors = []
        self.errors = []
        self.history = []
        self.last = self.started = time.monotonic()
        self.path = None if folder is None else Path(folder) / datetime.now().strftime('%Y%m%d_%H%M%S_%f_OBD2.jsonl')

    def faults(self):
        self.codes, self.errors = [], []
        for mode, category in ((3,'Stored'),(7,'Pending'),(10,'Permanent')):
            _, messages = self.adapter.request(mode)
            if not messages:
                self.errors.append(category)
            for m in messages:
                data = m.payload
                if len(m.ecu) in (3,8) and m.ecu!='ECU':
                    if not data or len(data)<1+2*data[0]:
                        self.errors.append(category)
                        continue
                    data = data[1:1+2*data[0]]
                if not data and m.payload == b'':
                    self.errors.append(category)
                    continue
                for code in decode_dtcs(data):
                    self.codes.append([code,category,m.ecu,True,1])
        self.next_scan = time.monotonic()+15

    def poll(self):
        if time.monotonic()>=self.next_scan:
            self.faults()
        request = list(self.fast)
        if self.slow:
            for _ in range(min(3,len(self.slow))):
                request.append(self.slow[self.index % len(self.slow)])
                self.index += 1
        if not request:
            raise AdapterError('No supported sensor PIDs')
        answered = False
        for pid in request:
            _, messages = self.adapter.request(1, pid)
            for key in list(self.readings):
                if key[1]==pid:
                    del self.readings[key]
                    del self.raw[key]
            if pid==1:
                self.monitors = []
            for m in messages:
                result = decode_pid(pid, m.payload)
                key = m.ecu, pid
                self.readings[key] = result
                self.raw[key] = m.payload.hex(' ').upper()
                answered = True
                if pid==1:
                    self.monitors.extend([[m.ecu, k.replace('_',' '), v] for k,v in result.items()
                                          if isinstance(v,bool)])
        if not answered:
            raise AdapterError('ECU stopped responding')
        now = time.monotonic()
        self.frames += 1
        data = dict(utc=datetime.now(timezone.utc).isoformat(timespec='milliseconds'), ecus=[[name, len(items), ' '.join(f'{n:02X}' for n in sorted(items))]
                          for name,items in self.support.items()], stream='OBD-II', prom=self.primary, dtcs=self.codes, frames=self.frames,
                    codes=[r[0]+' '+r[1] for r in self.codes], unread=self.errors, flags=self.monitors,
                    elapsed=round(now-self.started,2), hz=round(1/max(.001,now-self.last),2),
                    raw='Service 01 • '+str(len(self.readings))+' values', log=self.path.name if self.path else 'Sample only')
        self.last = now
        for pid,name in [(12,'rpm'),(13,'mph'),(5,'coolant'),(11,'map'),(17,'throttle'),(66,'volts'),
                         (6,'int'),(7,'blm')]:
            value = self.readings.get((self.primary,pid))
            if value is not None:
                if pid==13:
                    value /= 1.609344
                if pid==5:
                    value = value*1.8+32
                data[name] = round(value,1)
        self.history.insert(0,[data.get(k) for k in ('rpm','mph','coolant','volts','map','throttle',
                                                       'oxygen','iac','int','blm','knock','cross')])
        del self.history[4:]
        data['recent'] = self.history
        data['pids'] = []
        for (ecu,pid),v in sorted(self.readings.items()):
            spec = PIDS[pid]
            value = round(v,2) if isinstance(v,float) else v
            if pid==1:
                value = f"MIL {'on' if v['mil'] else 'off'} / {v['stored_dtc_count']} stored"
            data['pids'].append([ecu,f'{pid:02X}',spec.name,str(value),spec.unit,self.raw[ecu,pid]])
        if not self.path:
            return json.dumps(data)
        try:
            with self.path.open('a',encoding='utf8') as out:
                out.write(json.dumps(data)+'\n')
        except OSError:
            data['log']='Write failed'
        return json.dumps(data)

def sample():
    """Exercise the real adapter parser without any device I/O or logging."""
    class Bench:
        def exchange(self, command, timeout):
            return {
                'ATI':'OBDLink SAMPLE', '0100':'7E8 06 41 00 8E 38 80 00',
                '0101':'7E8 06 41 01 81 07 01 00', '0105':'7E8 03 41 05 80',
                '0106':'7E8 03 41 06 84', '0107':'7E8 03 41 07 7F',
                '010B':'7E8 03 41 0B 27', '010C':'7E8 04 41 0C 19 00',
                '010D':'7E8 03 41 0D 32', '0111':'7E8 03 41 11 22',
                '03':'7E8 04 43 01 01 33', '07':'7E8 04 47 01 03 00',
                '0A':'7E8 02 4A 00',
            }.get(command, 'OK')
    return Scan(Bench(),None).poll()


def windows_export(source, destination):
    """Expand Android snapshots into desktop records, including older files without UTC."""
    source = Path(source)
    start = datetime.strptime(source.name, '%Y%m%d_%H%M%S_%f_OBD2.jsonl')
    with source.open(encoding='utf8') as inp, Path(destination).open('w', encoding='utf8') as out:
        def emit(kind, **values):
            out.write(json.dumps(dict(type=kind, time=stamp, **values), allow_nan=False) + '\n')

        stamp = start.isoformat()
        emit('metadata', format='OBD1and2-OBD2', format_version=1,
             source='Android snapshots. Cached readings may repeat. Legacy times are estimated local times.')
        for line in inp:
            if not line.endswith('\n'):
                break  # a capture may be appending its last cycle
            frame = json.loads(line)
            stamp = frame.get('utc') or (start + timedelta(seconds=frame['elapsed'])).isoformat()
            out.write(json.dumps(dict(type='snapshot',time=stamp,source='android',frame=frame),
                                 ensure_ascii=False,allow_nan=False)+'\n')
            for ecu, code, _, _, _, raw in frame['pids']:
                pid = int(code, 16)
                spec = PIDS[pid]
                emit('pid', ecu=ecu, pid=pid, acronym=spec.acronym, name=spec.name,
                     unit=spec.unit, value=decode_pid(pid, bytes.fromhex(raw)), raw_hex=raw, raw='')
            groups = {}
            for code, category, ecu, *_ in frame['dtcs']:
                groups.setdefault((ecu, category.lower()), []).append(code)
            for (ecu, category), codes in groups.items():
                emit('dtc', ecu=ecu, category=category, codes=codes, raw='')
            for category in frame['unread']:
                emit('error', error=category + ' DTC service unavailable')


def advisor(path):
    from obd1and2.advisor import analyze
    report, prompt = analyze(path)
    return json.dumps(dict(report=report, prompt=prompt))
