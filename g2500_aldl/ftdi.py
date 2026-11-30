"""Windows FT232R D2XX direct USB backend; no COM port or pyserial required."""
import ctypes
from dataclasses import dataclass, asdict
import os
from pathlib import Path
import struct
from .transport import UARTFrameDecoder

DEVICE_TYPES={5:'FT232R'}

@dataclass(frozen=True)
class FTDIDevice:
    index: int
    flags: int
    device_type: int
    usb_id: int
    location: int
    serial_number: str
    description: str

    @property
    def opened(self):
        return bool(self.flags & 1)

    @property
    def chip(self):
        return DEVICE_TYPES.get(self.device_type,f'TYPE_{self.device_type}')

    def to_dict(self):
        return {**asdict(self),'chip':self.chip,'opened':self.opened}

class D2XXError(OSError):
    pass

def find_d2xx_dll() -> Path:
    """Search installed Windows FTDI driver packages, never the working directory."""
    if os.name!='nt':
        raise D2XXError('This D2XX backend currently supports Windows only')
    system=Path(os.environ.get('SystemRoot',r'C:\Windows'))
    bits=struct.calcsize('P')*8
    arch='amd64' if bits==64 else 'i386'
    name='ftd2xx64.dll' if bits==64 else 'ftd2xx.dll'
    candidates=sorted((system/'System32'/'DriverStore'/'FileRepository').glob(f'ftdibus.inf_*/{arch}/{name}'))
    if candidates:return candidates[-1]
    path=system/('System32' if bits==64 else 'SysWOW64')/'ftd2xx.dll'
    if path.is_file():return path
    raise D2XXError('FTDI D2XX DLL not found in installed driver packages; install the official FTDI CDM driver')

class D2XXAPI:
    """Thin ctypes binding to FTDI's installed DLL. FT_STATUS is a 32-bit integer."""
    def __init__(self,dll_path=None):
        if os.name!='nt':raise D2XXError('D2XX Windows backend requires Windows')
        self.dll_path=str(Path(dll_path) if dll_path else find_d2xx_dll())
        self.dll=ctypes.WinDLL(self.dll_path)
        D=ctypes.c_uint32;P=ctypes.c_void_p;PD=ctypes.POINTER(D)
        signatures={
         'FT_CreateDeviceInfoList':[PD],
         'FT_GetDeviceInfoDetail':[D,PD,PD,PD,PD,P,P,ctypes.POINTER(P)],
         'FT_OpenEx':[P,D,ctypes.POINTER(P)],'FT_Close':[P],
         'FT_SetBaudRate':[P,D], 'FT_SetDataCharacteristics':[P,ctypes.c_ubyte,ctypes.c_ubyte,ctypes.c_ubyte],
         'FT_SetFlowControl':[P,ctypes.c_ushort,ctypes.c_ubyte,ctypes.c_ubyte],
         'FT_SetDtr':[P],'FT_ClrDtr':[P],'FT_SetRts':[P],'FT_ClrRts':[P],
         'FT_SetTimeouts':[P,D,D],'FT_SetLatencyTimer':[P,ctypes.c_ubyte],
         'FT_SetBitMode':[P,ctypes.c_ubyte,ctypes.c_ubyte],
         'FT_Purge':[P,D],'FT_GetQueueStatus':[P,PD],'FT_Read':[P,P,D,PD],
         'FT_GetDeviceInfo':[P,PD,PD,P,P,P],
        }
        for name,args in signatures.items():
            f=getattr(self.dll,name);f.argtypes=args;f.restype=D

    def _call(self,name,*args):
        status=int(getattr(self.dll,name)(*args))
        if status:
            raise D2XXError(f'{name} failed: FT_STATUS={status}. Close WinALDL/other applications using this adapter.')

    def list_devices(self):
        n=ctypes.c_uint32();self._call('FT_CreateDeviceInfoList',ctypes.byref(n));devices=[]
        for i in range(n.value):
            flags=ctypes.c_uint32();typ=ctypes.c_uint32();ident=ctypes.c_uint32();loc=ctypes.c_uint32()
            serial=ctypes.create_string_buffer(16);description=ctypes.create_string_buffer(64);handle=ctypes.c_void_p()
            self._call('FT_GetDeviceInfoDetail',i,ctypes.byref(flags),ctypes.byref(typ),ctypes.byref(ident),ctypes.byref(loc),serial,description,ctypes.byref(handle))
            devices.append(FTDIDevice(i,flags.value,typ.value,ident.value,loc.value,serial.value.decode('ascii'),description.value.decode('ascii',errors='replace')))
        return devices

    def open(self,serial_number):
        handle=ctypes.c_void_p()
        serial=ctypes.create_string_buffer(serial_number.encode('ascii'))
        self._call('FT_OpenEx',serial,1,ctypes.byref(handle)) # FT_OPEN_BY_SERIAL_NUMBER
        return handle

    def close(self,handle):
        self._call('FT_Close',handle)

    def device_info(self,handle):
        typ=ctypes.c_uint32();ident=ctypes.c_uint32()
        serial=ctypes.create_string_buffer(16);description=ctypes.create_string_buffer(64)
        self._call('FT_GetDeviceInfo',handle,ctypes.byref(typ),ctypes.byref(ident),serial,description,None)
        return FTDIDevice(-1,1,typ.value,ident.value,0,serial.value.decode('ascii'),description.value.decode('ascii',errors='replace'))

    def configure(self,handle,config):
        self._call('FT_SetBitMode',handle,0,0) # Normal UART, not bit-bang.
        self._call('FT_SetBaudRate',handle,config.baudrate)
        self._call('FT_SetDataCharacteristics',handle,8,0,0) # 8N1
        self._call('FT_SetFlowControl',handle,0,0,0)
        self._call('FT_SetDtr' if config.dtr else 'FT_ClrDtr',handle)
        self._call('FT_SetRts' if config.rts else 'FT_ClrRts',handle)
        self._call('FT_SetTimeouts',handle,config.timeout_ms,1000)
        self._call('FT_SetLatencyTimer',handle,2)
        self._call('FT_Purge',handle,3)

    def read(self,handle,limit=1024):
        queued=ctypes.c_uint32();self._call('FT_GetQueueStatus',handle,ctypes.byref(queued))
        size=min(limit,max(1,queued.value));buffer=ctypes.create_string_buffer(size);received=ctypes.c_uint32()
        self._call('FT_Read',handle,buffer,size,ctypes.byref(received))
        if received.value>size:raise D2XXError('FT_Read returned an impossible byte count')
        return buffer.raw[:received.value]

@dataclass(frozen=True)
class D2XXConfig:
    serial_number: str
    baudrate: int = 4800
    timeout_ms: int = 250
    dtr: bool = True
    rts: bool = True
    frame_length: int | None = 23

    def __post_init__(self):
        if not isinstance(self.serial_number,str) or not self.serial_number or '\0' in self.serial_number:
            raise ValueError('An explicit FTDI USB serial number is required')
        try:self.serial_number.encode('ascii')
        except UnicodeEncodeError as exc:raise ValueError('FTDI serial number must be ASCII') from exc
        if self.frame_length not in (20,23,25,None):raise ValueError('Frame length must be 20, 23, 25, or None')
        if type(self.baudrate) is not int or self.baudrate not in (2400,4800):
            raise ValueError('Use WinALDL sampling at 2400 or 4800 baud; ALDL is not 160-baud UART')
        if type(self.timeout_ms) is not int or not 1<=self.timeout_ms<=1000:
            raise ValueError('timeout_ms must be an integer in 1..1000')

class D2XXReader:
    def __init__(self,config: D2XXConfig,api=None):
        if not isinstance(config,D2XXConfig):raise TypeError('config must be D2XXConfig')
        self.config=config;self.api=api;self._handle=None;self.decoder=UARTFrameDecoder(frame_length=config.frame_length)

    def open(self):
        if self._handle is not None:raise RuntimeError('FTDI device already open')
        if self.api is None:self.api=D2XXAPI()
        select_ftdi_device(self.api.list_devices(),self.config.serial_number)
        handle=self.api.open(self.config.serial_number)
        try:self.api.configure(handle,self.config)
        except BaseException:
            self.api.close(handle)
            raise
        self.decoder.reset();self._handle=handle
        return self

    def close(self):
        if self._handle is not None:
            handle=self._handle;self._handle=None;self.api.close(handle)

    def __enter__(self):return self.open()
    def __exit__(self,*exc):self.close()

    def read_events(self,raw_output=None):
        if self._handle is None:raise RuntimeError('FTDI device is not open')
        data=self.api.read(self._handle,1024)
        if raw_output is not None:raw_output.write(data)
        return self.decoder.feed(data)

    def verify_connected(self):
        """Check our own handle; enumeration may hide identities of open cables."""
        if self._handle is None:raise D2XXError('FT232R handle is closed')
        info=self.api.device_info(self._handle)
        if info.device_type!=5 or info.serial_number!=self.config.serial_number:
            raise D2XXError('Open FT232R handle identity no longer matches the selected cable')
        return info

def select_ftdi_device(devices,serial_number=None):
    """Never silently choose between multiple USB devices or bypass a busy device."""
    candidates=[d for d in devices if d.device_type==5 and (serial_number is None or d.serial_number==serial_number)]
    if len(candidates)!=1:raise D2XXError(f'Expected exactly one available FT232R; found {len(candidates)}. Close other adapter applications or specify its USB serial number.')
    device=candidates[0]
    if device.opened or not device.serial_number:raise D2XXError('FTDI device is busy or identity unavailable; close WinALDL first')
    return device
