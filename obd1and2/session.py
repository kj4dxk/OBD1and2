"""Single-owner OBDLink polling, identity-based reconnect and lossless JSONL."""
import json
import os
import time
from datetime import datetime,timezone
from pathlib import Path
from types import SimpleNamespace
from .pids import PIDS,decode_pid,supported_pids,decode_dtcs
from .protocol import OBDLink,PromptTransport,AdapterError,Cancelled
from g2500_aldl.connections import available_ports,resolve_port
from g2500_aldl.storage import application_directory


def now():return datetime.now(timezone.utc).isoformat(timespec='milliseconds')
def config_path():return application_directory()/'OBD1and2.toml'


def load_config(path=None):
    import tomllib
    path=Path(path or config_path())
    if not path.exists():return dict(mode='obd1',vehicle='OBD-II vehicle',baudrate=115200)
    with path.open('rb') as stream:return tomllib.load(stream)['application']


def save_config(settings,path=None):
    path=Path(path or config_path());path.parent.mkdir(parents=True,exist_ok=True)
    content='[application]\n'+''.join(f'{key} = {json.dumps(value,ensure_ascii=False)}\n' for key,value in settings.items())
    import tempfile,tomllib
    tomllib.loads(content)
    fd,temporary=tempfile.mkstemp(prefix='.obd-settings-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            stream.write(content);stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,path)
    finally:
        if os.path.exists(temporary):os.unlink(temporary)


class CaptureLog:
    def __init__(self,directory=None):
        self.directory=Path(directory or application_directory());self.stream=None;self.path=None;self.error='';self.retry=0

    def write(self,record):
        try:
            if self.stream is None:
                if time.monotonic()<self.retry:return False
                self.directory.mkdir(parents=True,exist_ok=True)
                stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                self.path=self.directory/f'OBD2_{stamp}_LOG.jsonl'
                self.stream=self.path.open('x',encoding='utf-8',buffering=1)
                self.stream.write(json.dumps(dict(type='metadata',format='OBD1and2-OBD2',format_version=1,time=now()))+'\n')
            self.stream.write(json.dumps(record,ensure_ascii=False,allow_nan=False)+'\n')
            self.stream.flush();self.error='';return True
        except (OSError,ValueError) as exc:
            self.error=str(exc);self.retry=time.monotonic()+2
            self.close();return False

    def close(self):
        if self.stream is not None:
            stream=self.stream;self.stream=None
            try:stream.flush();os.fsync(stream.fileno())
            except OSError as exc:self.error=str(exc)
            finally:
                try:stream.close()
                except OSError as exc:self.error=str(exc)


def newest_recording(directory=None):
    """Restore the newest capture containing values; skip empty startup logs."""
    root=Path(directory or application_directory())
    paths=list(root.glob('OBD2_*_LOG.jsonl'))+list(root.glob('*_OBD2.jsonl'))
    for path in sorted(paths,key=lambda p:p.stat().st_mtime_ns,reverse=True):
        latest={}
        try:
            with path.open(encoding='utf-8') as stream:
                for line in stream:
                    try:record=json.loads(line)
                    except (ValueError,UnicodeError):continue
                    if isinstance(record,dict) and record.get('type')=='snapshot':
                        frame=record.get('frame',{})
                        for row in frame.get('pids',[]):
                            try:
                                ecu,code,name,value,unit,raw_hex=row;pid=int(code,16)
                                numeric=decode_pid(pid,bytes.fromhex(raw_hex))
                                spec=PIDS.get(pid)
                                latest[(ecu,pid)]=dict(type='pid',ecu=ecu,pid=pid,
                                    acronym=spec.acronym if spec else f'PID {pid:02X}',name=name,unit=unit,value=numeric,raw_hex=raw_hex)
                            except (ValueError,TypeError):continue
                    elif isinstance(record,dict) and record.get('stream')=='OBD-II':
                        for row in record.get('pids',[]):
                            try:
                                ecu,code,name,value,unit,raw_hex=row;pid=int(code,16)
                                numeric=decode_pid(pid,bytes.fromhex(raw_hex))
                                spec=PIDS.get(pid)
                                latest[(ecu,pid)]=dict(type='pid',ecu=ecu,pid=pid,acronym=spec.acronym if spec else f'PID {pid:02X}',name=name,unit=unit,value=numeric,raw_hex=raw_hex)
                            except (ValueError,TypeError):continue
                    elif (isinstance(record,dict) and record.get('type')=='pid' and
                        isinstance(record.get('ecu'),str) and type(record.get('pid')) is int and
                        all(k in record for k in ('value','name','acronym'))):
                        latest[(record['ecu'],record['pid'])]=record
        except (OSError,UnicodeError):continue
        if latest:return path,latest
    return None,{}


def selected_port(settings,ports):
    defaults=dict(com_port='',com_serial='',com_vid=None,com_pid=None,com_interface='',com_hwid='')
    defaults.update({k:v for k,v in settings.items() if k.startswith('com_')})
    return resolve_port(SimpleNamespace(**defaults),ports)


class OBD2Session:
    def __init__(self,settings,stop,events,serial_factory=None,ports_factory=available_ports,log_directory=None,usb_factory=None):
        self.settings=dict(settings);self.stop=stop;self.events=events;self.serial_factory=serial_factory
        self.ports_factory=ports_factory;self.log=CaptureLog(log_directory);self.supported={}
        self.usb_factory=usb_factory

    def emit(self,kind,**values):
        record=dict(type=kind,time=now(),**values)
        if kind in ('adapter','pid','dtc','vehicle','support','error'):self.log.write(record)
        self.events.put(record)

    def discover(self,adapter):
        supported={};base=0
        while base<=0xE0 and not self.stop.is_set():
            raw,messages=adapter.request(1,base,timeout=15 if base==0 else 4)
            continuation=False
            for message in messages:
                if len(message.payload)<4:continue
                found=supported_pids(base,message.payload[:4])
                supported.setdefault(message.ecu,set()).update(found)
                continuation|=base+32 in found
                self.emit('support',ecu=message.ecu,base=base,pids=sorted(found),raw=raw)
            if not continuation:break
            base+=32
        if not supported:raise AdapterError('NO ECU DATA: adapter responds, but vehicle did not answer 0100; check ignition and vehicle power')
        self.supported=supported
        return sorted({p for values in supported.values() for p in values if p%32})

    def poll_pid(self,adapter,pid):
        raw,messages=adapter.request(1,pid)
        for message in messages:
            if pid not in self.supported.get(message.ecu,set()):continue
            try:value=decode_pid(pid,message.payload)
            except ValueError as exc:
                self.emit('error',error=str(exc),ecu=message.ecu,pid=pid,raw=raw);continue
            spec=PIDS.get(pid)
            self.emit('pid',ecu=message.ecu,pid=pid,acronym=spec.acronym if spec else f'PID {pid:02X}',
                      name=spec.name if spec else f'Undecoded Supported PID {pid:02X}',
                      unit=spec.unit if spec else '',value=value,raw_hex=message.payload.hex(' ').upper(),raw=raw)
            self.last_pid=time.monotonic()

    def faults(self,adapter):
        for mode,label in ((3,'stored'),(7,'pending'),(10,'permanent')):
            if self.stop.is_set():return
            raw,messages=adapter.request(mode)
            for message in messages:
                data=message.payload
                # CAN service 03/07/0A includes a count; ISO/J1850 uses pairs.
                if len(message.ecu) in (3,8) and message.ecu!='ECU' and data:
                    count=data[0]
                    if len(data)<1+count*2:
                        self.emit('error',error='Truncated DTC count/payload',raw=raw);continue
                    data=data[1:1+count*2]
                try:codes=decode_dtcs(data)
                except ValueError as exc:self.emit('error',error=str(exc),raw=raw);continue
                self.emit('dtc',ecu=message.ecu,category=label,codes=codes,raw=raw)

    def run(self):
        delay=1
        try:
            while not self.stop.is_set():
                port=None
                failure='Connection ended'
                try:
                    baud=self.settings.get('baudrate',115200)
                    backend=self.settings.get('backend','com')
                    if backend not in ('com','d2xx'):raise AdapterError('Unknown adapter backend; choose USB / D2XX or COM in Config')
                    direct=backend=='d2xx'
                    if direct:
                        from .usb import USBSerial
                        port=(self.usb_factory or USBSerial)(self.settings.get('usb_serial',''),baudrate=baud)
                        label='USB / D2XX · '+self.settings.get('usb_serial','')
                        port.open()
                    else:
                        import serial
                        available=self.ports_factory()
                        if not available:raise AdapterError('NO COM PORTS: connect the OBDLink USB adapter')
                        chosen=selected_port(self.settings,available);label=chosen.device
                        factory=self.serial_factory or serial.Serial
                        port=factory(port=None,baudrate=baud,timeout=.1,write_timeout=1,
                                     xonxoff=False,rtscts=False,dsrdtr=False)
                        port.dtr=False;port.rts=False;port.port=chosen.device;port.open()
                        port.reset_input_buffer()
                    adapter=OBDLink(PromptTransport(port,self.stop),
                        lambda command,reply:self.log.write(dict(type='exchange',time=now(),command=command,raw=reply)))
                    info=adapter.initialize()
                    voltage=adapter.transport.command('ATRV').strip()
                    self.emit('adapter',identity=info,port=label,baudrate=baud,voltage=voltage)
                    try:supply=float(voltage.upper().removesuffix('V'))
                    except ValueError:supply=None
                    if supply is not None and supply<1:
                        raise AdapterError('NO VEHICLE POWER: OBDLink reports '+voltage+'; USB responds but vehicle connector power is absent')
                    pids=self.discover(adapter)
                    protocol=adapter.transport.command('ATDPN').strip()
                    self.emit('status',message=f'Connected · {label} · {baud} baud · protocol {protocol} · {len(pids)} supported PIDs')
                    # Mode 09 VIN support is optional and not available on all cars.
                    raw,vin_messages=adapter.request(9,2)
                    for message in vin_messages:
                        value=message.payload[1:] if message.payload[:1]==b'\x01' else message.payload
                        vin=value.decode('ascii',errors='replace').strip('\x00 ')
                        if len(vin)==17:self.emit('vehicle',ecu=message.ecu,vin=vin,raw=raw)
                    self.faults(adapter);last_faults=time.monotonic();checked=last_faults
                    fast=[p for p in (0x0C,0x0D,0x11,0x0B,0x10,0x06,0x07,0x0E) if p in pids]
                    slow=[p for p in pids if p not in fast]
                    cursor=0;delay=1;last_data=time.monotonic()
                    while not self.stop.is_set():
                        previous=getattr(self,'last_pid',None)
                        for pid in fast:
                            if self.stop.is_set():break
                            self.poll_pid(adapter,pid)
                        if slow:
                            self.poll_pid(adapter,slow[cursor%len(slow)]);cursor+=1
                        if getattr(self,'last_pid',None)!=previous:last_data=time.monotonic()
                        elif time.monotonic()-last_data>15:raise AdapterError('NO LIVE ECU DATA for 15s; reconnecting selected adapter')
                        if time.monotonic()-checked>=2:
                            if direct:port.verify_connected()
                            elif selected_port(self.settings,self.ports_factory()).device!=chosen.device:raise AdapterError('Selected COM assignment changed')
                            checked=time.monotonic()
                        if time.monotonic()-last_faults>=30:
                            self.faults(adapter);last_faults=time.monotonic()
                        self.stop.wait(.05)
                except Cancelled:break
                except Exception as exc:
                    failure=str(exc)
                    if not self.stop.is_set():self.emit('error',error=str(exc),disconnected=True)
                finally:
                    if port is not None:
                        try:port.close()
                        except OSError:pass
                if not self.stop.is_set():
                    self.emit('status',message=f'{failure} · retrying selected adapter in {delay}s')
                    self.stop.wait(delay);delay=min(5,delay*2)
        finally:self.log.close();self.events.put(dict(type='stopped',time=now()))
