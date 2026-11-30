"""OBDLink normal UART over FTDI D2XX; no VCP/COM handle is opened.

This does not use the ALDL sampling decoder. OBDLink's internal STN UART still
runs at its configured baud while FTDI's DLL transports bytes directly over USB.
"""
import ctypes
from types import SimpleNamespace
from g2500_aldl.ftdi import D2XXAPI,D2XXError


class OBDLinkUSBAPI(D2XXAPI):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.dll.FT_Write.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32)]
        self.dll.FT_Write.restype=ctypes.c_uint32

    def queued(self,handle):
        count=ctypes.c_uint32();self._call('FT_GetQueueStatus',handle,ctypes.byref(count));return count.value

    def write(self,handle,data):
        count=ctypes.c_uint32();buffer=ctypes.create_string_buffer(data)
        self._call('FT_Write',handle,buffer,len(data),ctypes.byref(count))
        if count.value!=len(data):raise D2XXError('Short USB write; reconnect before sending another command')
        return count.value


class USBSerial:
    def __init__(self,serial_number,baudrate=115200,api=None):
        if not isinstance(serial_number,str) or not serial_number or '\0' in serial_number:
            raise ValueError('Select an explicit OBDLink USB serial number')
        if baudrate not in (9600,38400,115200):raise ValueError('Unsupported OBDLink UART baud')
        self.serial_number=serial_number;self.baudrate=baudrate;self.api=api;self.handle=None

    def open(self):
        if self.handle is not None:raise D2XXError('USB device is already open')
        self.api=self.api or OBDLinkUSBAPI()
        try:handle=self.api.open(self.serial_number)
        except OSError as exc:raise D2XXError('Selected OBDLink USB unavailable (missing, busy or driver error): '+str(exc)) from exc
        try:
            device=self.api.device_info(handle)
            if device.device_type!=5 or device.serial_number!=self.serial_number:
                raise D2XXError('Opened USB identity does not match the selected FT232R OBDLink')
            self.api.configure(handle,SimpleNamespace(baudrate=self.baudrate,timeout_ms=100,dtr=False,rts=False))
        except BaseException:self.api.close(handle);raise
        self.handle=handle

    @property
    def in_waiting(self):return self.api.queued(self.handle)

    def read(self,size):return self.api.read(self.handle,size)
    def write(self,data):return self.api.write(self.handle,data)

    def close(self):
        if self.handle is not None:
            handle=self.handle;self.handle=None;self.api.close(handle)

    def verify_connected(self):
        device=self.api.device_info(self.handle)
        if device.device_type!=5 or device.serial_number!=self.serial_number:
            raise D2XXError('Selected OBDLink USB adapter disconnected or identity changed')
