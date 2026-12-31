"""Exercise the Android bridge against the same core used by Windows."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from g2500_aldl.decoder import DecoderConfig, decode_frame
from g2500_aldl.logs import read_winaldl_log

spec = importlib.util.spec_from_file_location(
    'mobile', Path(__file__).resolve().parents[1] / 'android/src/main/python/mobile.py')
mobile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mobile)


def encode(data):
    samples = [0] * 12
    for byte in data:
        samples.append(16)
        samples.extend(0 if byte & (128 >> bit) else 16 for bit in range(8))
    return samples + [0] * 12


class MobileTest(unittest.TestCase):
    def test_pickup_comparison_only(self):
        data = json.loads(mobile.sample(20))
        self.assertEqual(data["notes"]["rpm"], "Idle 550-650 RPM")
        self.assertEqual(data["notes"]["throttle"], "0.55 V")
        self.assertEqual(data["tpsColor"], "#39ff14")
        self.assertNotIn("notes", json.loads(mobile.sample(23)))

    def test_both_profiles_and_log_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            session = mobile.Session(folder)
            for length, profile in [(20, 'a058'), (23, 'a179')]:
                payload = bytes(range(length))
                # Include signed Java bytes and split frames across USB reads.
                data = [v - 128 for v in encode(payload)]
                session.reset()
                for i in range(4):
                    for chunk in (data[:17], data[17:]):
                        packet = json.loads(session.feed(chunk, i * 1.5))
                    if i < 2:
                        self.assertNotIn('rpm', packet)
                cfg = DecoderConfig(data_standard=profile)
                reference = decode_frame(payload, cfg)
                self.assertEqual(packet['rpm'], reference.rpm)
                self.assertEqual(packet['stream'], profile.upper())
                self.assertEqual(packet['hz'], 0.67)
                path = Path(folder) / packet['log']
                rows = list(read_winaldl_log(path, cfg))
                self.assertEqual([r.time_seconds for r in rows], [0, 1.5, 3, 4.5])
                self.assertEqual(rows[-1].snapshot, reference)
                self.assertEqual(json.loads(mobile.restore(path)), mobile.display(reference))
                replay = mobile.Replay(path)
                frames = [json.loads(replay.advance()) for _ in range(4)]
                self.assertEqual([f["delay"] for f in frames], [0, 1500, 1500, 1500])
                self.assertEqual(replay.advance(), "")
                replay.close()
            self.assertEqual(len(list(Path(folder).glob('*_LOG.txt'))), 2)

    def test_gap_resets_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            session = mobile.Session(folder)
            for t in [0, 1, 9, 10]:
                self.assertNotIn('rpm', json.loads(session.feed(encode(bytes(23)), t)))
            self.assertEqual(mobile.previous(folder), '')
            self.assertIn('rpm', json.loads(session.feed(encode(bytes(23)), 11)))

    def test_sample_and_invalid_log(self):
        self.assertEqual(json.loads(mobile.sample(23))['rpm'], 550)
        self.assertEqual(json.loads(mobile.sample(20))['stream'], 'A058')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'invalid.txt'
            path.write_text('Time\tWrong\n0\t0\n')
            with self.assertRaises(ValueError):
                mobile.restore(path)
