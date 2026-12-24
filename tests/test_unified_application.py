import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from obd1and2.application import Application, ALDLDisplay
from obd1and2.session import save_config, load_config
from obd1and2.ui import OBD2Display


class UnifiedApplicationTests(unittest.TestCase):
    def test_configured_obd2_opens_focused(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            with patch('g2500_aldl.storage.application_directory',return_value=folder),patch('obd1and2.session.application_directory',return_value=folder),patch('obd1and2.ui.application_directory',return_value=folder):
                save_config(dict(mode='obd2',vehicle='Test',backend='d2xx',usb_serial='DEMO',baudrate=115200,unified_config=1))
                root=tk.Tk();app=Application(root,offline=True)
                try:
                    self.assertEqual(app.ui.page,'Focused')
                    self.assertFalse(app.ui.ecu_bar.winfo_manager())
                finally:app.ui.close();root.mainloop()

    def test_switches_config_in_same_window_after_owner_drains(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            with patch('g2500_aldl.storage.application_directory',return_value=folder), \
                 patch('obd1and2.session.application_directory',return_value=folder), \
                 patch('obd1and2.ui.application_directory',return_value=folder):
                save_config(dict(mode='obd2',vehicle='Test',backend='d2xx',usb_serial='DEMO',baudrate=115200))
                root=tk.Tk();errors=[]
                root.report_callback_exception=lambda cls,error,tb:errors.append(str(error))
                app=Application(root,offline=True);window=root.winfo_id()
                try:
                    self.assertIsInstance(app.ui,OBD2Display)
                    self.assertEqual(app.ui.page,'Config')
                    self.assertIsNone(app.ui.worker)
                    app.ui.ecu = '7E8'
                    app.ui.show('Focused')
                    self.assertFalse(app.ui.ecu_bar.winfo_manager())
                    app.ui.show('Dashboard')
                    self.assertIs(app.ui.pages['Dashboard'].pack_slaves()[0], app.ui.ecu_bar)
                    self.assertEqual(app.ui.ecu, '7E8')
                    previous=app.ui;app.configure('obd1')
                    deadline=time.monotonic()+5
                    while app.transitioning and time.monotonic()<deadline:root.update();time.sleep(.01)
                    self.assertFalse(app.transitioning)
                    self.assertTrue(previous.stop.is_set())
                    self.assertTrue(previous.maps.done.is_set())
                    self.assertIsInstance(app.ui,ALDLDisplay)
                    self.assertIn('Database',app.ui.nav_buttons)
                    self.assertEqual(root.winfo_id(),window)
                    self.assertEqual(app.ui.active_page,'Config')
                    self.assertTrue(app.ui.aldl_chooser.year_list.get_children())
                    self.assertTrue(app.ui.aldl_chooser.ecu_list.get_children())
                    app.ui.show_database()
                    self.assertEqual(app.ui.active_page,'Database')
                    # Browsing a different system never changes the saved selection.
                    self.assertEqual(load_config()['mode'],'obd2')
                    app.configure('obd2')
                    deadline=time.monotonic()+5
                    while app.transitioning and time.monotonic()<deadline:root.update();time.sleep(.01)
                    self.assertIsInstance(app.ui,OBD2Display)
                    self.assertIn('Database',app.ui.pages)
                    self.assertEqual(root.winfo_id(),window)
                    self.assertFalse(errors,errors)
                finally:
                    app.ui.close();root.mainloop()

    def test_new_install_defaults_to_aldl_config(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(load_config(Path(folder)/'missing.toml')['mode'],'obd1')
