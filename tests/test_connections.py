import gc,queue,tempfile,threading,unittest
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from types import SimpleNamespace
import tkinter as tk
from g2500_aldl.connections import Port,resolve_port
from g2500_aldl.configuration import AppConfig,ensure_user_configuration,read_toml
from g2500_aldl.selection import save_selection
from g2500_aldl.vehicle_catalog import APPLICATIONS
from g2500_aldl.serial_io import SerialReader,SerialConfig
from g2500_aldl.transport import FrameEvent
from van_display import receive

class FastStop:
    def __init__(self):self.stopped=False;self.waits=[]
    def is_set(self):return self.stopped
    def set(self):self.stopped=True
    def wait(self,delay):self.waits.append(delay);return self.stopped

class ConnectionTests(unittest.TestCase):
    def tearDown(self):gc.collect()
    def test_adapter_scrollbar_follows_overflow_hotplug_and_resize(self):
        from g2500_aldl.connection_ui import build_connection
        root=tk.Tk();root.geometry('800x220')
        try:
            with patch('g2500_aldl.connection_ui.inventory'):
                panel=build_connection(root,dict(backend='ft232r_d2xx',serial_number='auto'))
                panel.pack(fill='both',expand=True)
                panel.render_inventory([Port('COM1'),Port('COM2')]);root.update()
                self.assertFalse(panel.port_scrollbar.winfo_ismapped())
                ports=[Port('COM'+str(i)) for i in range(1,21)]
                panel.render_inventory(ports);root.update()
                self.assertTrue(panel.port_scrollbar.winfo_ismapped())
                root.geometry('800x1000');root.update()
                self.assertFalse(panel.port_scrollbar.winfo_ismapped())
                root.geometry('800x220');root.update()
                self.assertTrue(panel.port_scrollbar.winfo_ismapped())
                panel.port_list.yview_moveto(1);root.update()
                panel.render_inventory([Port('COM1')]);root.update()
                self.assertFalse(panel.port_scrollbar.winfo_ismapped())
        finally:root.destroy()

    def test_inventory_recovers_after_error_and_keeps_only_newest_result(self):
        from g2500_aldl.connection_ui import inventory
        stop=FastStop();updates=queue.Queue(maxsize=1)
        def wait(delay):
            stop.waits.append(delay)
            if len(stop.waits)==2:stop.set()
        stop.wait=wait
        port=Port('COM9')
        with patch('g2500_aldl.connection_ui.available_ports',side_effect=[OSError('temporary failure'),(port,)]),patch('g2500_aldl.connection_ui.D2XXAPI') as api:
            api.return_value.list_devices.return_value=[]
            inventory(stop,updates)
        self.assertEqual(updates.get_nowait(),((port,),'',(),''))
        self.assertTrue(updates.empty())
    def test_identity_renumbering_missing_and_ambiguity(self):
        saved=SimpleNamespace(com_port='COM3',com_serial='USB1',com_vid=1027,com_pid=24577,com_interface='',com_hwid='')
        actual=Port('COM12','USB cable','USB1',1027,24577)
        self.assertEqual(resolve_port(saved,[actual]).device,'COM12')
        for ports in ([],[replace(actual,serial='OTHER')],[actual,replace(actual,device='COM13')]):
            with self.assertRaises(OSError):resolve_port(saved,ports)
        saved.com_serial='';saved.com_hwid='original'
        with self.assertRaises(OSError):resolve_port(saved,[Port('COM3',hwid='different')])

    def test_transport_saved_atomically_preserves_other_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path=ensure_user_configuration(Path(folder)/'config.toml')
            with path.open('a') as f:f.write('\n[mqtt]\nhost="example.invalid"\npassword="test"\n')
            application=next(a for a in APPLICATIONS if a.standard=='a179')
            port=Port('COM12','USB','USB1',1027,24577)
            save_selection(application,path,transport=dict(backend='com',**port.settings()))
            cfg=AppConfig.load(path)
            self.assertEqual(cfg.backend,'com');self.assertEqual(cfg.com_serial,'USB1')
            self.assertEqual(cfg.baudrate,4800)
            self.assertEqual(read_toml(path)['mqtt']['password'],'test')
            self.assertEqual(cfg.for_frame_length(20).backend,'com')
            previous=path.read_bytes()
            with self.assertRaises(ValueError):save_selection(application,path,transport=dict(backend='invalid'))
            self.assertEqual(path.read_bytes(),previous)

    def test_ftdi_replacement_is_explicit_and_saved(self):
        from g2500_aldl.connection_ui import build_connection
        root=tk.Tk();root.geometry('800x400')
        cable=SimpleNamespace(device_type=5,serial_number='NEW',description='FT232R',opened=False)
        try:
            with patch('g2500_aldl.connection_ui.inventory'):
                panel=build_connection(root,dict(backend='ft232r_d2xx',serial_number='OLD'))
                panel.pack(fill='both',expand=True);root.update()
                panel.render_inventory([],devices=[cable]);root.update()
                self.assertEqual(panel.values()['serial_number'],'OLD')
                self.assertIn('missing',str(panel.port_list.item('usb:OLD','values')))
                tree=panel.port_list;tree.see('usb:NEW');root.update()
                x,y,w,h=tree.bbox('usb:NEW')
                tree.event_generate('<ButtonPress-1>',x=x+20,y=y+h//2)
                tree.event_generate('<ButtonRelease-1>',x=x+20,y=y+h//2);root.update()
                self.assertEqual(panel.values()['serial_number'],'NEW')
                with tempfile.TemporaryDirectory() as folder:
                    path=ensure_user_configuration(Path(folder)/'config.toml')
                    application=next(a for a in APPLICATIONS if a.standard=='a179')
                    save_selection(application,path,transport=panel.values())
                    self.assertEqual(AppConfig.load(path).serial_number,'NEW')
        finally:root.destroy()

    def test_serial_frame_lengths_and_reset_after_reopen(self):
        from test_transport import FakePort
        def wire(payload):
            bits=[1]*12
            for byte in payload:bits += [0]+[(byte>>i)&1 for i in range(7,-1,-1)]
            return bytes(0 if bit else 16 for bit in bits)
        for length in (20,23,25):
            port=FakePort()
            reader=SerialReader(SerialConfig('COM12',frame_length=length),lambda **kw:port)
            reader.open();port.data=wire(bytes(length))[:60];reader.read_events();reader.close()
            reader.open();port.data=wire(bytes(range(length)))+bytes(12)
            frames=[]
            while port.in_waiting:frames.extend(reader.read_events())
            self.assertEqual([f.payload for f in frames if f.valid],[bytes(range(length))])
            reader.close();reader.close()

    def test_both_workers_reconnect_close_and_preserve_decoder(self):
        with tempfile.TemporaryDirectory() as folder:
            settings=AppConfig.load(ensure_user_configuration(Path(folder)/'config.toml'))
            for backend in ('com','ft232r_d2xx'):
                stop=FastStop();messages=queue.Queue();opened=[];closed=[];samples=[]
                cfg=replace(settings,backend=backend,auto_profile=False,com_port='COM3',com_serial='USB1',com_vid=1027,com_pid=24577)
                class Reader:
                    def __init__(self,config):self.config=config;self.number=len(opened);opened.append(config)
                    def __enter__(self):return self
                    def __exit__(self,*args):closed.append(self.number)
                    def read_events(self):
                        if self.number==0:raise OSError('unplugged')
                        stop.set();return []
                ports=[[Port('COM3','USB','USB1',1027,24577)],[Port('COM12','USB','USB1',1027,24577)]]
                logger=SimpleNamespace(submit=lambda *args:samples.append(args))
                with patch('g2500_aldl.connections.available_ports',side_effect=ports),patch('g2500_aldl.serial_io.SerialReader',Reader),patch('van_display.D2XXReader',Reader),patch('van_display.D2XXAPI') as api,patch('van_display.select_ftdi_device',return_value=SimpleNamespace(serial_number='PINNED')) as select:
                    api.return_value.list_devices.return_value=[SimpleNamespace(device_type=5,serial_number='PINNED')]
                    receive(stop,messages,logger,settings=cfg)
                self.assertEqual(closed,[0,1]);self.assertEqual(stop.waits,[1])
                self.assertTrue(all(c.frame_length==23 for c in opened))
                if backend=='com':self.assertEqual([c.port for c in opened],['COM3','COM12'])
                else:
                    self.assertEqual([c.serial_number for c in opened],['PINNED','PINNED'])
                    select.assert_called_once()

    def test_touch_port_hotplug_retains_selection_and_requires_explicit_replacement(self):
        from g2500_aldl.connection_ui import build_connection
        root=tk.Tk();root.geometry('800x400')
        original=Port('COM3','USB','USB1',1027,24577)
        try:
            with patch('g2500_aldl.connection_ui.inventory'):
                panel=build_connection(root,dict(backend='com',**original.settings()));panel.pack(fill='both',expand=True);root.update()
                panel.render_inventory([original]);root.update()
                panel.render_inventory([]);root.update()
                self.assertIn('disconnected',str(panel.port_list.item('COM3','values')))
                panel.render_inventory([replace(original,serial='OTHER')]);root.update()
                self.assertEqual(panel.values()['com_serial'],'USB1')
                renumbered=replace(original,device='COM12')
                panel.render_inventory([renumbered]);root.update()
                self.assertEqual(panel.values()['com_port'],'COM12')
                cable=SimpleNamespace(device_type=5,serial_number='DIRECT',description='FT232R',opened=False)
                panel.render_inventory([original,renumbered],devices=[cable]);root.update()
                tree=panel.port_list;tree.see('usb:DIRECT');root.update()
                x,y,w,h=tree.bbox('usb:DIRECT')
                tree.event_generate('<ButtonPress-1>',x=x+20,y=y+h//2)
                tree.event_generate('<ButtonRelease-1>',x=x+20,y=y+h//2);root.update()
                self.assertEqual(panel.values()['backend'],'ft232r_d2xx')
                self.assertEqual(panel.values()['serial_number'],'DIRECT')
                self.assertIn('COM3',tree.get_children())
                tree=panel.port_list;tree.see('COM3');root.update()
                x,y,w,h=tree.bbox('COM3')
                tree.event_generate('<ButtonPress-1>',x=x+20,y=y+h//2)
                tree.event_generate('<ButtonRelease-1>',x=x+20,y=y+h//2);root.update()
                self.assertEqual(panel.values()['com_port'],'COM3')
                self.assertEqual(panel.values()['backend'],'com')
        finally:root.destroy()

if __name__=='__main__':unittest.main()
