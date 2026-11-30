import gc
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from g2500_aldl.connection_offer import replacement_offer,offer_available
from g2500_aldl.connections import Port
from g2500_aldl.ftdi import FTDIDevice
from g2500_aldl.configuration import AppConfig,ensure_user_configuration,read_toml
from g2500_aldl.selection import save_selection
from g2500_aldl.vehicle_catalog import APPLICATIONS
from van_display import VanDisplay


def cable(serial='NEW',opened=False):
    return FTDIDevice(0,int(opened),5,0x04036001,0,serial,'FT232R')


class ConnectionOfferTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_one_physical_ftdi_two_paths_and_no_ambiguous_offers(self):
        with tempfile.TemporaryDirectory() as directory:
            settings=replace(AppConfig.load(ensure_user_configuration(Path(directory)/'config.toml')),serial_number='OLD')
            port=Port('COM6','FTDI','NEWA',1027,24577)
            self.assertEqual(replacement_offer(settings,[port],[cable()]).transport,
                             dict(backend='ft232r_d2xx',serial_number='NEW'))
            com_settings=replace(settings,backend='com',com_port='COM1',com_serial='OLD',com_vid=1027,com_pid=24577)
            self.assertEqual(replacement_offer(com_settings,[port],[cable()]).transport['com_port'],'COM6')
            self.assertEqual(replacement_offer(settings,[Port('COM9','Other')],[]).transport['backend'],'com')
            for ports,devices in (([],[]),([port,Port('COM9')],[cable()]),
                                  ([port],[cable(),cable('SECOND')]),([port],[cable(opened=True)]),
                                  ([],[FTDIDevice(0,1,3,0,0,'','')]),
                                  ([port],[cable('OLD')])):
                self.assertIsNone(replacement_offer(settings,ports,devices))
            self.assertIsNone(replacement_offer(replace(com_settings,**port.settings()),[port],[cable()]))

    def test_button_requires_click_rechecks_and_preserves_vehicle(self):
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as directory:
            path=ensure_user_configuration(Path(directory)/'config.toml')
            application=next(a for a in APPLICATIONS if 'G2500 Vandura' in a.description)
            save_selection(application,path,transport=dict(backend='ft232r_d2xx',serial_number='OLD'))
            settings=AppConfig.load(path)
            ui=VanDisplay(root,settings=settings,offline=True,log_directory=Path(directory)/'logs')
            try:
                root.deiconify();root.update()
                before=path.read_bytes()
                ui.update_connection_offer([],devices=[cable()]);root.update()
                self.assertEqual(ui.connect_button.cget('text'),'Connect')
                self.assertEqual(ui.connection_notice.winfo_manager(),'pack')
                self.assertEqual(path.read_bytes(),before)
                # Keep the target through slow/missing/ambiguous inventory,
                # including beyond the old 3.5-second expiry.
                expected=ui.connection_offer
                ui.offer_seen=time.monotonic()-60;ui.poll();root.update()
                self.assertEqual(ui.connection_notice.winfo_manager(),'pack')
                ui.update_connection_offer([],error='Transient enumeration failure');root.update()
                self.assertEqual(ui.connection_offer,expected)
                ui.update_connection_offer([],devices=[FTDIDevice(0,1,3,0,0,'','')]);root.update()
                self.assertEqual(ui.connection_offer,expected)
                self.assertEqual(ui.connection_notice.winfo_manager(),'pack')
                self.assertTrue(offer_available(settings,expected,[],[cable(),cable('SECOND')]))
                self.assertFalse(offer_available(settings,expected,[],[cable('SECOND')]))
                self.assertFalse(offer_available(settings,expected,[],[cable(opened=True)]))
                # A changed/unplugged candidate is not saved when clicked.
                with patch('van_display.D2XXAPI') as api,patch('g2500_aldl.connections.available_ports',return_value=[]):
                    api.return_value.list_devices.return_value=[]
                    ui.connect_button.invoke()
                    deadline=time.monotonic()+2
                    while ui.offer_checking and time.monotonic()<deadline:root.update();time.sleep(.01)
                self.assertEqual(path.read_bytes(),before)
                self.assertEqual(ui.connection_notice.winfo_manager(),'pack')
                self.assertEqual(ui.connect_button.cget('state'),'normal')
                ui.update_connection_offer([],devices=[cable()]);root.update()
                with patch('van_display.D2XXAPI') as api,patch('g2500_aldl.connections.available_ports',return_value=[]),patch('g2500_aldl.configuration.default_config_path',return_value=path),patch('g2500_aldl.selection.default_config_path',return_value=path),patch.object(ui,'apply_vehicle') as apply:
                    api.return_value.list_devices.return_value=[cable()]
                    ui.connect_button.invoke()
                    deadline=time.monotonic()+2
                    while not apply.called and time.monotonic()<deadline:root.update();time.sleep(.01)
                    apply.assert_called_once_with(application)
                saved=AppConfig.load(path)
                self.assertEqual(saved.serial_number,'NEW');self.assertEqual(saved.vehicle,settings.vehicle)
                ui.link_connected=True;ui.update_connection_offer([],devices=[cable()]);root.update()
                self.assertFalse(ui.connection_notice.winfo_manager())
            finally:ui.close();root.mainloop()
