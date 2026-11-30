import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from g2500_aldl.vin import narrow_by_vin
from g2500_aldl.vehicle_catalog import APPLICATIONS,application_codes
from g2500_aldl.selection import build_chooser,save_selection
from g2500_aldl.configuration import read_toml


class VINFilterTests(unittest.TestCase):
    def test_parisienne_and_van(self):
        for vin,year,engine,code in [('1G2BT69H0FX000001','1985','5.0L','H'),
                                     ('1GDEG25K9N7000001','1992','5.7L','K')]:
            with self.subTest(vin=vin):
                result=narrow_by_vin(vin.lower())
                self.assertEqual((result.year,result.engine_code),(year,code))
                self.assertTrue(result.applications)
                self.assertTrue(all(a.year==year and a.engine==engine and application_codes(a)[0]==code for a in result.applications))

    def test_blank_and_invalid(self):
        self.assertEqual(narrow_by_vin(' ').applications,APPLICATIONS)
        for vin in ('1G2','1G2BT69H0FX000002','1G2BT69I0FX000001'):
            with self.assertRaises(ValueError):narrow_by_vin(vin)

    def test_filter_and_clear_actual_chooser_and_save(self):
        import tkinter as tk
        root=tk.Tk();root.geometry('1200x1100')
        try:
            with tempfile.TemporaryDirectory() as directory,patch('g2500_aldl.connection_ui.inventory'):
                path=Path(directory)/'config.toml'
                frame=build_chooser(root,path);root.update()
                original=frame.year_list.get_children()
                frame.vin_value.set('1G2BT69H0FX000001');root.update()
                self.assertEqual(frame.year_list.get_children(),('1985',))
                self.assertEqual(frame.engine_list.get_children(),('5.0L',))
                self.assertTrue(frame.ecu_list.get_children())
                self.assertTrue(all('VIN: H' in str(frame.ecu_list.item(i,'values')) for i in frame.ecu_list.get_children()))
                frame.save_button.invoke();root.update()
                self.assertEqual(read_toml(path)['selection']['vin'],'1G2BT69H0FX000001')
                frame.vin_value.set('bad');root.update()
                self.assertFalse(frame.ecu_list.get_children())
                self.assertIn('disabled',frame.save_button.state())
                frame.vin_value.set('');root.update()
                self.assertEqual(frame.year_list.get_children(),original)
                self.assertNotIn('disabled',frame.save_button.state())
                frame.save_button.invoke();root.update()
                self.assertNotIn('vin',read_toml(path)['selection'])
        finally:root.destroy()

    def test_mismatched_selection_cannot_be_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            a=next(a for a in APPLICATIONS if a.standard=='a179')
            with self.assertRaises(ValueError):save_selection(a,Path(directory)/'config.toml',vin='1G2BT69H0FX000001')
