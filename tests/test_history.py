from collections import deque
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from g2500_aldl import DecoderConfig,decode_frame
from g2500_aldl.history import newest_history
from g2500_aldl.logging_io import HEADER_BYTES,format_log_row
from van_display import VanDisplay

class StartupHistoryTests(unittest.TestCase):
    def test_new_storage_headers_do_not_hide_previous_recordings(self):
        from g2500_aldl.history import newest_history_in
        with TemporaryDirectory() as directory:
            current=Path(directory)/'current';old=Path(directory)/'old'
            current.mkdir();old.mkdir()
            previous=self.write_log(old,'20261129_143359_LOG.txt')
            self.write_log(current,'20261129_151353_LOG.txt',0)
            cfg=DecoderConfig(data_standard='a179')
            self.assertEqual(newest_history_in([current,old],cfg).path,previous)
            latest=self.write_log(current,'20261129_152000_LOG.txt')
            self.assertEqual(newest_history_in([current,old],cfg).path,latest)

    def write_log(self,directory,name,count=3):
        path=Path(directory)/name
        raw=bytearray(23);raw[4]=100;raw[7]=30
        s=decode_frame(raw)
        path.write_bytes(HEADER_BYTES+b''.join(format_log_row(s,float(i)) for i in range(count)))
        return path

    def test_newest_nonempty_file_and_bounded_recent_samples(self):
        with TemporaryDirectory() as directory:
            self.write_log(directory,'20261128_190000_LOG.txt')
            latest=self.write_log(directory,'20261128_200000_LOG.txt',100)
            self.write_log(directory,'20261128_210000_LOG.txt',0)
            h=newest_history(directory,DecoderConfig(data_standard='a179'))
            self.assertEqual(h.path,latest);self.assertEqual(len(h.rows),60)
            self.assertEqual(h.rows[0].time_seconds,40)
            self.assertEqual(h.rows[-1].time_seconds,99)
            self.assertEqual(h.timestamp(h.rows[-1]),'2026-11-28 20:01:39')
            self.assertEqual(h.rows[-1].snapshot.data_standard,'a179')

    def test_incomplete_tail_and_unreadable_newer_file(self):
        with TemporaryDirectory() as directory:
            path=self.write_log(directory,'20261128_200000_LOG.txt')
            with path.open('ab') as f:f.write(b'3.0\t128')
            (Path(directory)/'20261128_210000_LOG.txt').write_bytes(b'broken header')
            original=path.read_bytes()
            h=newest_history(directory,DecoderConfig())
            self.assertEqual(h.path,path);self.assertEqual(len(h.rows),3)
            self.assertTrue(h.warning);self.assertEqual(path.read_bytes(),original)

    def test_metadata_vehicle_mismatch_skipped_and_missing_logs(self):
        with TemporaryDirectory() as directory:
            self.assertIsNone(newest_history(directory,DecoderConfig()))
            old=self.write_log(directory,'20261128_190000_LOG.txt')
            path=self.write_log(directory,'20261128_200000_LOG.txt')
            path.with_suffix('.meta.toml').write_text('[decoder]\ndata_standard="a058"\n')
            self.assertEqual(newest_history(directory,DecoderConfig()).path,old)

    def test_restore_shows_latest_first_and_cannot_replace_live(self):
        with TemporaryDirectory() as directory:
            self.write_log(directory,'20261128_200000_LOG.txt')
            h=newest_history(directory,DecoderConfig())
            ui=VanDisplay.__new__(VanDisplay);ui.last_frame=None
            ui.history=deque(maxlen=60);ui.recorded_history=None
            ui.restore_recorded(h)
            self.assertEqual(ui.history[0][0],'20:00:02')
            self.assertEqual(ui.history[-1][0],'20:00:00')
            self.assertIs(ui.recorded_history,h)
            ui.last_frame=42;ui.history.clear();ui.history.append('live')
            ui.restore_recorded(h)
            self.assertEqual(list(ui.history),['live'])
