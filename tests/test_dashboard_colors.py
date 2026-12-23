import gc
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from g2500_aldl.dashboard_colors import (GREEN,ORANGE,RED,VIOLET,trim_color,
    voltage_color,knock_color,dim_color,fault_color)
from g2500_aldl.configuration import AppConfig,ensure_user_configuration
from g2500_aldl.decoder import DecoderConfig,decode_frame
from van_display import VanDisplay


class DashboardColorTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_trim_voltage_fault_and_knock_rules(self):
        self.assertEqual(trim_color(0),GREEN)
        self.assertEqual(trim_color(-25),'#0080ff')
        self.assertEqual(trim_color(25),ORANGE)
        self.assertNotEqual(trim_color(-5),trim_color(5))
        self.assertEqual(trim_color('—'),'#cccccc')
        self.assertEqual(voltage_color('—','13.8-14.2 V'),'#cccccc')
        for volts,color in ((13.8,GREEN),(14.2,GREEN),(13.3,'#ffff00'),(12.8,ORANGE),(15.2,ORANGE)):
            self.assertEqual(voltage_color(volts,'13.8-14.2 V'),color)
        for current,previous,color in ((10,None,GREEN),(10,10,GREEN),(11,10,ORANGE),
                                       (12,10,RED),(13,10,VIOLET),(20,10,VIOLET),
                                       (0,255,ORANGE),(0,254,RED),(0,253,VIOLET),(0,100,GREEN)):
            self.assertEqual(knock_color(current,previous),color)
        self.assertEqual(fault_color('NONE'),'#ffffff')
        self.assertEqual(fault_color('Waiting for data'),'#ffffff')
        self.assertEqual(fault_color('33: MAP Sensor'),ORANGE)
        self.assertNotEqual(dim_color(ORANGE),ORANGE)

    def test_sample_knock_colors_stay_with_history_on_both_pages(self):
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as directory:
            settings=AppConfig.load(ensure_user_configuration(Path(directory)/'config.toml'))
            ui=VanDisplay(root,settings=settings,offline=True,log_directory=Path(directory)/'logs')
            try:
                root.deiconify();root.update()
                cfg=DecoderConfig(data_standard='a179')
                from dataclasses import replace
                ui.settings=replace(settings,decoder=cfg)
                ui.history.clear();ui.recorded_history=None;ui.last_frame=None
                for index,count in enumerate((10,11,11,13,16)):
                    raw=bytearray(23);raw[7]=24;raw[17]=count
                    sample=decode_frame(raw,cfg)
                    self.assertEqual(sample.knock_count,count)
                    ui.messages.put(('frame',(f'12:00:0{index}',sample,time.monotonic())))
                    ui.poll()
                colors=[entry[6] for entry in ui.history]
                self.assertEqual(colors,[VIOLET,RED,GREEN,ORANGE,GREEN])
                for page in ('Dashboard','Focused'):
                    ui.show_page(page)
                    with patch.object(ui,'text',wraps=ui.text) as text:
                        ui.paint()
                    self.assertEqual([entry[6] for entry in ui.history],colors)
                    labels = [call.args[2] for call in text.call_args_list]
                    self.assertEqual('PROMID' in labels, page == 'Dashboard')
                    # Rendering must use the persisted sample color, not the
                    # newest increment for every historical value.
                    fills=[call.kwargs.get('color') for call in text.call_args_list]
                    for color in (ORANGE,RED,VIOLET):self.assertIn(color,fills)
            finally:ui.close();root.mainloop()
