import gc
import math
from tempfile import TemporaryDirectory
import unittest
from g2500_aldl.recent_average import RecentAverages,weighted_value
from g2500_aldl.maps import ObservedMaps,cell_value
from tests.test_iac_maps import sample


class RecentMapTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_half_life_hard_cutoff_and_fresh_visit(self):
        average=RecentAverages();key=('a179',5861,'TPS_Average')
        average.add(key,'0,0',0,0)
        entry=average.add(key,'0,0',100,3)
        self.assertAlmostEqual(entry['mean'],100/1.5)
        self.assertAlmostEqual(weighted_value('TPS_Variation',entry),math.sqrt(5000))
        for t in range(4,21):entry=average.add(key,'0,0',100,t)
        self.assertEqual(entry['count'],16)
        self.assertAlmostEqual(entry['mean'],100)  # Old zero has completely expired.
        fresh=average.add(key,'0,0',20,31)
        self.assertEqual(fresh['count'],1);self.assertEqual(fresh['mean'],20)
        self.assertIsNone(weighted_value('TPS_Variation',fresh))

    def test_saved_cells_held_then_replaced_without_blending_on_restart(self):
        with TemporaryDirectory() as directory:
            store=ObservedMaps(directory,'a179')
            try:
                store.observe(sample(),0)
                store.observe(sample(rpm=1250),1)
            finally:store.request_close();self.assertTrue(store.done.wait(4))
            loaded=ObservedMaps(directory,'a179')
            try:
                before=loaded.view('BLM')[1]
                loaded.observe(sample(),2)
                after=loaded.view('BLM')[1]
                first=next(k for k in after if k.startswith('2,'))
                other=next(k for k in after if k.startswith('5,'))
                self.assertEqual(after[first]['count'],1)
                self.assertEqual(after[other],before[other])
                self.assertFalse(loaded.load_errors)
            finally:loaded.request_close();self.assertTrue(loaded.done.wait(4))

    def test_idle_settling_load_and_rpm_transient_gates(self):
        with TemporaryDirectory() as directory:
            store=ObservedMaps(directory,'a179')
            try:
                for t in range(5):store.observe(sample(),t)
                self.assertEqual(store.view('IAC_Idle')[1],{})
                store.observe(sample(),5)
                pn=store.view('IAC_Idle')[1]
                self.assertEqual(sum(e['count'] for e in pn.values()),1)
                for t in range(6,11):store.observe(sample(pn=False),t)
                self.assertEqual(store.view('IAC_Idle')[1],pn)
                store.observe(sample(pn=False),11)
                self.assertEqual({k.split(',')[1] for k in store.view('IAC_Idle')[1]},{'0','1'})
                previous=store.view('IAC_Idle')[1]
                store.observe(sample(pn=False,rpm=1000),12)
                for t in range(13,18):store.observe(sample(pn=False),t)
                self.assertEqual(store.view('IAC_Idle')[1],previous)
                store.observe(sample(pn=False),18)
                self.assertEqual(sum(e['count'] for k,e in store.view('IAC_Idle')[1].items() if k.endswith(',1')),1)
            finally:store.request_close();self.assertTrue(store.done.wait(4))

    def test_return_event_replaces_visited_cell_and_preserves_other_cells(self):
        with TemporaryDirectory() as directory:
            store=ObservedMaps(directory,'a179')
            try:
                for t,s in enumerate((sample(),sample(idle=False,tps=60,rpm=1500,speed=20),
                                      sample(idle=False,rpm=1000,speed=20),sample(idle=False,rpm=750,speed=10))):store.observe(s,t)
                before=store.view('IAC_Return')[1]
                store.observe(sample(idle=False,tps=60,rpm=1500,speed=20),4)
                from g2500_aldl.decoder import decode_frame,DecoderConfig
                raw=bytearray(sample(idle=False,rpm=1000,speed=20).raw);raw[3]=90
                store.observe(decode_frame(raw,DecoderConfig(data_standard='a179')),5)
                after=store.view('IAC_Return')[1]
                self.assertEqual(cell_value('IAC_Return',after['4,0']),90)
                self.assertEqual(after['3,0'],before['3,0'])
            finally:store.request_close();self.assertTrue(store.done.wait(4))
