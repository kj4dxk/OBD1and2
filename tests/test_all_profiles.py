import json,math,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
from g2500_aldl.decoder import DecoderConfig,decode_frame
from g2500_aldl.legacy import PROFILES
from g2500_aldl.configuration import ensure_user_configuration,AppConfig,read_toml
from g2500_aldl.selection import selection_required,save_selection
from g2500_aldl.vehicle_catalog import APPLICATIONS,application_notes
from g2500_aldl.logging_io import WinALDLLogger
from g2500_aldl.logs import read_winaldl_log,validate_winaldl_log
from g2500_aldl.mqtt import snapshot_packet,discovery_messages,MQTTConfig
from g2500_aldl.transport import UARTFrameDecoder
from van_display import VanDisplay,display_values,flag_relevance

class AllProfilesTests(unittest.TestCase):
    def tearDown(self):
        import gc
        gc.collect()
    def test_original_x86_sensor_outputs_all_families(self):
        vectors=json.loads((Path(__file__).parent/'fixtures/all-profiles-oracle.json').read_text())
        for v in vectors:
            s=decode_frame(bytes.fromhex(v['hex']),DecoderConfig(data_standard=f"legacy_{v['profile']}"))
            for value,expected in zip(s.sensors.values(),v['values']):
                if value is not None:self.assertTrue(math.isclose(value,expected,rel_tol=2e-5,abs_tol=3e-4),(v,value,expected))

    def test_every_family_display_log_and_mqtt_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            for p in PROFILES:
                cfg=DecoderConfig(data_standard=f"legacy_{p['index']}")
                sample=decode_frame(bytes([255])*cfg.frame_length,cfg)
                self.assertEqual(len(sample.raw_fields),cfg.frame_length)
                ui=VanDisplay.__new__(VanDisplay)
                ui.settings=type('Settings',(),{'decoder':cfg})()
                values=display_values(sample)
                for row in ui.rows():
                    if row[0] in ('data','flag'):self.assertLess(row[3],len(values)-1)
                self.assertEqual(len(flag_relevance(sample)),len(sample.flags))
                packet=snapshot_packet(sample)
                discovery=discovery_messages(MQTTConfig('localhost','test','test'),cfg)
                topics=[topic for topic,_ in discovery]
                self.assertEqual(len(topics),len(set(topics)))
                self.assertIn('fault_codes',packet)
                logger=WinALDLLogger(directory=directory,decoder_config=cfg)
                logger.submit(sample);self.assertTrue(logger.close())
                path=logger.status()['path'];self.assertTrue(path,logger.status())
                loaded=list(read_winaldl_log(path))
                self.assertEqual(loaded[0].snapshot.sensors,sample.sensors)
                self.assertEqual(loaded[0].snapshot.raw,sample.raw)
                self.assertIn('us',validate_winaldl_log(path).compatible_units)

    def test_7148_multiplexing_and_missing_sensors(self):
        cfg=DecoderConfig(data_standard='legacy_11');raw=bytearray(range(25))
        normal=decode_frame(raw,cfg)
        self.assertIsNone(normal.sensors['Spark Advance (10k mode only)'])
        raw[0]|=32;tenk=decode_frame(raw,cfg)
        self.assertIsNotNone(tenk.sensors['Spark Advance (10k mode only)'])
        self.assertIsNone(tenk.sensors['Knock Retard (Not in 10k mode)'])
        self.assertEqual(tenk.register('MCUIO3 (Not in 10k mode)'),raw[23])
        self.assertEqual(normal.register('MCUIO3 (Not in 10k mode)'),0)
        self.assertNotIn('Battery Voltage',decode_frame(bytes(20),DecoderConfig(data_standard='legacy_3')).sensors)

    def test_fixed_25_byte_transport(self):
        def uart(payload):
            bits=[1]*12
            for byte in payload:bits += [0]+[(byte>>i)&1 for i in range(7,-1,-1)]
            return bytes(0 if bit else 16 for bit in bits)
        raw=bytes(range(25));decoder=UARTFrameDecoder(frame_length=25)
        events=decoder.feed(uart(raw)+uart(raw))
        self.assertTrue(any(e.valid and e.payload==raw for e in events))

    def test_selection_persists_and_resets_if_config_moves(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'config.toml'
            self.assertTrue(selection_required(path))
            ensure_user_configuration(path)
            with path.open('a') as f:f.write('\n[mqtt]\nhost="example.invalid"\nusername="test"\npassword="kept"\n')
            for a in [a for a in APPLICATIONS if a.year=='Not listed']:
                save_selection(a,path)
                self.assertFalse(selection_required(path))
                settings=AppConfig.load(path)
                self.assertEqual(settings.decoder.data_standard,a.standard)
                self.assertFalse(settings.auto_profile)
                self.assertEqual(read_toml(path)['mqtt']['password'],'kept')
            renamed=path.with_name('renamed.toml');path.rename(renamed)
            self.assertTrue(selection_required(path));self.assertTrue(selection_required(renamed))
            new=next(a for a in APPLICATIONS if 'G2500 Vandura' in a.description)
            save_selection(new,path)
            self.assertEqual(AppConfig.load(path).decoder.data_standard,'a179')
            path.unlink();self.assertTrue(selection_required(path))

    def test_failed_save_preserves_old_config(self):
        with tempfile.TemporaryDirectory() as folder:
            path=ensure_user_configuration(Path(folder)/'config.toml');original=path.read_bytes()
            with patch('g2500_aldl.selection.os.replace',side_effect=OSError('test')):
                with self.assertRaises(OSError):save_selection(APPLICATIONS[0],path)
            self.assertEqual(path.read_bytes(),original)
            self.assertTrue(selection_required(path))

    def test_application_notes_and_ambiguous_year_engine(self):
        choices=[a for a in APPLICATIONS if a.year=='1986' and a.engine=='2.8L']
        self.assertGreater(len({a.standard for a in choices}),1)
        self.assertEqual({f'legacy_{p["index"]}' for p in PROFILES},
                         {a.standard for a in APPLICATIONS if a.year=='Not listed'})
        self.assertTrue(all(application_notes(a) for a in APPLICATIONS))

    def test_manual_alias_and_older_saved_engine_label(self):
        manual={(a.engine,a.description,a.standard,a.ecu) for a in APPLICATIONS if a.year=='Manual'}
        unlisted={(a.engine,a.description,a.standard,a.ecu) for a in APPLICATIONS if a.year=='Not listed'}
        self.assertEqual(manual,unlisted)
        self.assertEqual({a[0] for a in manual},{'N/A'})
        with tempfile.TemporaryDirectory() as directory:
            path=ensure_user_configuration(Path(directory)/'config.toml')
            for year in ('Manual','Not listed'):
                application=next(a for a in APPLICATIONS if a.year==year)
                save_selection(application,path)
                self.assertEqual(AppConfig.load(path).vehicle['engine'],'N/A')
                self.assertFalse(selection_required(path))
            path.write_text(path.read_text().replace('engine = "N/A"','engine = "Not listed"'))
            self.assertFalse(selection_required(path))
            self.assertEqual(AppConfig.load(path).vehicle['engine'],'N/A')

    @patch.object(VanDisplay,'work_area',new=lambda self:(0,0,3000,1200))
    def test_real_tk_paints_all_families_and_config_restarts_cleanly(self):
        import tkinter as tk,threading,time
        from van_display import ReferencePulseAverage
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            path=ensure_user_configuration(Path(folder)/'config.toml')
            ui=VanDisplay(root,settings=AppConfig.load(path),offline=True,log_directory=Path(folder)/'logs')
            root.geometry('1100x950');root.deiconify();root.update();root.withdraw()
            self.assertGreater(ui.canvas.winfo_width(),100)
            try:
                for p in PROFILES:
                    self.assertTrue(ui.logger.close())
                    settings=replace(ui.settings,decoder=DecoderConfig(data_standard='legacy_'+str(p['index'])),auto_profile=False)
                    change=dict(settings=settings,ready=threading.Event(),received=time.monotonic())
                    ui.activate_profile(change);self.assertNotIn('error',change)
                    s=decode_frame(bytes(range(settings.decoder.frame_length)),settings.decoder)
                    ui.history.appendleft(('00:00:00',display_values(s),display_values(s,True),flag_relevance(s),50))
                    ui.paint()
                    previous_logger=ui.logger;previous_worker=ui.worker
                    ui.show_focused();root.update_idletasks();ui.paint()
                    shown=[ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all() if ui.canvas.type(i)=='text']
                    self.assertNotIn('FAULT CODES',shown);self.assertNotIn('DTC',shown)
                    self.assertNotIn(ui.settings.title,shown)
                    self.assertNotIn('PROMID', shown)
                    self.assertIn('RPM',shown);self.assertIn('00:00:00',shown)
                    self.assertFalse(ui.footer.winfo_manager())
                    self.assertIs(ui.logger,previous_logger);self.assertIs(ui.worker,previous_worker)
                    for item in ui.canvas.find_all():
                        if ui.canvas.type(item)=='text':self.assertLessEqual(ui.canvas.bbox(item)[3],ui.canvas.winfo_height())
                    ui.show_dashboard();root.update_idletasks();ui.paint()
                    self.assertEqual(ui.footer.winfo_manager(),'pack')
                    self.assertIn('PROMID', [ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all()
                                             if ui.canvas.type(i)=='text'])
                    self.assertIn('FAULT CODES',[ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all() if ui.canvas.type(i)=='text'])
                previous=ui.logger
                a=next(a for a in APPLICATIONS if 'G2500 Vandura' in a.description)
                save_selection(a,path)
                ui.configure_vehicle();root.update_idletasks()
                ui.toggle_sidebar();root.update_idletasks()
                self.assertTrue(ui.sidebar_collapsed)
                self.assertEqual(ui.sidebar.winfo_width(),ui.sidebar_collapsed_width)
                self.assertEqual(ui.config_view.winfo_manager(),'pack')
                self.assertEqual(ui.config_view.save_button.cget('text'),'Save and connect')
                ui.toggle_sidebar();root.update_idletasks()
                self.assertEqual(ui.sidebar.winfo_width(),ui.sidebar_expanded_width)
                self.assertEqual(ui.config_view.save_button.pack_info()['side'],'right')
                self.assertEqual(ui.nav_buttons['Config'].cget('bg'),'#333333')
                self.assertFalse(ui.dashboard.winfo_manager())
                self.assertEqual(ui.config_view.winfo_manager(),'pack')
                ui.open_specification();self.assertFalse(ui.config_view.winfo_manager())
                ui.clear_faults()
                def text_widgets(widget):
                    for child in widget.winfo_children():
                        if child.winfo_class()=='Text':yield child
                        yield from text_widgets(child)
                instructions=next(text_widgets(ui.pages['Clear Faults'])).get('1.0','end')
                for phrase in ('ECM B','ECM I','30 seconds','stored codes remaining','learned fuel corrections'):
                    self.assertIn(phrase,instructions)
                self.assertEqual(list(ui.nav_buttons)[:3],['Config','Dashboard','Focused'])
                ui.show_dashboard();self.assertEqual(ui.dashboard.winfo_manager(),'pack')
                with patch('g2500_aldl.configuration.default_config_path',return_value=path):ui.apply_vehicle(a)
                deadline=time.monotonic()+5
                while ui.settings.decoder.data_standard!='a179' and time.monotonic()<deadline:
                    root.update();time.sleep(.01)
                self.assertEqual(ui.settings.decoder.data_standard,'a179')
                self.assertTrue(previous.done.is_set())
                self.assertIsNone(ui.restart_settings)
                self.assertTrue(ui.offline)
            finally:
                ui.close();root.mainloop()

    def test_actual_chooser_cancel_and_save(self):
        import tkinter as tk
        from g2500_aldl.selection import choose_vehicle
        root=tk.Tk();root.withdraw()
        def click(text):
            def walk(widget):
                for child in widget.winfo_children():
                    if child.winfo_class()=='TButton' and child.cget('text')==text:
                        child.invoke();return True
                    if walk(child):return True
                return False
            self.assertTrue(walk(root))
        try:
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'config.toml'
                root.after(50,lambda:next(child for child in root.winfo_children() if child.winfo_class()=='Toplevel').destroy())
                self.assertIsNone(choose_vehicle(root,path));self.assertFalse(path.exists())
                root.after(50,lambda:click('Save and connect'))
                selected=choose_vehicle(root,path)
                self.assertIn('G2500',selected.description)
                self.assertFalse(selection_required(path))
        finally:root.destroy()

    def test_first_setup_does_not_open_usb_or_mqtt(self):
        import tkinter as tk
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            settings=AppConfig.load(ensure_user_configuration(Path(folder)/'config.toml'))
            with patch('van_display.D2XXAPI') as usb,patch('van_display.MQTTPublisher') as mqtt:
                ui=VanDisplay(root,settings=settings,setup_only=True,log_directory=Path(folder)/'logs')
                self.assertTrue(ui.offline)
                self.assertEqual(ui.config_view.winfo_manager(),'pack')
                self.assertEqual(ui.nav_buttons['Dashboard'].cget('state'),'disabled')
                usb.assert_not_called();mqtt.assert_not_called()
                ui.close();root.mainloop()

if __name__=='__main__':unittest.main()
