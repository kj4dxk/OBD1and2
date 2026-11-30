import os,re,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from g2500_aldl import decode_frame,read_winaldl_log,validate_winaldl_log
from g2500_aldl.logging_io import WinALDLLogger,HEADER_BYTES,format_log_row

SAMPLE=decode_frame(bytes(range(23)))
def wait_until(predicate,timeout=3):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if predicate():return
        time.sleep(.01)
    raise AssertionError('Timed out waiting for logger')

class LoggingTests(unittest.TestCase):
    def test_compatible_format_flush_and_idempotent_close(self):
        with tempfile.TemporaryDirectory() as td:
            logger=WinALDLLogger(td,retry_seconds=.01)
            self.assertTrue(logger.submit(SAMPLE))
            wait_until(lambda:logger.status()['written']==1)
            path=Path(logger.status()['path'])
            self.assertRegex(path.name,r'^\d{8}_\d{6}_LOG\.txt$')
            self.assertEqual(path.read_bytes(),HEADER_BYTES+format_log_row(SAMPLE,0))
            self.assertEqual(validate_winaldl_log(path).mismatch_counts['us'],0)
            self.assertTrue(logger.close());self.assertTrue(logger.close())
            self.assertFalse(logger.submit(SAMPLE))
            self.assertIsNone(logger._file)

    def test_filename_collision_never_overwrites(self):
        with tempfile.TemporaryDirectory() as td:
            a=WinALDLLogger(td);b=WinALDLLogger(td)
            a.submit(SAMPLE);b.submit(SAMPLE)
            self.assertTrue(a.close());self.assertTrue(b.close())
            paths=list(Path(td).glob('*_LOG.txt'))
            self.assertEqual(len(paths),2)
            self.assertEqual(sum(len(list(read_winaldl_log(p))) for p in paths),2)

    def test_partial_write_rolls_back_and_retries_without_duplicate(self):
        original=WinALDLLogger._write_all
        injected=[False]
        def flaky(file,data):
            if data!=HEADER_BYTES and not injected[0]:
                injected[0]=True;file.write(data[:15]);raise OSError('simulated disk write failure')
            original(file,data)
        with tempfile.TemporaryDirectory() as td,patch.object(WinALDLLogger,'_write_all',staticmethod(flaky)):
            logger=WinALDLLogger(td,retry_seconds=.01);logger.submit(SAMPLE)
            wait_until(lambda:logger.status()['written']==1)
            self.assertTrue(logger.close())
            rows=[r for p in Path(td).glob('*_LOG.txt') for r in read_winaldl_log(p)]
            self.assertEqual(len(rows),1);self.assertEqual(rows[0].snapshot.raw,SAMPLE.raw)

    def test_flush_failure_keeps_unconfirmed_row(self):
        real=os.fsync;failed=[False]
        def fsync(fd):
            if os.lseek(fd,0,os.SEEK_CUR)>len(HEADER_BYTES) and not failed[0]:
                failed[0]=True;raise OSError('simulated fsync failure')
            return real(fd)
        with tempfile.TemporaryDirectory() as td,patch('g2500_aldl.logging_io.os.fsync',side_effect=fsync):
            logger=WinALDLLogger(td,retry_seconds=.01);logger.submit(SAMPLE)
            wait_until(lambda:logger.status()['written']==1)
            self.assertTrue(logger.close())
            self.assertEqual(sum(len(list(read_winaldl_log(p))) for p in Path(td).glob('*_LOG.txt')),1)

    def test_unavailable_documents_recovers_to_temp_on_close(self):
        original=WinALDLLogger._open
        with tempfile.TemporaryDirectory() as td:
            blocked=Path(td)/'blocked'
            def open_file(logger,directory):
                if directory==blocked:raise PermissionError('simulated denied Documents folder')
                return original(logger,directory)
            with patch.object(WinALDLLogger,'_open',open_file),patch('g2500_aldl.logging_io.tempfile.gettempdir',return_value=td):
                logger=WinALDLLogger(blocked,retry_seconds=.01);logger.submit(SAMPLE)
                logger.request_close(grace_seconds=.05)
                self.assertTrue(logger.done.wait(3))
                self.assertEqual(logger.status()['pending'],0)
                self.assertIn('Recovered',logger.status()['error'])
                self.assertEqual(len(list(read_winaldl_log(logger.status()['path']))),1)

    def test_total_storage_failure_reported_and_shutdown_finishes(self):
        with patch.object(WinALDLLogger,'_open',side_effect=OSError('all storage unavailable')):
            logger=WinALDLLogger('unused',retry_seconds=.01);logger.submit(SAMPLE)
            logger.request_close(grace_seconds=.05)
            self.assertTrue(logger.done.wait(3))
            self.assertIn('SAVE FAILED',logger.status()['error'])
            self.assertEqual(logger.status()['pending'],1)

if __name__=='__main__':unittest.main()
