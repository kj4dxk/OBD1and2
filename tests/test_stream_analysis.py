import tempfile
import time
import tkinter as tk
import unittest

from g2500_aldl.decoder import DecoderConfig, decode_frame
from g2500_aldl.map_view import MapView
from g2500_aldl.maps import ObservedMaps
from g2500_aldl.stream_analysis import ASDU, StreamAnalysis, field_times, fuel_cell


def frame(count=0, ref=False, rpm=800, blm=128, closed=True, prom=1, standard='a179'):
    config = DecoderConfig(data_standard=standard)
    raw = bytearray(config.frame_length)
    raw[0] = 4 if ref else 0
    raw[1:3] = prom.to_bytes(2, 'big')
    raw[6],raw[7] = 98, rpm//25
    raw[14],raw[18],raw[19] = 128 if closed else 0, blm, count
    return decode_frame(raw, config)


class StreamTests(unittest.TestCase):
    def test_timing(self):
        for size, period in [(20,1.18125),(23,1.35)]:
            t = field_times(10,size)
            self.assertEqual(len(t),size)
            self.assertAlmostEqual(10-t[0],period)
            self.assertAlmostEqual(t[18]-t[7],.61875)
            self.assertAlmostEqual(t[18]-t[6],.675)

    def test_wrap_and_resets(self):
        a = StreamAnalysis()
        a.observe(frame(254),10)
        a.observe(frame(2,True),11.4)
        self.assertAlmostEqual(a.rate,4/1.4)
        self.assertEqual(list(a.refs),[(1,False),(1,True)])
        for sample,t in [(frame(3),16),(frame(4,prom=2),17.4),
                         (frame(5,rpm=0),18.8),(frame(6),20.2),(frame(7),20.2)]:
            a.observe(sample,t)
            self.assertIsNone(a.rate)
        a.reset()
        self.assertIsNone(a.last)

    def test_prior_blm_only_when_stable(self):
        a = StreamAnalysis()
        a.observe(frame(blm=135),1)
        self.assertFalse(a.cells)
        a.observe(frame(blm=120),2.35)
        self.assertEqual(a.cells[a.updated],(135,1))
        a.observe(frame(rpm=950),3.7)
        a.observe(frame(rpm=950,closed=False),5.05)
        self.assertEqual(sum(n for _,n in a.cells.values()),1)
        a.observe(frame(standard='a058',prom=0x24f5),6.4)
        self.assertFalse(a.cells)

    def test_asdu_hysteresis_and_other_proms(self):
        self.assertEqual(fuel_cell(ASDU,750,40,26),(0,1))
        self.assertEqual(fuel_cell(ASDU,825,40,26,(0,0)),(0,0))
        self.assertEqual(fuel_cell(ASDU,850,40,26,(0,0)),(0,1))
        self.assertEqual(fuel_cell(ASDU,850,40,44,(0,1)),(0,1))
        self.assertEqual(fuel_cell(ASDU,850,40,52,(0,1)),(1,1))
        self.assertEqual(fuel_cell(('a179',0x24f5),850,40,26),(1,0))

    def test_ref_window_and_legacy(self):
        a = StreamAnalysis()
        for i in range(33):
            a.observe(frame(i, i<3),1.35*i)
        self.assertEqual(len(a.refs),30)
        self.assertFalse(any(on for _,on in a.refs))
        a.observe(frame(standard='winaldl'),46)
        self.assertIsNone(a.last)

    def test_session_ref_counts_outlive_window_and_exclude_stops(self):
        for standard in ('a179', 'a058'):
            a = StreamAnalysis()
            for i in range(31):
                a.observe(frame(ref=i == 0, rpm=975, standard=standard), 1.3*i)
            self.assertFalse(any(on for _, on in a.refs))
            before = a.read()[-1]
            a.observe(frame(ref=True, rpm=1000, standard=standard), 60)
            self.assertEqual(before, {1: (1,31)})
            self.assertEqual(list(a.refs), [(2,True)])
            a.observe(frame(ref=True, rpm=0, standard=standard), 61.3)
            self.assertFalse(a.refs)
            self.assertEqual(a.ref_counts, {1: (1,31), 2: (1,1)})
            a.observe(frame(prom=2, standard=standard), 62.6)
            self.assertEqual(a.ref_counts, {1: (0,1)})
            a.reset()
            self.assertFalse(a.ref_counts)

    def test_view_and_reconnect(self):
        root = tk.Tk()
        root.withdraw()
        try:
            with tempfile.TemporaryDirectory() as folder:
                store = ObservedMaps(folder,'a179')
                try:
                    view = MapView(root,store)
                    view.choose('ALDL')
                    now = time.monotonic()
                    store.observe(frame(1),now-1.4)
                    store.observe(frame(8,True),now)
                    view.refresh()
                    text = ' '.join(view.canvas.itemcget(i,'text') for i in view.canvas.find_all()
                                    if view.canvas.type(i)=='text')
                    for token in ('5.00/s','50%', 'Session', '50.0%  1/2', 'SCALED_TPS','+675.00','n=1'):
                        self.assertIn(token,text)
                    view.choose('O2')
                    view.choose('ALDL')
                    view.choose('BLM')
                    store.reset_transients()
                    self.assertIsNone(store.stream.last)
                finally:
                    store.request_close()
                    store.done.wait(5)
        finally:
            root.destroy()
