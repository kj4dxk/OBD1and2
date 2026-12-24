import hashlib
import json
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from g2500_aldl.decoder import DecoderConfig, decode_frame
from g2500_aldl.logging_io import HEADER_BYTES, format_log_row, WinALDLLogger
from obd1and2.archive import ArchiveStore, ArchiveService,stop_observation


def wait_for(predicate, timeout=5):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate(): return
        time.sleep(.02)
    raise AssertionError('Database worker did not catch up')


def log_file(folder, name='20261222_202227_LOG.txt', count=2):
    path = Path(folder) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = bytearray(range(23))
    payload[1:3] = bytes((22,229))
    payload[7] = 22
    payload[15] = 125
    snapshot = decode_frame(bytes(payload), DecoderConfig(data_standard='a179'))
    path.write_bytes(HEADER_BYTES + b''.join(format_log_row(snapshot, i*1.4) for i in range(count)))
    return path, snapshot


class ArchiveTests(unittest.TestCase):
    def test_power_up_and_recording_gaps_are_not_newly_observed_stalls(self):
        current=dict(rpm=0,battery_voltage=9.8,gap_seconds=60.4)
        self.assertEqual(stop_observation(current,dict(rpm=675,battery_voltage=0))[0],'power_up_observation')
        self.assertEqual(stop_observation(current,dict(rpm=675,battery_voltage=12))[0],'gap_stop_observation')
        current['gap_seconds']=1.8
        self.assertEqual(stop_observation(current,dict(rpm=1000,battery_voltage=12.5))[0],'engine_stop_candidate')

    def test_reclassification_preserves_original_observation(self):
        with tempfile.TemporaryDirectory() as td:
            path,snapshot=log_file(td,count=1)
            raw=bytearray(snapshot.raw);raw[7]=0
            stopped=decode_frame(bytes(raw),DecoderConfig(data_standard='a179'))
            with path.open('ab') as f:f.write(format_log_row(stopped,60))
            store=ArchiveStore(Path(td)/'index.sqlite3')
            try:
                store.ingest_log(path)
                # Simulate an observation saved by the preceding app version.
                with store.db:store.db.execute("UPDATE annotations SET kind='engine_stop_candidate',title='Original observation'")
                store.review_stop_observations();store.review_stop_observations()
                self.assertEqual(store.db.execute('SELECT kind FROM annotations').fetchone()[0],'engine_stop_candidate')
                row=store.db.execute('SELECT * FROM reviewed_events').fetchone()
                self.assertEqual(row['kind'],'gap_stop_observation')
                self.assertEqual(row['original_title'],'Original observation')
                self.assertEqual(store.db.execute('SELECT count(*) FROM event_classifications').fetchone()[0],1)
            finally:store.close()

    def test_different_session_names_never_merge_even_when_empty(self):
        with tempfile.TemporaryDirectory() as td:
            first,_=log_file(td,name='20261222_200000_LOG.txt',count=0)
            second,_=log_file(td,name='20261222_210000_LOG.txt',count=0)
            store=ArchiveStore(Path(td)/'index.sqlite3')
            try:
                store.ingest_log(first);store.ingest_log(second)
                self.assertEqual(store.stats()['recordings'],2)
            finally:store.close()

    def test_import_is_read_only_repeatable_and_deduplicates_copies(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            path, _ = log_file(folder/'logs')
            before = path.read_bytes()
            meta = path.with_suffix('.meta.toml')
            meta.write_text('[decoder]\ndata_standard="a179"\n', encoding='utf-8')
            metadata = meta.read_bytes()
            copy = folder/'copies'/path.name
            copy.parent.mkdir();copy.write_bytes(before)
            copy.with_suffix('.meta.toml').write_bytes(metadata)
            store = ArchiveStore(folder/'database'/'diagnostics.sqlite3')
            try:
                self.assertEqual(store.ingest_log(path), 2)
                self.assertEqual(store.ingest_log(path), 0)
                self.assertEqual(store.ingest_log(copy), 0)
                self.assertEqual(store.stats()['recordings'], 1)
                self.assertEqual(store.stats()['sources'], 2)
                self.assertEqual(store.stats()['samples'], 2)
                row = store.db.execute('SELECT * FROM samples LIMIT 1').fetchone()
                self.assertEqual(row['rpm'], 550)
                self.assertEqual(row['timestamp'], '2026-12-22T20:22:27.000')
                self.assertEqual(json.loads(row['decoded_json'])['data_standard'], 'a179')
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual(meta.read_bytes(), metadata)
            finally: store.close()

    def test_partial_row_restart_and_bad_line_do_not_lose_following_samples(self):
        with tempfile.TemporaryDirectory() as td:
            path, snapshot = log_file(td, count=1)
            db = Path(td)/'index.sqlite3'
            tail = format_log_row(snapshot, 1.4)
            with path.open('ab') as f: f.write(tail[:20])
            store = ArchiveStore(db)
            self.assertEqual(store.ingest_log(path), 1)
            store.close()
            with path.open('ab') as f:
                f.write(tail[20:] + b'broken row\r\n' + format_log_row(snapshot, 2.8))
            store = ArchiveStore(db)
            try:
                self.assertEqual(store.ingest_log(path), 2)
                self.assertEqual(store.stats()['samples'], 3)
                self.assertEqual(store.stats()['import_errors'], 1)
                self.assertEqual(store.ingest_log(path), 0)
            finally: store.close()

    def test_rewritten_source_preserves_previous_revision_and_notes(self):
        with tempfile.TemporaryDirectory() as td:
            path, snapshot = log_file(td)
            store = ArchiveStore(Path(td)/'index.sqlite3')
            try:
                store.ingest_log(path)
                with store.db:
                    store.annotation(identifier='old-note', kind='Note', origin='user', confidence='user report',
                        title='Original', body='Observed before replacement', recording_path=str(path),
                        occurred_at='2026-12-22T20:22:27.000')
                path.write_bytes(HEADER_BYTES + format_log_row(snapshot, 9.0))
                self.assertEqual(store.ingest_log(path), 1)
                self.assertEqual(store.stats()['recordings'], 2)
                self.assertEqual(store.stats()['samples'], 3)
                note = store.db.execute('SELECT * FROM annotations').fetchone()
                original = store.db.execute('SELECT elapsed_seconds FROM samples WHERE id=?', (note['sample_id'],)).fetchone()[0]
                self.assertEqual(original, 0)
            finally: store.close()

    def test_appended_alias_divergence_creates_independent_recording(self):
        with tempfile.TemporaryDirectory() as td:
            path, snapshot = log_file(Path(td)/'first', count=1)
            copy = Path(td)/'second'/path.name
            copy.parent.mkdir();copy.write_bytes(path.read_bytes())
            store = ArchiveStore(Path(td)/'index.sqlite3')
            try:
                store.ingest_log(path);store.ingest_log(copy)
                with path.open('ab') as f:f.write(format_log_row(snapshot, 1.4))
                store.ingest_log(path)
                with copy.open('ab') as f:f.write(format_log_row(snapshot, 2.8))
                store.ingest_log(copy)
                self.assertEqual(store.stats()['recordings'], 2)
                self.assertEqual(store.stats()['samples'], 4)
            finally: store.close()

    def test_notes_keep_provenance_and_link_to_exact_sample(self):
        with tempfile.TemporaryDirectory() as td:
            path, _ = log_file(td)
            report = Path(td)/'event-marker.txt'
            report.write_text('User reports steering while parking. Cause unproven. '+path.name, encoding='utf-8')
            events = Path(td)/'stops.json'
            events.write_text(json.dumps([dict(file=path.name, after=dict(when='2026-12-22T20:22:28.400'))]))
            store = ArchiveStore(Path(td)/'index.sqlite3')
            try:
                store.ingest_log(path)
                for _ in range(2):
                    store.ingest_artifact(report);store.ingest_artifact(events)
                self.assertEqual(store.stats()['annotations'], 2)
                self.assertEqual(store.stats()['artifacts'], 2)
                event = store.db.execute("SELECT * FROM annotations WHERE kind='event_candidate'").fetchone()
                self.assertIsNotNone(event['sample_id'])
                self.assertIn('not a confirmed failure', event['confidence'])
                self.assertEqual(store.db.execute('SELECT content FROM artifacts WHERE sha256=?',
                    (hashlib.sha256(report.read_bytes()).hexdigest(),)).fetchone()[0], report.read_bytes())
            finally: store.close()

    def test_obd2_jsonl_preserves_all_record_kinds(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/'OBD2_20261222_200000_123_LOG.jsonl'
            records = [dict(type='metadata',time='2026-12-23T01:00:00+00:00'),
                       dict(type='pid',time='2026-12-23T01:00:01+00:00',pid=12,value=700,raw='41 0C 0A F0'),
                       dict(type='error',error='NO DATA')]
            path.write_text(''.join(json.dumps(r)+'\n' for r in records))
            store = ArchiveStore(Path(td)/'index.sqlite3')
            try:
                self.assertEqual(store.ingest_log(path), 3)
                self.assertEqual(store.stats()['obd2_records'], 3)
                self.assertEqual(store.db.execute("SELECT rpm FROM samples WHERE record_type='pid'").fetchone()[0],700)
                self.assertEqual(json.loads(store.db.execute("SELECT logged_json FROM samples WHERE record_type='error'").fetchone()[0]),records[2])
            finally: store.close()

    def test_invalid_sidecar_keeps_original_data_without_guessing_decoder(self):
        with tempfile.TemporaryDirectory() as td:
            path,_=log_file(td)
            path.with_suffix('.meta.toml').write_text('broken = [')
            store=ArchiveStore(Path(td)/'index.sqlite3')
            try:
                self.assertEqual(store.ingest_log(path),2)
                sample=store.db.execute('SELECT * FROM samples LIMIT 1').fetchone()
                self.assertIsNone(sample['decoded_json'])
                self.assertIn('unresolved_decoder',sample['quality_json'])
                self.assertIsNotNone(sample['raw_hex'])
            finally:store.close()

    def test_observed_stop_and_power_down_are_candidates_not_confirmed_causes(self):
        with tempfile.TemporaryDirectory() as td:
            path,snapshot=log_file(td,count=1)
            raw=bytearray(snapshot.raw);raw[7]=0;raw[15]=120;raw[6]=241
            stopped=decode_frame(bytes(raw),DecoderConfig(data_standard='a179'))
            raw[15]=0
            off=decode_frame(bytes(raw),DecoderConfig(data_standard='a179'))
            with path.open('ab') as f:f.write(format_log_row(stopped,1.4)+format_log_row(off,2.8))
            store=ArchiveStore(Path(td)/'index.sqlite3')
            try:
                store.ingest_log(path);store.ingest_log(path)
                notes=store.db.execute('SELECT * FROM annotations ORDER BY occurred_at').fetchall()
                self.assertEqual([n['kind'] for n in notes],['engine_stop_candidate','power_down_candidate'])
                self.assertTrue(all(n['confidence']=='unconfirmed signal pattern' for n in notes))
                self.assertTrue(all(n['sample_id'] is not None for n in notes))
            finally:store.close()

    def test_background_follows_existing_logger_and_journal_survives_restart(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td);logs = root/'logs'
            service = ArchiveService(root/'database'/'diagnostics.sqlite3', [logs], interval=.03)
            logger = WinALDLLogger(logs, decoder_config=DecoderConfig(data_standard='a179'))
            try:
                _, snapshot = log_file(root/'fixture', count=1)
                logger.submit(snapshot)
                wait_for(lambda: service.status().get('aldl_frames') == 1)
                logger.submit(snapshot)
                wait_for(lambda: service.status().get('aldl_frames') == 2)
                note = service.queue_note('Steering while parking', kind='Stall', recording_path=logger.path)
                wait_for(lambda: service.status().get('annotations') == 1)
                self.assertEqual(service.recent_annotations()[0]['id'], note)
                self.assertTrue(logger.close());self.assertTrue(service.close())
                # A newly built database can recover manually added annotations from its journal.
                service.path.unlink()
                recovered = ArchiveService(service.path, [logs], interval=.03)
                try:
                    wait_for(lambda: recovered.status().get('annotations') == 1)
                    self.assertEqual(recovered.recent_annotations()[0]['body'],'Steering while parking')
                finally:self.assertTrue(recovered.close())
            finally:logger.close();service.close()

    def test_database_failure_does_not_affect_raw_logger(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with patch('obd1and2.archive.ArchiveStore',side_effect=sqlite3.DatabaseError('simulated failure')):
                service=ArchiveService(root/'broken.sqlite3',interval=.03)
                logger=WinALDLLogger(root/'logs')
                try:
                    logger.submit(decode_frame(bytes(range(23))))
                    wait_for(lambda:logger.status()['written']==1)
                    wait_for(lambda:'simulated failure' in service.status()['error'])
                    self.assertEqual(logger.status()['error'],'')
                finally:logger.close();service.close()


if __name__ == '__main__': unittest.main()
