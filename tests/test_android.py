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
                restored = json.loads(mobile.restore(path))
                self.assertEqual(restored["codes"], mobile.display(reference)["codes"])
                self.assertEqual(restored["frames"], 4)
                self.assertEqual(restored["dtcs"], packet["dtcs"])
                replay = mobile.Replay(path)
                frames = [json.loads(replay.advance()) for _ in range(4)]
                self.assertEqual([f["delay"] for f in frames], [0, 1500, 1500, 1500])
                self.assertEqual(replay.advance(), "")
                replay.close()
            self.assertEqual(len(list(Path(folder).glob('*_LOG.txt'))), 2)

    def test_advisor_and_silent_cable(self):
        for length in (20, 23):
            with self.subTest(length=length), tempfile.TemporaryDirectory() as folder:
                session = mobile.Session(folder)
                raw = bytes(json.loads(mobile.sample(length))['octets'])
                for i in range(4):
                    frame = json.loads(session.feed(encode(raw), i * 1.5))
                path = Path(folder) / frame['log']
                original = path.read_bytes()
                for t in (5, 11, 20):
                    self.assertNotIn('rpm', json.loads(session.feed([], t)))
                self.assertEqual(original, path.read_bytes())
                self.assertEqual(len(list(Path(folder).iterdir())), 1)
                result = json.loads(mobile.advisor(path))
                self.assertIn(frame['stream'], result['prompt'])
                self.assertNotIn(path.name, result['prompt'])
                self.assertNotIn(frame['raw'], result['prompt'])
                self.assertIn('Idle pattern check needs', result['report'])
                self.assertEqual('Estimated stumble' in result['report'], length == 20)

    def test_idle_neighbors(self):
        samples = [(i, (600, 35, 25, 14)) for i in range(30)]
        self.assertIn('No isolated', mobile.idle_outliers(samples))
        samples.append((31, (1000, 60, 40, 12)))
        self.assertIn('31.0 s', mobile.idle_outliers(samples))

    def test_fault_history_and_profile_isolation(self):
        history = mobile.Diagnostics()
        raw = bytearray(20)
        raw[12] = 64
        snap = decode_frame(bytes(raw),mobile.config(20))
        history.observe(snap)
        self.assertIn('31 Governor failure', mobile.display(snap,history)['codes'])
        raw[12] = 0
        snap = decode_frame(bytes(raw),mobile.config(20))
        history.observe(snap)
        view = mobile.display(snap,history)
        self.assertEqual(view['codes'],[])
        self.assertEqual(view['dtcs'][0][3:5],[False,1])
        raw[1] = 1
        snap = decode_frame(bytes(raw),mobile.config(20))
        history.observe(snap)
        self.assertFalse(any(r[4] for r in mobile.display(snap,history)['dtcs']))
        raw[12] = 64
        snap = decode_frame(bytes(raw)+bytes(3),mobile.config(23))
        history.observe(snap)
        self.assertFalse(mobile.display(snap,history)['codes'])

    def test_all_aldl_dtc_bits(self):
        for size in (20,23):
            for bit in range(24):
                raw = bytearray(size)
                raw[11+bit//8] = 1 << (bit%8)
                snap = decode_frame(bytes(raw),mobile.config(size))
                view = mobile.display(snap)
                self.assertEqual([int(r[0]) for r in view['dtcs'] if r[3]],
                                 [t.code for t in snap.trouble_codes if not t.reserved])

    def test_obdlink_sample(self):
        module_spec = importlib.util.spec_from_file_location(
            "obd_mobile", Path(mobile.__file__).with_name("obd_mobile.py"))
        obd = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(obd)
        sample = json.loads(obd.sample())
        self.assertEqual(sample["codes"], ["P0133 Stored", "P0300 Pending"])
        self.assertEqual(sample["rpm"], 1600)
        self.assertEqual(sample["unread"], [])
        self.assertTrue(sample["flags"][0][2])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'sample_OBD2.jsonl'
            p.write_text(json.dumps(sample)+'\n')
            replay=mobile.Replay(p)
            self.assertEqual(json.loads(replay.advance())['codes'], sample['codes'])
            replay.close()

            from obd1and2.session import newest_recording
            source = Path(tmp)/'20261231_120000_000001_OBD2.jsonl'
            dest = Path(tmp)/'OBD2_20261231_120000_000001_LOG.jsonl'
            sample.pop('utc', None)
            source.write_text(json.dumps(sample)+'\n')
            obd.windows_export(source, dest)
            saved, pids = newest_recording(tmp)
            self.assertEqual(saved, dest)
            self.assertEqual(pids['7E8', 12]['value'], 1600)
            self.assertIn('P0133', dest.read_text())

    def test_startup_example_is_not_a_recording(self):
        with tempfile.TemporaryDirectory() as folder:
            view = json.loads(mobile.startup(folder))
            self.assertTrue(view['example'])
            self.assertEqual((view['stream'], view['rpm'], view['frames']), ('A179', 550, 4))
            self.assertEqual(view['codes'], [])
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_import_survives_bad_log_and_yields_to_newer_live_data(self):
        import os
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'input.txt'
            cfg = DecoderConfig(data_standard='a058')
            raw = bytearray(20)
            raw[7] = 30
            source.write_bytes(mobile.log_header(cfg) + mobile.format_log_row(decode_frame(raw,cfg), 0))
            mobile.install_history(root, source)
            source.write_text('bad')
            with self.assertRaises(ValueError):
                mobile.install_history(root, source)
            (root/'broken_LOG.txt').write_text('bad')
            (root/'bad_OBD2.jsonl').write_text('{')
            restored = json.loads(mobile.startup(root))
            self.assertEqual(restored['rpm'],750)
            self.assertNotIn('example',restored)
            os.utime(root/'startup-history.txt',(100,100))
            mobile.Session(root).record(decode_frame(bytes(23),mobile.config(23)),10)
            self.assertEqual(json.loads(mobile.startup(root))['stream'],'A179')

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
