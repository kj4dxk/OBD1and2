from pathlib import Path
import tempfile
import time
import unittest

from g2500_aldl.decoder import DecoderConfig,decode_frame
from g2500_aldl.gauge_history import GaugeHistory
from g2500_aldl.logging_io import HEADER_BYTES,format_log_row


def sample(rpm,blm=128,prom=5861,config=None):
    raw=bytearray(23);raw[1:3]=prom.to_bytes(2,'big');raw[7]=rpm//25
    raw[15]=120;raw[18]=blm;raw[9]=128
    config=config or DecoderConfig(data_standard='a179')
    return decode_frame(raw[:config.frame_length],config)


def wait_for(predicate):
    end=time.monotonic()+3
    while time.monotonic()<end:
        if predicate():return
        time.sleep(.01)
    raise AssertionError('Historical gauge ranges did not update')


class GaugeHistoryTests(unittest.TestCase):
    def test_all_logs_prom_isolation_fuel_percent_and_partial_bad_rows(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);cfg=DecoderConfig(data_standard='a179')
            low,peak,other=sample(0,112),sample(4225,139),sample(6000,250,prom=1234)
            first=root/'20261130_100915_LOG.txt'
            first.write_bytes(HEADER_BYTES+format_log_row(low,0)+b'bad complete row\n'+format_log_row(peak,1.4))
            second=root/'20261223_194730_LOG.txt';second.write_bytes(HEADER_BYTES+format_log_row(other,0))
            future=sample(4500,128);tail=format_log_row(future,2.8)
            with first.open('ab') as f:f.write(tail[:30])
            original=first.read_bytes()
            history=GaugeHistory(root,cfg,interval=.03)
            try:
                wait_for(lambda:history.status()['files']==2)
                limits=history.ranges(peak)
                self.assertEqual(limits['RPM'],(0,4225))
                self.assertEqual(limits['BLM'],(-12.5,8.59375))
                self.assertEqual(history.ranges(other)['RPM'],(6000,6000))
                self.assertEqual(first.read_bytes(),original)
                with first.open('ab') as f:f.write(tail[30:])
                wait_for(lambda:history.ranges(peak)['RPM'][1]==4500)
                history.observe(sample(4750,100))
                self.assertEqual(history.ranges(peak)['RPM'],(0,4750))
                self.assertEqual(history.ranges(peak)['BLM'][0],-21.875)
                self.assertEqual(history.ranges(sample(1000,prom=777)),{})
                self.assertEqual(history.ranges(None),{})
            finally:self.assertTrue(history.close())

    def test_incompatible_sidecar_and_other_family_do_not_contribute(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);path=root/'20261130_100915_LOG.txt'
            path.write_bytes(HEADER_BYTES+format_log_row(sample(6000),0))
            path.with_suffix('.meta.toml').write_text('[decoder]\ndata_standard="a058"\n')
            history=GaugeHistory(root,DecoderConfig(data_standard='a179'),interval=.03)
            try:
                history.observe(sample(1000))
                time.sleep(.08)
                history.observe(sample(6000,config=DecoderConfig(data_standard='a058')))
                self.assertEqual(history.ranges(sample(1000))['RPM'],(1000,1000))
            finally:self.assertTrue(history.close())
