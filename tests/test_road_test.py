import tempfile
import unittest
from pathlib import Path

from g2500_aldl.decoder import DecoderConfig, decode_frame
from g2500_aldl.logging_io import format_log_row, log_header
from g2500_aldl.road_test import mark, report, summarize


class RoadTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def log(self, name, blm=128, prom=1, standard='a058'):
        path = self.root / name
        config = DecoderConfig(data_standard=standard)
        with path.open('wb') as f:
            f.write(log_header(config))
            for t, rpm, cross, oxygen in [(0,24,254,20),(2,24,2,200),(3,0,2,100),
                                          (4,24,30,100),(12,0,30,100)]:
                raw = bytearray(len(config.fields))
                raw[1], raw[7], raw[10], raw[14], raw[18], raw[19] = prom,rpm,oxygen,128,blm,cross
                f.write(format_log_row(decode_frame(bytes(raw),config),t))
        return path

    def test_wrap_gaps_and_stops(self):
        data = summarize(self.log('one.txt'))
        self.assertEqual(data['crosses'],20)
        self.assertAlmostEqual(data['lean'],100/3)
        self.assertAlmostEqual(data['rich'],100/3)
        self.assertEqual(data['stop_count'],1)
        self.assertIn('600 rpm',data['stops'][0])
        self.assertEqual(data['cells'].count(None),15)

    def test_bookmark_reference_and_drift(self):
        one, two = self.log('one.txt'), self.log('two.txt',134)
        mark(two,'Stumble',2)
        report(one,save=True)
        text = report(two,one)
        self.assertIn('Stumble',text)
        self.assertEqual(text.count('+6.0 *'),2)
        self.assertIn('PROM changed',report(self.log('three.txt',prom=2)))

    def test_van_rejected(self):
        with self.assertRaises(ValueError):
            report(self.log('van.txt',standard='a179'),save=True)
        self.assertFalse((self.root/'A058-baseline.json').exists())
