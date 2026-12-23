import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path

from obd1and2.archive import ArchiveService
from obd1and2.archive_ui import DatabasePage


class DatabasePageTests(unittest.TestCase):
    def test_saves_note_and_shows_imported_provenance(self):
        with tempfile.TemporaryDirectory() as td:
            service=ArchiveService(Path(td)/'database'/'diagnostics.sqlite3',interval=.03)
            root=tk.Tk();root.withdraw()
            page=DatabasePage(root,service)
            try:
                page.note.insert('1.0','Turning the steering wheel; cause unconfirmed')
                page.kind.set('Stall');page.when.set('2026-12-22T20:37:27.500')
                page.save_note()
                self.assertEqual(page.note.get('1.0','end').strip(),'')
                deadline=time.monotonic()+3
                while service.status().get('annotations')!=1 and time.monotonic()<deadline:
                    root.update();time.sleep(.02)
                page.refresh()
                keys=page.table.get_children()
                self.assertEqual(len(keys),1)
                page.table.selection_set(keys[0]);page.show_detail()
                detail=page.detail.get('1.0','end')
                self.assertIn('user report',detail)
                self.assertIn('cause unconfirmed',detail)
            finally:
                page.destroy();root.destroy();self.assertTrue(service.close())


if __name__=='__main__':unittest.main()
