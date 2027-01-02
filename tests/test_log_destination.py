import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from obd1and2.log_destination import destination, export_recording, protocol, recordings, save_destination
from obd1and2.session import CaptureLog, load_config, save_config


class LogDestinationTests(unittest.TestCase):
    def test_saved_folder_is_shared_and_preserves_other_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            config=root/'app.toml'
            folder=root/'Logs 🚗'
            folder.mkdir()
            with patch('obd1and2.session.config_path',return_value=config):
                save_config(dict(mode='obd2',vehicle='Test',baudrate=115200))
                self.assertEqual(save_destination(folder),folder.resolve())
                settings=load_config()
                self.assertEqual(settings['vehicle'],'Test')
                self.assertEqual(destination(),folder.resolve())
                log=CaptureLog(destination(settings))
                self.assertTrue(log.write(dict(type='test')))
                log.close()
                self.assertEqual(log.path.parent,folder.resolve())

    def test_invalid_folder_does_not_change_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch('obd1and2.session.config_path',return_value=root/'app.toml'):
                save_config(dict(mode='obd1'))
                with self.assertRaises(ValueError):save_destination(root/'missing')
                self.assertNotIn('log_directory',load_config())

    def test_library_and_export_keep_both_protocols_and_sidecars(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=root/'logs'
            folder.mkdir()
            aldl=folder/'20270101_120000_LOG.txt'
            obd=folder/'OBD2_test_LOG.jsonl'
            aldl.write_text('recording',encoding='utf8')
            obd.write_text('{}',encoding='utf8')
            aldl.with_suffix('.meta.toml').write_text('decoder',encoding='utf8')
            aldl.with_suffix('.marks.jsonl').write_text('mark',encoding='utf8')
            self.assertEqual(set(recordings(folder)),{aldl,obd})
            self.assertEqual(protocol(aldl),'obd1')
            self.assertEqual(protocol(obd),'obd2')
            target=root/'copy.txt'
            export_recording(aldl,target)
            self.assertEqual(target.read_text(),'recording')
            self.assertEqual(target.with_suffix('.meta.toml').read_text(),'decoder')
            self.assertEqual(target.with_suffix('.marks.jsonl').read_text(),'mark')


if __name__=='__main__':
    unittest.main()
