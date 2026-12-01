import queue
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from obd1and2.usb import USBSerial
from obd1and2.protocol import OBDLink,PromptTransport
from obd1and2.session import OBD2Session,save_config
from g2500_aldl.ftdi import D2XXError,FTDIDevice
from g2500_aldl.connections import Port
from test_obd2 import FakeSerial


class FakeUSBAPI:
    def __init__(self):self.serial=FakeSerial();self.closed=False;self.config=None;self.identity='DEMO'
    def open(self,serial):self.selected=serial;return 1
    def device_info(self,handle):return SimpleNamespace(device_type=5,serial_number=self.identity)
    def configure(self,handle,config):self.config=config
    def read(self,handle,size):return self.serial.read(size)
    def write(self,handle,data):return self.serial.write(data)
    def queued(self,handle):return self.serial.in_waiting
    def close(self,handle):self.closed=True


class OBD2USBTests(unittest.TestCase):
    def test_direct_usb_commands_and_disconnect_identity(self):
        api=FakeUSBAPI();port=USBSerial('DEMO',api=api);port.open()
        self.assertEqual(api.config.baudrate,115200)
        self.assertFalse(api.config.dtr);self.assertFalse(api.config.rts)
        self.assertIn('OBDLink r2.7',OBDLink(PromptTransport(port)).initialize()['STDI'])
        port.verify_connected();api.identity='OTHER'
        with self.assertRaises(D2XXError):port.verify_connected()
        port.close();self.assertTrue(api.closed)

    def test_failed_setup_closes_handle(self):
        api=FakeUSBAPI();api.identity='OTHER';port=USBSerial('DEMO',api=api)
        with self.assertRaises(D2XXError):port.open()
        self.assertTrue(api.closed);self.assertIsNone(port.handle)

    def test_session_uses_no_com_api_at_all(self):
        with tempfile.TemporaryDirectory() as folder:
            stop=threading.Event();events=queue.Queue();api=FakeUSBAPI()
            def forbidden(*args,**kwargs):raise AssertionError('COM must not be used by direct USB backend')
            session=OBD2Session(dict(backend='d2xx',usb_serial='DEMO',baudrate=115200),stop,events,
                ports_factory=forbidden,serial_factory=forbidden,
                usb_factory=lambda serial_number,baudrate:USBSerial(serial_number,baudrate,api),log_directory=folder)
            worker=threading.Thread(target=session.run);worker.start();records=[]
            try:
                deadline=time.monotonic()+3
                while time.monotonic()<deadline:
                    item=events.get(timeout=1);records.append(item)
                    if item['type']=='pid' and item['pid']==12:break
            finally:stop.set();worker.join(timeout=2)
            self.assertFalse(worker.is_alive());self.assertTrue(api.closed)
            self.assertTrue(any(r['type']=='pid' and r['value']==1500 for r in records))
            self.assertTrue(any(r['type']=='adapter' and r['port'].startswith('USB / D2XX') for r in records))

    def test_combined_adapter_rows_keep_direct_usb_selection(self):
        import tkinter as tk
        from obd1and2.ui import OBD2Display
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            save_config(dict(mode='obd2',vehicle='Test',backend='d2xx',usb_serial='DEMO',baudrate=115200),folder/'OBD1and2.toml')
            with patch('obd1and2.session.application_directory',return_value=folder),patch('obd1and2.ui.application_directory',return_value=folder):
                root=tk.Tk();ui=OBD2Display(root,offline=True)
                try:
                    root.after_cancel(ui.port_timer)
                    ui.adapter_updates.put(([Port('COM99','OBDLink','DEMOA',1027,24577)],'',
                        [FTDIDevice(0,0,5,0x04036001,0,'DEMO','FT232R USB UART'),
                         FTDIDevice(1,0,5,0x04036001,0,'OTHER','FT232R USB UART')],''))
                    ui.refresh_ports();root.update()
                    self.assertEqual(set(ui.port_table.get_children()),{'COM99','usb:DEMO','usb:OTHER'})
                    self.assertEqual(ui.port_table.selection(),('usb:DEMO',))
                    self.assertEqual(ui.routes['usb:DEMO'],dict(backend='d2xx',usb_serial='DEMO'))
                finally:ui.close();root.mainloop()
