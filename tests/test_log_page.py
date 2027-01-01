import tempfile,unittest,struct
from pathlib import Path
from unittest.mock import patch
import tkinter as tk
from g2500_aldl.logging_io import most_recent_log
from g2500_aldl.configuration import ensure_user_configuration,AppConfig
from van_display import VanDisplay

class LogPageTests(unittest.TestCase):
    def tearDown(self):
        import gc
        gc.collect()  # Dispose destroyed Tk interpreters on their owning thread.
    def test_latest_actions_path_and_missing_files(self):
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder)/'logs'
            settings=AppConfig.load(ensure_user_configuration(Path(folder)/'config.toml'))
            ui=VanDisplay(root,settings=settings,offline=True,log_directory=directory)
            try:
                ui.show_log();root.update_idletasks()
                self.assertIsNotNone(ui.log_path)  # Default-on logger creates its file immediately.
                self.assertTrue(ui.logger.close())
                current=Path(ui.logger.status()['path'])
                current.unlink();current.with_suffix('.meta.toml').unlink()
                ui.refresh_log_page()
                self.assertIsNone(ui.log_path)
                self.assertTrue(all(b.cget('state')=='disabled' for b in ui.log_buttons))
                directory.mkdir(exist_ok=True)
                old=directory/'20261128_184147_LOG.txt';new=directory/'20261129_012345_LOG.txt'
                old.write_text('older');new.write_text('newer')
                (directory/'wrong_LOG.txt').write_text('ignore')
                self.assertEqual(most_recent_log(directory),new)
                ui.refresh_log_page()
                self.assertEqual(Path(ui.log_path_entry.get()),new.resolve())
                self.assertEqual(ui.log_path_entry.cget('state'),'readonly')
                with patch('os.startfile',create=True) as start:
                    ui.open_latest_log();start.assert_called_with(str(new))
                    ui.open_latest_log_folder();start.assert_called_with(str(directory))
                with patch.object(root,'clipboard_clear') as clear,patch.object(root,'clipboard_append') as append:
                    ui.copy_latest_log_path();clear.assert_called_once();append.assert_called_once()
                    self.assertEqual(Path(append.call_args.args[0]),new.resolve())
                new.unlink();ui.refresh_log_page();self.assertEqual(ui.log_path,old)
                old.unlink();ui.refresh_log_page();self.assertIsNone(ui.log_path)
                with patch('g2500_aldl.logging_io.most_recent_log',side_effect=OSError('unavailable')):
                    ui.refresh_log_page();self.assertIn('Unable to read',ui.log_info.cget('text'))
                self.assertEqual(list(ui.nav_buttons)[:6],['Config','Dashboard','Focused','Gauges','Maps','Log'])
            finally:ui.close();root.mainloop()

    def test_multiresolution_windows_icon(self):
        data=(Path(__file__).resolve().parents[1]/'assets/ALDLai.ico').read_bytes()
        reserved,kind,count=struct.unpack_from('<HHH',data)
        self.assertEqual((reserved,kind),(0,1))
        sizes={data[6+i*16] or 256 for i in range(count)}
        self.assertTrue({16,24,32,48,64,128,256}<=sizes)

if __name__=='__main__':unittest.main()
