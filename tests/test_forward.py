from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from obd1and2.archive import ArchiveStore
from obd1and2.forward import ForwardQueue, ForwardService, publish_blob, sha
from g2500_aldl.logging_io import HEADER_BYTES,format_log_row
from g2500_aldl.decoder import decode_frame


def wait_for(predicate,timeout=6):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if predicate():return
        time.sleep(.02)
    raise AssertionError('Forwarder did not reach expected state')


def fixture(root):
    raw=root/'OBD1and2-ALDL'/'20261222_202227_LOG.txt'
    raw.parent.mkdir(parents=True)
    sample=decode_frame(bytes(range(23)))
    raw.write_bytes(HEADER_BYTES+format_log_row(sample,0))
    db=root/'OBD1and2-database'/'diagnostics.sqlite3'
    store=ArchiveStore(db);store.add_root(raw.parent);store.scan();store.close()
    return raw,db,sample


class ForwardTests(unittest.TestCase):
    def test_1227747_subfolder_is_forwarded_even_without_database(self):
        from g2500_aldl.c1500_logging import C1500Logger
        from g2500_aldl.decoder import DecoderConfig
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/'OBD1and2-ALDL'/'1227747'/'logs'
            config=DecoderConfig(data_standard='a058')
            logger=C1500Logger(folder,decoder_config=config)
            sample=bytearray(20);sample[7]=24
            logger.submit(decode_frame(bytes(sample),config));self.assertTrue(logger.close())
            db=root/'OBD1and2-database'/'diagnostics.sqlite3'
            service=ForwardService(db,interval=.03,retry_seconds=.05)
            service.configure(str(root/'nas'))
            try:
                target=root/'nas'/'raw'/'ALDL'/'1227747'/logger.path.name
                wait_for(target.exists)
                self.assertEqual(target.read_bytes(),logger.path.read_bytes())
                self.assertTrue(target.with_suffix('.meta.toml').exists())
            finally:service.close();self.assertTrue(service.sender_done.wait(3))

    def test_publish_checksums_and_preserves_unowned_conflict(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);blob=root/'blob';blob.write_bytes(b'new data')
            target=root/'nas'/'database'/'diagnostics.sqlite3'
            target.parent.mkdir(parents=True);target.write_bytes(b'other owners data')
            actual,conflict=publish_blob(blob,root/'nas','database/diagnostics.sqlite3',sha(b'new data'))
            self.assertTrue(conflict)
            self.assertEqual(target.read_bytes(),b'other owners data')
            self.assertEqual(Path(actual).read_bytes(),b'new data')
            with self.assertRaises(ValueError):publish_blob(blob,root/'nas','../escape',sha(b'new data'))

    def test_interrupted_upload_never_replaces_previous_remote_file(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);blob=root/'blob';blob.write_bytes(b'new complete log')
            target=root/'nas'/'raw'/'ALDL'/'capture.txt'
            target.parent.mkdir(parents=True);target.write_bytes(b'old complete log')
            def interrupted(src,out,length):out.write(b'partial');raise OSError('network interrupted')
            with patch('obd1and2.forward.shutil.copyfileobj',side_effect=interrupted):
                with self.assertRaises(OSError):
                    publish_blob(blob,root/'nas','raw/ALDL/capture.txt',sha(blob.read_bytes()),sha(target.read_bytes()))
            self.assertEqual(target.read_bytes(),b'old complete log')
            self.assertEqual(blob.read_bytes(),b'new complete log')

    def test_offline_queue_survives_restart_then_forwards_raw_and_consistent_database(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);raw,db,sample=fixture(root);original=raw.read_bytes()
            nas=root/'nas';nas.write_text('share unavailable')
            service=ForwardService(db,interval=.03,retry_seconds=.05,database_interval=.03)
            service.configure(str(nas))
            try:
                wait_for(lambda:service.status()['pending']>=2)
                wait_for(lambda:'unavailable' in service.status()['state'])
                self.assertEqual(raw.read_bytes(),original)
            finally:service.close();self.assertTrue(service.sender_done.wait(3))
            nas.unlink();nas.mkdir()
            resumed=ForwardService(db,interval=.03,retry_seconds=.05,database_interval=.03)
            try:
                destination=nas/'raw'/'ALDL'/raw.name
                wait_for(lambda:destination.exists() and resumed.status()['pending']==0)
                self.assertEqual(destination.read_bytes(),original)
                backup=nas/'database'/'diagnostics.sqlite3'
                with closing(sqlite3.connect(backup)) as connection:
                    self.assertEqual(connection.execute('PRAGMA integrity_check').fetchone()[0],'ok')
                    self.assertEqual(connection.execute('SELECT count(*) FROM samples').fetchone()[0],1)
                with raw.open('ab') as f:f.write(format_log_row(sample,1.4))
                store=ArchiveStore(db);store.scan();store.close()
                resumed.rescan()
                def backup_has_new_sample():
                    # Raw files and the consistent database snapshot are
                    # published separately; queue-empty can occur between them.
                    with closing(sqlite3.connect(backup)) as connection:
                        return connection.execute('SELECT count(*) FROM samples').fetchone()[0]==2
                wait_for(lambda:destination.read_bytes()==raw.read_bytes() and resumed.status()['pending']==0 and backup_has_new_sample())
                self.assertTrue(raw.read_bytes().startswith(original))
                with closing(sqlite3.connect(backup)) as connection:
                    self.assertEqual(connection.execute('SELECT count(*) FROM samples').fetchone()[0],2)
            finally:resumed.close();self.assertTrue(resumed.sender_done.wait(3))

    def test_raw_forwarding_does_not_require_working_annotation_database(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);raw,db,_=fixture(root)
            db.write_bytes(b'broken database')
            service=ForwardService(db,interval=.03,retry_seconds=.05)
            service.configure(str(root/'nas'))
            try:
                target=root/'nas'/'raw'/'ALDL'/raw.name
                wait_for(target.exists)
                self.assertEqual(target.read_bytes(),raw.read_bytes())
                self.assertIn('Database snapshot unavailable',service.status()['spool_error'])
            finally:service.close();self.assertTrue(service.sender_done.wait(3))

    def test_source_replacement_keeps_another_raw_generation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source=root/'capture.txt';source.write_bytes(b'first raw bytes')
            queue=ForwardQueue(root/'database')
            try:
                queue.stage_file(source,'raw/ALDL/capture.txt')
                source.write_bytes(b'replacement raw bytes')
                queue.stage_file(source,'raw/ALDL/capture.txt')
                jobs=queue.pending('nas')
                self.assertEqual(len(jobs),2)
                self.assertTrue(any('/revisions/' in row['relative_path'] for row in jobs))
                contents={(queue.spool/(row['blob_hash']+'.blob')).read_bytes() for row in jobs}
                self.assertEqual(contents,{b'first raw bytes',b'replacement raw bytes'})
            finally:queue.close()

    def test_shutdown_does_not_wait_for_blocked_network(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);raw,db,_=fixture(root)
            entered=threading.Event();release=threading.Event()
            def blocked(*args,**kwargs):entered.set();release.wait(5);raise OSError('offline')
            with patch('obd1and2.forward.publish_blob',side_effect=blocked):
                service=ForwardService(db,interval=.03,retry_seconds=.05)
                service.configure(str(root/'nas'))
                try:
                    self.assertTrue(entered.wait(3))
                    started=time.monotonic()
                    self.assertTrue(service.close(timeout=2))
                    self.assertLess(time.monotonic()-started,2)
                    self.assertGreater(service.status()['pending'],0)
                finally:release.set();service.close();self.assertTrue(service.sender_done.wait(3))

    def test_new_protocol_owner_waits_for_old_blocked_sender(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);_,db,_=fixture(root)
            entered=threading.Event();release=threading.Event();calls=[]
            def blocked(*args,**kwargs):
                calls.append(threading.current_thread().ident)
                entered.set();release.wait(5);raise OSError('offline')
            with patch('obd1and2.forward.publish_blob',side_effect=blocked):
                first=ForwardService(db,interval=.03,retry_seconds=.05)
                first.configure(str(root/'nas'))
                second=None
                try:
                    self.assertTrue(entered.wait(3));self.assertTrue(first.close(2))
                    second=ForwardService(db,interval=.03,retry_seconds=.05)
                    time.sleep(.15)
                    self.assertEqual(len(calls),1)
                    self.assertTrue(second.close(2))
                finally:
                    release.set();first.close();self.assertTrue(first.sender_done.wait(3))
                    if second:second.close();self.assertTrue(second.sender_done.wait(3))


if __name__=='__main__':unittest.main()
