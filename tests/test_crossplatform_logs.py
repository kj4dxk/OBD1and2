import json
import tempfile
import unittest
from pathlib import Path

from android.src.main.python.mobile import Replay, sample
from g2500_aldl.decoder import DecoderConfig, decode_frame
from g2500_aldl.logging_io import log_header, format_log_row
from g2500_aldl.log_bundle import export_bundle, unpack_bundle
from obd1and2.advisor import analyze
from obd1and2.log_reader import read_obd2
from obd1and2.session import newest_recording


class CrossPlatformLogTests(unittest.TestCase):
    def test_aldl_bundles_replay_both_profiles_and_keep_metadata(self):
        for length,standard in ((20,'a058'),(23,'a179')):
            with self.subTest(standard=standard), tempfile.TemporaryDirectory() as folder:
                root=Path(folder);cfg=DecoderConfig(data_standard=standard,tps_min_voltage=.6)
                raw=bytes(json.loads(sample(length))['octets']);snapshot=decode_frame(raw,cfg)
                log=root/'20250101_000000_LOG.txt'
                log.write_bytes(log_header(cfg)+format_log_row(snapshot,1.5))
                log.with_suffix('.meta.toml').write_text(
                    f'[decoder]\ndata_standard = "{standard}"\ntps_min_voltage = 0.6\ntps_max_voltage = 4.6\n',encoding='utf-8')
                log.with_suffix('.marks.jsonl').write_text('{"event":"test"}\n',encoding='utf-8')
                bundle=root/'portable.aldl';export_bundle(log,bundle)
                replay=Replay(bundle);frame=json.loads(replay.advance());replay.close()
                self.assertEqual(frame['stream'],standard.upper());self.assertEqual(frame['rpm'],snapshot.rpm)
                extracted=root/'extracted';extracted.mkdir();restored=unpack_bundle(bundle,extracted)
                self.assertEqual(restored.read_bytes(),log.read_bytes())
                self.assertEqual(restored.with_suffix('.meta.toml').read_bytes(),log.with_suffix('.meta.toml').read_bytes())
                self.assertTrue(restored.with_suffix('.marks.jsonl').is_file())

    def test_android_snapshot_is_readable_by_desktop_and_advisor(self):
        frame=dict(utc='2025-01-01T00:00:00+00:00',stream='OBD-II',elapsed=1.0,
            pids=[['7E8','0C','Engine Speed','550 rpm','rpm','08 98']],dtcs=[],unread=[],flags=[])
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'20250101_000000_000000_OBD2.jsonl'
            path.write_text(json.dumps(frame)+'\n',encoding='utf-8')
            records=list(read_obd2(path))
            self.assertEqual(records[0]['pid'],12)
            report,prompt=analyze(path)
            self.assertIn('550',report);self.assertIn('attach',prompt.lower())
            newest,latest=newest_recording(folder)
            self.assertEqual(newest,path);self.assertIn(('7E8',12),latest)

    def test_desktop_event_log_replays_on_android(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'OBD2_20250101_000000_000000_LOG.jsonl'
            rows=[dict(type='metadata'),dict(type='pid',time='2025-01-01T00:00:00+00:00',ecu='7E8',pid=12,
                name='Engine Speed',acronym='RPM',unit='rpm',value=550,raw_hex='19 00')]
            path.write_text(''.join(json.dumps(row)+'\n' for row in rows),encoding='utf-8')
            replay=Replay(path)
            frame=json.loads(replay.advance())
            replay.close()
            self.assertEqual(frame['pids'][0][1],'0C')
            self.assertEqual(frame['elapsed'],0)


if __name__=='__main__':unittest.main()
