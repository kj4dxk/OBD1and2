import tempfile,unittest
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from g2500_aldl.selection import build_chooser
from g2500_aldl.touch_ui import pixels

class TouchChooserTests(unittest.TestCase):
    def test_notes_open_as_text_in_default_app_without_embedded_area(self):
        from unittest.mock import patch
        from g2500_aldl.selection import application_notes_file
        from g2500_aldl.vehicle_catalog import APPLICATIONS,application_notes
        root=tk.Tk();root.geometry('1200x950')
        try:
            with tempfile.TemporaryDirectory() as directory:
                frame=build_chooser(root,Path(directory)/'config.toml');root.update()
                def descendants(widget):
                    for child in widget.winfo_children():yield child;yield from descendants(child)
                self.assertFalse(any(w.winfo_class()=='Text' for w in descendants(frame)))
                with patch('g2500_aldl.selection.os.startfile') as opened:
                    frame.notes_button.invoke()
                    path=Path(opened.call_args.args[0])
                    self.assertEqual(path.parent,Path(directory))
                    self.assertEqual(path.suffix,'.txt')
                    contents=path.read_text(encoding='utf-8')
                    self.assertIn('G2500 Vandura',contents)
                    self.assertIn('https://winaldl.joby.se/aldldata.htm',contents)
                application=next(a for a in APPLICATIONS if a.year=='Manual')
                application_notes_file(application,directory)
                self.assertIn(application_notes(application),path.read_text(encoding='utf-8'))
                before=path.read_bytes()
                other=next(a for a in APPLICATIONS if a.standard=='a179')
                with patch('g2500_aldl.selection.os.replace',side_effect=OSError('locked')):
                    with self.assertRaises(OSError):application_notes_file(other,directory)
                self.assertEqual(path.read_bytes(),before)
                self.assertFalse(list(Path(directory).glob('.winaldl-notes-*.tmp')))
        finally:root.destroy()

    def test_manual_and_unlisted_show_na_engine_and_identical_ecus(self):
        root=tk.Tk();root.geometry('1200x950')
        try:
            with tempfile.TemporaryDirectory() as directory:
                frame=build_chooser(root,Path(directory)/'config.toml');root.update()
                choices=[]
                for year in ('Manual','Not listed'):
                    frame.year_list.selection_set(year)
                    frame.year_list.event_generate('<<TreeviewSelect>>');root.update()
                    self.assertEqual(frame.engine_list.get_children(),('N/A',))
                    self.assertEqual(frame.engine_list.selection(),('N/A',))
                    choices.append([frame.ecu_list.item(i,'values') for i in frame.ecu_list.get_children()])
                self.assertEqual(choices[0],choices[1])
        finally:root.destroy()

    def test_save_pulse_stops_on_success_and_survives_save_error(self):
        from unittest.mock import patch
        root=tk.Tk();root.geometry('1200x950')
        try:
            with tempfile.TemporaryDirectory() as folder:
                saved=[]
                frame=build_chooser(root,Path(folder)/'config.toml',on_save=saved.append)
                root.update()
                pulse=frame.save_pulse
                pulse.started-=1;pulse.tick()
                self.assertNotEqual(pulse.style.lookup(pulse.name,'background'),'#245b37')
                with patch('g2500_aldl.selection.save_selection',side_effect=OSError('test')),patch('tkinter.messagebox.showerror') as error:
                    frame.save_button.invoke();error.assert_called_once()
                self.assertTrue(pulse.running);self.assertFalse(saved)
                frame.save_button.invoke()
                self.assertEqual(len(saved),1);self.assertFalse(pulse.running)
        finally:root.destroy()

    def tearDown(self):
        import gc
        gc.collect()
    def test_direct_choices_filter_and_swipe_without_selection(self):
        root=tk.Tk();root.geometry('1200x950')
        try:
            with tempfile.TemporaryDirectory() as folder:
                frame=build_chooser(root,Path(folder)/'config.toml');root.update()
                target=pixels(root,48)
                self.assertGreaterEqual(int(ttk.Style(root).lookup('Treeview','rowheight')),target)
                def descendants(w):
                    for child in w.winfo_children():yield child;yield from descendants(child)
                self.assertFalse(any(w.winfo_class()=='TCombobox' for w in descendants(frame)))
                years=frame.year_list
                years.see('1986');root.update()
                x,y,w,h=years.bbox('1986')
                self.assertGreaterEqual(h,target)
                years.event_generate('<ButtonPress-1>',x=x+20,y=y+h//2)
                years.event_generate('<ButtonRelease-1>',x=x+20,y=y+h//2);root.update()
                self.assertEqual(years.selection(),('1986',))
                self.assertIn('2.8L',frame.engine_list.get_children())
                engines=frame.engine_list
                engines.see('2.8L');root.update();x,y,w,h=engines.bbox('2.8L')
                engines.event_generate('<ButtonPress-1>',x=x+20,y=y+h//2)
                engines.event_generate('<ButtonRelease-1>',x=x+20,y=y+h//2);root.update()
                self.assertEqual(engines.selection(),('2.8L',))
                self.assertTrue(frame.ecu_list.get_children())
                self.assertTrue(all('2.8' in str(frame.ecu_list.item(i,'values')) for i in frame.ecu_list.get_children()))
                years.see('Not listed');root.update()
                before=years.selection();before_view=years.yview()[0]
                years.event_generate('<ButtonPress-1>',x=30,y=180)
                years.event_generate('<B1-Motion>',x=30,y=380)
                years.event_generate('<ButtonRelease-1>',x=30,y=380);root.update()
                self.assertEqual(years.selection(),before)
                self.assertNotEqual(years.yview()[0],before_view)
                buttons=[w for w in descendants(frame) if w.winfo_class()=='TButton']
                self.assertFalse(any(w.cget('text')=='Cancel' for w in buttons))
                self.assertEqual(frame.save_button.pack_info()['side'],'right')
                self.assertTrue(all(w.winfo_height()>=target for w in buttons))
        finally:root.destroy()

if __name__=='__main__':unittest.main()
