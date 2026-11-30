import gc
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from g2500_aldl.configuration import AppConfig,ensure_user_configuration
from g2500_aldl.selection import save_selection
from g2500_aldl.vehicle_catalog import APPLICATIONS
from van_display import VanDisplay


class ConfigNavigationTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_leaving_discards_draft_and_save_stays_bottom_right(self):
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as directory:
            path=ensure_user_configuration(Path(directory)/'config.toml')
            application=next(a for a in APPLICATIONS if 'G2500 Vandura' in a.description)
            save_selection(application,path)
            before=path.read_bytes();settings=AppConfig.load(path)
            with patch('g2500_aldl.selection.default_config_path',return_value=path),patch('g2500_aldl.connection_ui.inventory'):
                ui=VanDisplay(root,settings=settings,offline=True,log_directory=Path(directory)/'logs')
                try:
                    root.deiconify();root.update();ui.configure_vehicle();root.update()
                    draft=ui.config_view
                    draft.year_list.selection_set('1986');draft.year_list.event_generate('<<TreeviewSelect>>');root.update()
                    self.assertEqual(draft.year_list.selection(),('1986',))
                    ui.show_dashboard();root.update()
                    self.assertEqual(path.read_bytes(),before)
                    self.assertFalse(draft.save_pulse.running)
                    ui.configure_vehicle();root.update()
                    fresh=ui.config_view
                    self.assertIsNot(fresh,draft)
                    self.assertEqual(fresh.year_list.selection(),(application.year,))
                    self.assertEqual(ui.settings,settings)
                    button=fresh.save_button
                    self.assertEqual(button.pack_info()['side'],'right')
                    self.assertGreater(button.winfo_rooty(),fresh.connection.winfo_rooty()+fresh.connection.winfo_height())
                    self.assertLessEqual(button.winfo_rooty()+button.winfo_height(),ui.view_host.winfo_rooty()+ui.view_host.winfo_height())
                    self.assertLess(abs(button.winfo_rootx()+button.winfo_width()-(fresh.winfo_rootx()+fresh.winfo_width()-24)),5)
                    self.assertFalse(hasattr(fresh.connection,'backend_buttons'))
                finally:ui.close();root.mainloop()
