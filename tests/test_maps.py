import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import time
import unittest
from unittest.mock import patch

from g2500_aldl.maps import ObservedMaps


def sample(**changes):
    values=dict(rpm=625,map_kpa=44,data_standard='a179',prom_id=123,
                block_learn=110,integrator=130,oxygen_voltage=.2)
    return SimpleNamespace(**(values|changes))


class MapTests(unittest.TestCase):
    def tearDown(self):
        # Tk interpreters must be collected on their owning test thread.
        import gc
        gc.collect()

    def finish(self,store):
        store.request_close();self.assertTrue(store.done.wait(4))

    def test_persist_reload_average_and_separate_calibrations(self):
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179')
            store.observe(sample(),time.monotonic())
            store.observe(sample(block_learn=114),time.monotonic())
            self.finish(store)
            self.assertEqual(len(list(Path(folder).glob('map-*.json'))),4)
            store=ObservedMaps(folder,'a179')
            try:
                key,cells,flashes=store.view('BLM')
                self.assertEqual(cells['2,4']['sum'],224)
                self.assertEqual(cells['2,4']['count'],2)
                self.assertIn('weight_sum',cells['2,4'])
                self.assertEqual(flashes,{})
                store.observe(sample(prom_id=456),time.monotonic())
                self.assertEqual(store.view('BLM')[1]['2,4']['count'],1)
                store.observe(sample(data_standard='a058'),time.monotonic())
                self.assertEqual(store.view('Samples')[1]['2,4']['count'],1)
            finally:self.finish(store)
            self.assertEqual(len(list(Path(folder).glob('map-*.json'))),12)

    def test_engine_off_missing_and_outside_axes_do_not_accumulate(self):
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179')
            for changes in (dict(rpm=0),dict(map_kpa=None),dict(rpm=6000),dict(map_kpa=float('nan'))):
                store.observe(sample(**changes),0)
            self.finish(store)
            self.assertEqual(store.tables,{})

    def test_failed_write_keeps_pending_map_and_recovers(self):
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179');self.finish(store)
            store.observe(sample(),0)
            with patch('g2500_aldl.maps.os.replace',side_effect=OSError('disk unavailable')):store._save()
            self.assertTrue(store.dirty);self.assertIn('disk unavailable',store.error)
            store._save();self.assertFalse(store.dirty);self.assertFalse(store.error)
            self.assertEqual(len(list(Path(folder).glob('map-*.json'))),4)

    def test_damaged_file_preserved(self):
        with TemporaryDirectory() as folder:
            original=Path(folder)/'map-a179-123-blm.json';original.write_text('{broken')
            store=ObservedMaps(folder,'a179');self.finish(store)
            self.assertEqual(len(store.load_errors),1)
            self.assertTrue(any(p.read_text()=='{broken' for p in Path(folder).glob('*.corrupt-*')))

    def test_view_inverts_updated_cell_and_restores_colors(self):
        import tkinter as tk
        from g2500_aldl.map_view import MapView
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179');root=tk.Tk();root.withdraw()
            try:
                view=MapView(root,store);view.pack();root.update_idletasks()
                store.observe(sample(),time.monotonic());view.refresh()
                labels=[view.canvas.itemcget(i,'text') for i in view.canvas.find_all() if view.canvas.type(i)=='text']
                self.assertIn('-14.1%',labels)
                self.assertIn('nominal 0 %',view.info.cget('text'))
                colors=[view.canvas.itemcget(i,'fill') for i in view.canvas.find_all() if view.canvas.type(i)=='rectangle']
                from g2500_aldl.map_colors import cell_colors
                value=(110/128-1)*100
                self.assertEqual(colors.count(cell_colors('BLM',value,True,bounds=(value,value))[0]),1)
                with patch('g2500_aldl.map_view.time.monotonic',return_value=time.monotonic()+3):view.refresh()
                colors=[view.canvas.itemcget(i,'fill') for i in view.canvas.find_all() if view.canvas.type(i)=='rectangle']
                self.assertEqual(colors.count(cell_colors('BLM',value,bounds=(value,value))[0]),1)
            finally:root.destroy();self.finish(store)

    def test_storage_uses_exe_parent_not_current_directory(self):
        from g2500_aldl.storage import application_directory
        with patch('g2500_aldl.storage.sys.frozen',True,create=True),patch('g2500_aldl.storage.sys.executable',str(Path('build/portable/ALDLai.exe').resolve())):
            self.assertEqual(application_directory(),Path('build/portable').resolve())

    def test_warning_reference_visible_on_each_map_and_not_assumed_for_other_vehicles(self):
        import tkinter as tk
        from g2500_aldl.map_view import MapView
        with TemporaryDirectory() as folder:
            store=ObservedMaps(folder,'a179');root=tk.Tk();root.withdraw()
            try:
                view=MapView(root,store,dict(year=1992,model='G2500 Vandura',engine='5.7L TBI L05'))
                for metric in ('BLM','INT','O2','Samples'):
                    view.choose(metric)
                    items=view.canvas.find_withtag('rpm-warning')
                    self.assertEqual(len(items),1)
                    line=next(i for i in items if view.canvas.type(i)=='line')
                    self.assertEqual(view.canvas.itemcget(line,'fill'),'#ff0000')
                    self.assertEqual(float(view.canvas.itemcget(line,'width')),6)
                other=MapView(root,store,dict(year=1992,model='Other',engine='4.3L'))
                other.refresh();self.assertFalse(other.canvas.find_withtag('rpm-warning'))
            finally:root.destroy();self.finish(store)

    def test_settings_migration_preserves_credentials_and_does_not_overwrite(self):
        from g2500_aldl.configuration import migrate_legacy_configuration
        with TemporaryDirectory() as folder:
            base=Path(folder);old=base/'Documents'/'ALDLai';old.mkdir(parents=True)
            (old/'profiles').mkdir();(old/'profiles'/'ecu.toml').write_text('profile')
            (old/'config.toml').write_text('[mqtt]\npassword="test-secret"\n[selection]\nlocation="old"\n')
            destination=base/'portable'/'config.toml'
            with patch('g2500_aldl.configuration.documents_directory',return_value=base/'Documents'),patch('g2500_aldl.configuration.default_config_path',return_value=destination):
                migrate_legacy_configuration()
                self.assertIn('test-secret',destination.read_text())
                self.assertEqual((destination.parent/'profiles'/'ecu.toml').read_text(),'profile')
                destination.write_text('keep');migrate_legacy_configuration();self.assertEqual(destination.read_text(),'keep')
