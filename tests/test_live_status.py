import unittest

from g2500_aldl.live_status import live_status


class LiveStatusTests(unittest.TestCase):
    def test_other_ftdi_is_present_not_usb_missing(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from g2500_aldl.live_status import missing_ftdi_status
        from g2500_aldl.connections import Port
        with patch('g2500_aldl.connections.available_ports',return_value=(Port('COM6'),)):
            text=missing_ftdi_status([SimpleNamespace(device_type=5,serial_number='NEW')],'OLD')
        self.assertIn('OLD UNAVAILABLE',text)
        self.assertIn('USB present: NEW',text)
        self.assertIn('COM6',text)
        self.assertNotIn('USB MISSING',text)

    def test_missing_hardware_status_from_receiver(self):
        from dataclasses import replace
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import queue
        import threading
        from g2500_aldl.configuration import AppConfig,ensure_user_configuration
        from van_display import receive
        with TemporaryDirectory() as directory:
            cfg=AppConfig.load(ensure_user_configuration(Path(directory)/'config.toml'))
            for backend,expected in [('com','NO COM PORTS'),('ft232r_d2xx','FT232R USB MISSING | NO COM PORTS')]:
                stop=threading.Event()
                messages=queue.Queue()
                with patch('g2500_aldl.connections.available_ports',return_value=()),patch('van_display.D2XXAPI') as api,patch.object(stop,'wait',side_effect=lambda delay:stop.set()):
                    api.return_value.list_devices.return_value=[]
                    receive(stop,messages,None,settings=replace(cfg,backend=backend))
                statuses=[]
                while not messages.empty():
                    kind,value=messages.get()
                    if kind=='status':statuses.append(value)
                self.assertTrue(any(expected in text for text in statuses),statuses)

    def test_silent_usb_removal_is_detected_and_reason_survives_retries(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        from dataclasses import replace
        from unittest.mock import patch
        import queue,threading,itertools
        from g2500_aldl.configuration import AppConfig,ensure_user_configuration
        from van_display import receive
        stop=threading.Event();messages=queue.Queue();waits=[]
        def retry(delay):
            waits.append(delay)
            if len(waits)==3:stop.set()
        class Reader:
            def __init__(self,config):pass
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read_events(self):return []  # Driver does not raise on unplug.
            def verify_connected(self):raise OSError('FT232R USB MISSING | NO COM PORTS')
        with TemporaryDirectory() as directory:
            cfg=replace(AppConfig.load(ensure_user_configuration(Path(directory)/'config.toml')),serial_number='TEST')
            with patch('van_display.D2XXAPI') as api,patch('van_display.D2XXReader',Reader),patch('van_display.time.monotonic',side_effect=itertools.count(0,3)),patch('g2500_aldl.connections.available_ports',return_value=()),patch.object(stop,'wait',side_effect=retry):
                api.return_value.list_devices.side_effect=[[SimpleNamespace(device_type=5,serial_number='TEST')],[],[],[]]
                receive(stop,messages,None,settings=cfg)
        statuses=[]
        while not messages.empty():
            kind,value=messages.get()
            if kind=='status':statuses.append(value)
        self.assertEqual(len(waits),3)
        self.assertTrue(all('FT232R USB MISSING | NO COM PORTS' in s for s in statuses[1:]),statuses)

    def test_disconnected_overrides_previous_running_sample(self):
        self.assertEqual(live_status('NO FT232R USB ADAPTER',False,99,100,850),
                         'NO FT232R USB ADAPTER')

    def test_serial_open_without_valid_frames(self):
        self.assertIn('USB FTDI connected',live_status('',True,None,100))
        self.assertIn('NO ECU DATA',live_status('',True,None,100))
        self.assertIn('COM adapter open',live_status('',True,None,100,backend='com'))

    def test_live_engine_states(self):
        self.assertIn('ENGINE RUNNING',live_status('',True,99,100,650))
        self.assertIn('ENGINE STOPPED',live_status('',True,99,100,0))

    def test_stale_data_never_claims_engine_stopped_or_running(self):
        text=live_status('',True,90,100,0)
        self.assertIn('NO DATA FLOW',text)
        self.assertIn('engine state unknown',text)

    def test_recording_is_not_live_engine_state(self):
        text=live_status('',True,None,100,850,recorded=True)
        self.assertIn('NO ECU DATA',text)
        self.assertIn('recorded values',text)
        self.assertNotIn('ENGINE RUNNING',text)
