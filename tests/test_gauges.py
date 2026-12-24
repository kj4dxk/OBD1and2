import gc,math,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import tkinter as tk
from unittest.mock import patch
from g2500_aldl.gauges import readings,draw,GAUGES,reference_band,reference_labels,idle_target,IDLE_TARGET_COLOR
from g2500_aldl.decoder import DecoderConfig,decode_frame
from g2500_aldl.configuration import AppConfig,ensure_user_configuration
from g2500_aldl.rpm_reference import rpm_warning_reference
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

    def test_reference_conditions_and_point_references(self):
        refs=reference_labels({'RPM':'525 RPM','Coolant Temp':'196-222 °F','MAP':'101.325 kPa'})
        self.assertEqual(reference_band('CT',refs['CT'])[:2],(196,222))
        self.assertEqual(reference_band('RPM',refs['RPM'])[:2],(525,525))
        self.assertIn('stopped',reference_band('MAP',refs['MAP'])[2])
        self.assertIsNone(reference_band('IAC',refs['IAC']))

    def test_idle_target_uses_command_for_both_decoder_paths(self):
        self.assertEqual(idle_target(SimpleNamespace(idle_rpm=562.5)),562.5)
        self.assertEqual(idle_target(SimpleNamespace(sensors={'Idle RPM':700})),700)
        for value in (None,0,-1,float('nan'),float('inf'),True):
            self.assertIsNone(idle_target(SimpleNamespace(idle_rpm=value)))
        self.assertIsNone(idle_target(None))

    def test_white_observed_marks_use_history_and_preserve_live_reading(self):
        root=tk.Tk();root.withdraw();canvas=tk.Canvas(root,width=1500,height=800);canvas.pack()
        try:
            root.deiconify();root.update()
            draw(canvas,SimpleNamespace(sensors={'RPM':675}),'Test',observed_ranges={'RPM':(0,4225),'TPS':(2,103)})
            self.assertEqual(len(canvas.find_withtag('observed_range')),4)
            for i in canvas.find_withtag('observed_range'):self.assertEqual(canvas.itemcget(i,'fill'),'#ffffff')
            minimum=canvas.coords(canvas.find_withtag('RPM_observed_min')[0])
            maximum=canvas.coords(canvas.find_withtag('RPM_observed_max')[0])
            self.assertNotEqual(minimum,maximum)
            self.assertIn('675 RPM',[canvas.itemcget(i,'text') for i in canvas.find_withtag('reading')])
            draw(canvas,None,'No history')
            self.assertFalse(canvas.find_withtag('observed_range'))
        finally:root.destroy()

    def test_idle_target_marker_updates_and_does_not_invent_missing_command(self):
        root=tk.Tk();root.withdraw();canvas=tk.Canvas(root,width=1500,height=800);canvas.pack()
        try:
            root.deiconify();root.update()
            draw(canvas,SimpleNamespace(sensors={'RPM':675,'Idle RPM':550}),'Test')
            label=canvas.find_withtag('idle_target_label')[0]
            self.assertEqual(canvas.itemcget(label,'text'),'Idle target 550 RPM')
            self.assertEqual(canvas.itemcget(label,'fill'),IDLE_TARGET_COLOR)
            old=canvas.coords(canvas.find_withtag('idle_target_marker')[0])
            draw(canvas,SimpleNamespace(sensors={'RPM':675,'Idle RPM':800}),'Test')
            self.assertNotEqual(canvas.coords(canvas.find_withtag('idle_target_marker')[0]),old)
            self.assertIn('675 RPM',[canvas.itemcget(i,'text') for i in canvas.find_withtag('reading')])
            draw(canvas,SimpleNamespace(sensors={'RPM':675,'Idle RPM':800}),'Saved',stale_keys={'RPM'})
            self.assertEqual(canvas.itemcget(canvas.find_withtag('idle_target_marker')[0],'fill'),'#888888')
            draw(canvas,SimpleNamespace(sensors={'RPM':675}),'Test',nominal_references={'RPM':'525 RPM'})
            self.assertFalse(canvas.find_withtag('idle_target_marker'))
            self.assertEqual(canvas.itemcget(canvas.find_withtag('idle_target_label')[0],'text'),'Idle target —')
        finally:root.destroy()

    def test_tach_warning_is_scoped_and_starts_at_4000(self):
        vehicle={'year':'1992','model':'GMC G2500 Vandura','engine':'5.7L'}
        self.assertEqual(rpm_warning_reference(vehicle),4000)
        for change in ({'year':'1991'},{'model':'GMC C1500'},{'engine':'5.0L'}):
            self.assertIsNone(rpm_warning_reference({**vehicle,**change}))
        root=tk.Tk();root.withdraw();canvas=tk.Canvas(root,width=1500,height=800);canvas.pack()
        try:
            root.deiconify();root.update()
            draw(canvas,SimpleNamespace(sensors={'RPM':4225}),'Test',rpm_warning=4000)
            warning=canvas.find_withtag('rpm_warning')
            self.assertEqual(len(warning),1)
            self.assertAlmostEqual(float(canvas.itemcget(warning[0],'extent')),90)
            self.assertAlmostEqual(float(canvas.itemcget(warning[0],'start')),315)
            reading=next(i for i in canvas.find_withtag('reading') if canvas.itemcget(i,'text')=='4225 RPM')
            self.assertEqual(canvas.itemcget(reading,'fill'),'#ff3030')
            draw(canvas,SimpleNamespace(sensors={'RPM':4225}),'Saved',rpm_warning=4000,stale_keys={'RPM'})
            reading=next(i for i in canvas.find_withtag('reading') if canvas.itemcget(i,'text')=='4225 RPM')
            self.assertEqual(canvas.itemcget(reading,'fill'),'#888888')
        finally:root.destroy()

    @patch.object(VanDisplay,'work_area',new=lambda self:(0,0,3000,1200))
    def test_navigation_numeric_insets_and_resize(self):
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            settings=AppConfig.load(ensure_user_configuration(Path(folder)/'config.toml'))
            ui=VanDisplay(root,settings=settings,offline=True,log_directory=Path(folder)/'logs')
            try:
                self.assertEqual(ui.active_page,'Focused')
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
                    self.assertEqual(len(ui.canvas.find_withtag('endpoint')),20)
                    self.assertTrue(ui.canvas.find_withtag('nominal'))
                ui.show_dashboard();root.update();ui.paint()
                labels=[ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all() if ui.canvas.type(i)=='text']
                self.assertIn('ACRONYM',labels)
            finally:ui.close();root.mainloop()

if __name__=='__main__':unittest.main()
