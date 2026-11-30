import gc,math,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import tkinter as tk
from unittest.mock import patch
from g2500_aldl.gauges import readings,draw,GAUGES
from g2500_aldl.decoder import DecoderConfig,decode_frame
from g2500_aldl.configuration import AppConfig,ensure_user_configuration
from van_display import VanDisplay

class GaugeTests(unittest.TestCase):
    def tearDown(self):gc.collect()
    def test_shared_and_missing_values(self):
        for standard in ('a179','a058',*(f'legacy_{n}' for n in range(14))):
            snapshot=decode_frame(bytes(DecoderConfig(data_standard=standard).frame_length),DecoderConfig(data_standard=standard))
            self.assertEqual(len(readings(snapshot)),10)
            self.assertEqual(readings(snapshot)['RPM'],snapshot.rpm)
        self.assertIsNone(readings(SimpleNamespace(sensors={'RPM':math.nan}))['RPM'])
        self.assertTrue(all(v is None for v in readings(None).values()))

    @patch.object(VanDisplay,'work_area',new=lambda self:(0,0,3000,1200))
    def test_navigation_numeric_insets_and_resize(self):
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            settings=AppConfig.load(ensure_user_configuration(Path(folder)/'config.toml'))
            ui=VanDisplay(root,settings=settings,offline=True,log_directory=Path(folder)/'logs')
            try:
                root.deiconify();ui.nav_buttons['Gauges'].invoke();root.update()
                self.assertEqual(ui.active_page,'Gauges')
                ui.latest_snapshot=SimpleNamespace(sensors={'RPM':9000,'O2':.1,'BLM':100})
                for width,height in ((760,920),(1500,700)):
                    root.geometry(f'{width+ui.sidebar_expanded_width}x{height}');root.update()
                    ui.paint()
                    labels=[ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all() if ui.canvas.type(i)=='text']
                    self.assertIn('9000 RPM',labels) # Clamp needle only, never the reading.
                    self.assertIn('0.100 V',labels)
                    self.assertIn('— kPa',labels)
                    self.assertEqual(sum(label.startswith(tuple(g[0]+' · ' for g in GAUGES)) for label in labels),10)
                    self.assertFalse(any(label=='ACRONYM' for label in labels))
                ui.show_dashboard();root.update();ui.paint()
                labels=[ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all() if ui.canvas.type(i)=='text']
                self.assertIn('ACRONYM',labels)
            finally:ui.close();root.mainloop()

if __name__=='__main__':unittest.main()
