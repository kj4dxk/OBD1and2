import gc
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from g2500_aldl.decoder import DecoderConfig,decode_frame
from g2500_aldl.maps import ObservedMaps


def sample(idle=True,pn=True,tps=33,rpm=625,speed=0):
    raw=bytearray(23);raw[1:3]=bytes([22,229]);raw[0]=128 if idle else 0
    raw[3]=45;raw[4]=100;raw[5]=speed;raw[6]=110;raw[7]=rpm//25;raw[8]=tps
    raw[16]=16 if pn else 0
    return decode_frame(raw,DecoderConfig(data_standard='a179'))


class IACMapTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_idle_gear_columns_and_return_timer_with_gap_and_restart(self):
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179')
            try:
                store.observe(sample(),0)
                store.observe(sample(pn=False),1)
                idle=store.view('IAC_Idle')[1]
                self.assertEqual(idle,{})  # Neither idle/load episode has settled.
                store.observe(sample(idle=False,tps=60,rpm=1500,speed=20),2)
                self.assertFalse(store.view('IAC_Return')[1])
                store.observe(sample(idle=False,rpm=1000,speed=20),3)
                store.observe(sample(idle=False,rpm=750,speed=10),5)
                returned=store.view('IAC_Return')[1]
                self.assertIn('4,0',returned);self.assertIn('3,1',returned)
                store.observe(sample(idle=False,tps=60,speed=10),6)
                store.observe(sample(idle=False,speed=10),30)  # Gap: no invented timer.
                self.assertEqual(sum(v['count'] for v in store.view('IAC_Return')[1].values()),2)
                store.observe(sample(rpm=0),31)
                self.assertIsNone(store.closed_tps)
            finally:
                store.request_close();self.assertTrue(store.done.wait(4))
            for path in Path(folder).glob('map-*.json'):ObservedMaps.validate(json.loads(path.read_text()))
            loaded=ObservedMaps(folder,'a179')
            try:self.assertEqual(sum(v['count'] for v in loaded.view('IAC_Return')[1].values()),2)
            finally:loaded.request_close();self.assertTrue(loaded.done.wait(4))

    def test_iac_button_has_two_side_by_side_maps_and_other_maps_return(self):
        import tkinter as tk
        from g2500_aldl.map_view import MapView
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179');root=tk.Tk();root.withdraw()
            try:
                store.observe(sample(),0)
                view=MapView(root,store);view.pack();root.update_idletasks()
                view.buttons['IAC'].invoke();root.update_idletasks();view.refresh()
                self.assertEqual(len(view.iac_view.panels),2)
                self.assertTrue(all(p.pack_info()['side']=='left' for p in view.iac_view.panels))
                self.assertFalse(view.area.winfo_manager())
                view.buttons['BLM'].invoke();root.update_idletasks();view.refresh()
                self.assertFalse(view.iac_view.winfo_manager());self.assertEqual(view.area.winfo_manager(),'pack')
            finally:root.destroy();store.request_close();self.assertTrue(store.done.wait(4))
