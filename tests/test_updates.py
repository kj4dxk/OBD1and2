import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from obd1and2 import updates


class Updates(unittest.TestCase):
    def setUp(self):
        self.body = b'MZ' + b'X'*1024
        self.digest = hashlib.sha256(self.body).hexdigest()
        self.url = 'https://github.com/kj4dxk/OBD1and2/releases/download/2099.01.01.0001/OBD1and2.exe'
        self.asset = dict(name='OBD1and2.exe', browser_download_url=self.url,
                          size=len(self.body), digest='sha256:'+self.digest)
        self.release = dict(tag_name='2099.01.01.0001',draft=False,prerelease=False,assets=[self.asset])
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_channel_and_version(self):
        for tag in ('android-latest','android-v0.4.0','bad'):
            with self.assertRaises(ValueError):
                updates.select_release(dict(self.release,tag_name=tag))
        for override in [dict(draft=True),dict(prerelease=True),dict(tag_name=updates.__version__),
                         dict(tag_name='2000.01.01.0000')]:
            self.assertIsNone(updates.select_release(dict(self.release,**override)))
        self.assertEqual(updates.select_release(self.release)[1],self.url)
        for field,value in [('browser_download_url','https://example.org/file'),('size',-1),('digest',None)]:
            with self.assertRaises(ValueError):
                updates.select_release(dict(self.release,assets=[dict(self.asset,**{field:value})]))

    def test_bad_download(self):
        for body in [b'MZ',self.body+b'X',b'MZ'+b'Y'*1024]:
            with patch.object(updates,'fetch',return_value=io.BytesIO(body)):
                with self.assertRaises(ValueError):
                    updates.stage(updates.select_release(self.release),self.root)
                self.assertEqual(list(self.root.iterdir()),[])

    def test_replace_and_rollback(self):
        exe = self.root / 'My portable app.exe'
        exe.write_bytes(b'old')
        for fail in (True,False):
            with patch.object(updates,'fetch',return_value=io.BytesIO(self.body)):
                part=updates.stage(updates.select_release(self.release),self.root)
            def start(path):
                self.assertEqual(path.read_bytes(),self.body)
                if fail:
                    raise OSError('launch failed')
            if fail:
                with self.assertRaises(OSError):
                    updates.replace_portable(exe,part,self.digest,start)
                self.assertEqual(exe.read_bytes(),b'old')
            else:
                updates.replace_portable(exe,part,self.digest,start)
                self.assertEqual(exe.read_bytes(),self.body)
                self.assertEqual(exe.with_suffix('.exe.previous').read_bytes(),b'old')
