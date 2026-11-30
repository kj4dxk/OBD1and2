import gc
import math
import tkinter as tk
import unittest
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from g2500_aldl.maps import ObservedMaps,cell_value
from g2500_aldl.map_view import MapView


class O2MapTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_tps_binning_running_filter_and_reload(self):
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179')
            def add(tps,voltage,rpm=1250):
                store.observe(SimpleNamespace(rpm=rpm,map_kpa=65,data_standard='a179',prom_id=5861,
                    tps_percent=tps,oxygen_voltage=voltage,speed_mph=0),0)
            try:
                add(12,.1);add(14,.9);add(100,.8)
                add(12,.8,0);add(-1,.8);add(math.nan,.8)
                cells=store.view('O2_TPS')[1]
                self.assertAlmostEqual(cell_value('O2_TPS',cells['5,2']),.5)
                self.assertEqual(cells['5,2']['count'],2)
                self.assertAlmostEqual(cell_value('O2_TPS',cells['5,19']),.8)
                self.assertEqual(sum(e['count'] for e in cells.values()),3)
            finally:store.request_close();self.assertTrue(store.done.wait(4))
            loaded=ObservedMaps(folder,'a179')
            try:
                self.assertEqual(loaded.view('O2_TPS')[1],cells)
                self.assertFalse(loaded.load_errors)
            finally:loaded.request_close();self.assertTrue(loaded.done.wait(4))

    def test_o2_pair_reuses_existing_pressure_map(self):
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179');root=tk.Tk();root.withdraw()
            try:
                view=MapView(root,store);view.pack();root.update_idletasks()
                view.choose('O2');root.update_idletasks();view.refresh()
                self.assertEqual([p.metric for p in view.o2_view.panels],['O2','O2_TPS'])
                for panel in view.o2_view.panels:
                    self.assertEqual(panel.unit,'V')
                    self.assertEqual(len(panel.legend.find_withtag('legend-value')),5)
                view.choose('TPS');root.update_idletasks()
                self.assertFalse(view.o2_view.winfo_manager())
                view.choose('O2');view.choose('BLM');root.update_idletasks()
                self.assertFalse(view.o2_view.winfo_manager())
                self.assertTrue(view.area.winfo_manager())
            finally:root.destroy();store.request_close();self.assertTrue(store.done.wait(4))
