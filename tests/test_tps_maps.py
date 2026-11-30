import gc
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from g2500_aldl.maps import ObservedMaps,cell_value


class TPSMapTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_online_mean_sample_variation_reload_and_stationary_exclusion(self):
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179')
            def add(tps,speed=10,prom=5861):
                store.observe(SimpleNamespace(rpm=1250,map_kpa=65,data_standard='a179',prom_id=prom,
                    tps_percent=tps,speed_mph=speed,block_learn=128,integrator=128,oxygen_voltage=.5),0)
            try:
                add(10)
                self.assertIsNone(cell_value('TPS_Variation',store.view('TPS_Variation')[1]['5,6']))
                add(14);add(18);add(99,speed=0)
                self.assertEqual(cell_value('TPS_Average',store.view('TPS_Average')[1]['5,6']),14)
                self.assertEqual(cell_value('TPS_Variation',store.view('TPS_Variation')[1]['5,6']),4)
            finally:store.request_close();self.assertTrue(store.done.wait(4))
            loaded=ObservedMaps(folder,'a179')
            try:
                self.assertEqual(cell_value('TPS_Variation',loaded.view('TPS_Variation')[1]['5,6']),4)
                entry=loaded.view('TPS_Average')[1]['5,6'];self.assertEqual(entry['count'],3)
                self.assertFalse(loaded.load_errors)
            finally:loaded.request_close();self.assertTrue(loaded.done.wait(4))

    def test_tps_and_iac_tabs_switch_without_replacing_each_other(self):
        import tkinter as tk
        from g2500_aldl.map_view import MapView
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179');root=tk.Tk();root.withdraw()
            try:
                view=MapView(root,store);view.pack();root.update_idletasks()
                view.buttons['TPS'].invoke();root.update_idletasks();view.refresh()
                self.assertEqual(len(view.tps_view.panels),2)
                self.assertEqual([p.metric for p in view.tps_view.panels],['TPS_Average','TPS_Variation'])
                self.assertTrue(all(p.pack_info()['side']=='left' for p in view.tps_view.panels))
                view.buttons['IAC'].invoke();root.update_idletasks();view.refresh()
                self.assertFalse(view.tps_view.winfo_manager());self.assertTrue(view.iac_view.winfo_manager())
                view.buttons['BLM'].invoke();root.update_idletasks();view.refresh()
                self.assertFalse(view.iac_view.winfo_manager());self.assertTrue(view.area.winfo_manager())
            finally:root.destroy();store.request_close();self.assertTrue(store.done.wait(4))
