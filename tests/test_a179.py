from pathlib import Path
import tempfile
import unittest

from g2500_aldl import DecoderConfig, decode_frame
from g2500_aldl.a179 import COOLANT_TABLE
from g2500_aldl.configuration import AppConfig
from g2500_aldl.logging_io import WinALDLLogger
from g2500_aldl.logs import read_winaldl_log, validate_winaldl_log


class A179Tests(unittest.TestCase):
    def test_published_conversions(self):
        cfg=DecoderConfig(data_standard='a179')
        raw=bytearray(23)
        raw[6]=255;raw[8]=255;raw[10]=226;raw[22]=255;raw[21]=60
        s=decode_frame(raw,cfg)
        self.assertEqual(s.map_voltage,5)
        self.assertEqual(s.tps_voltage,5)
        self.assertEqual(s.oxygen_voltage,1)
        self.assertEqual(s.scaled_tps_percent,100)
        self.assertEqual(s.idle_rpm,750)
        for count,temp in COOLANT_TABLE:
            raw[4]=count
            s=decode_frame(raw,cfg)
            self.assertAlmostEqual(s.coolant_c,temp)
            self.assertAlmostEqual(s.coolant_f,temp*1.8+32,places=3)

    def test_interpolation_and_reserved_codes(self):
        raw=bytearray(23);raw[4]=77
        s=decode_frame(raw,DecoderConfig(data_standard='a179'))
        self.assertAlmostEqual(s.coolant_c,75-25/9,places=4)
        for index,bit,code in [(11,1,23),(12,6,31),(12,7,25)]:
            raw=bytearray(23);raw[index]=1<<bit
            dtc=decode_frame(raw).trouble_codes[0]
            self.assertEqual(dtc.code,code)
            self.assertTrue(dtc.reserved)
        flags={(f.register,f.bit):f.label for f in s.flags}
        self.assertIn('0=first time, 1=regular',flags['MW2',6])
        self.assertIn('overspeed',flags['MCU2IO',2])
        self.assertIn('Not used',flags['MCU2IO',6])

    def test_new_a179_log_metadata_round_trip(self):
        cfg=DecoderConfig(.60,4.8,'a179')
        raw=bytearray(range(23));raw[4]=81;raw[10]=226;raw[14]=128
        snapshot=decode_frame(raw,cfg)
        with tempfile.TemporaryDirectory() as directory:
            logger=WinALDLLogger(directory,decoder_config=cfg)
            logger.submit(snapshot)
            self.assertTrue(logger.close(5))
            path=Path(logger.status()['path'])
            self.assertTrue(path.with_suffix('.meta.toml').exists())
            replay=list(read_winaldl_log(path))
            self.assertEqual(replay[0].snapshot,snapshot)
            result=validate_winaldl_log(path)
            self.assertEqual(result.mismatch_counts['us'],0)
            self.assertEqual(result.comparisons['us'],64)
            header=path.read_text().splitlines()[0]
            self.assertIn('OF3 governor overspeed',header)
            self.assertNotIn('A/C Disabled',header)
