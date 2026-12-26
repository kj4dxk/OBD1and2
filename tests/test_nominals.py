import gc,tempfile,unittest
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace
import tkinter as tk
from unittest.mock import patch
from g2500_aldl.decoder import DecoderConfig,decode_frame
from g2500_aldl.nominals import sensor_references,flag_reference,is_reference_pulse
from g2500_aldl.configuration import AppConfig,ensure_user_configuration
from g2500_aldl.vehicle_catalog import APPLICATIONS
from van_display import VanDisplay,display_values,flag_relevance

class NominalTests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_all_catalog_choices_and_calibration_exceptions(self):
        for application in APPLICATIONS:
            with self.subTest(application=application):
                cfg=DecoderConfig(data_standard=application.standard)
                refs=sensor_references(cfg,dict(year=application.year,engine=application.engine,model=application.description))
                self.assertEqual(refs['SPEED'],'0 MPH')
                self.assertEqual(refs.get('O2',refs.get('O2AVG')),'0.450 V')
                self.assertEqual(refs['PROMID'],'')
                if 'BLM' in refs:self.assertEqual(refs['BLM'],'0 %')
        self.assertEqual(sensor_references(DecoderConfig(data_standard='legacy_4'),{})['Coolant Temp'],'')
        self.assertEqual(sensor_references(DecoderConfig(data_standard='legacy_1'),{})['BPW'],'')
        self.assertEqual(sensor_references(DecoderConfig(data_standard='legacy_3'),{})['BPW'],'')
        self.assertEqual(sensor_references(DecoderConfig(data_standard='legacy_8'),{})['RPM'],'825-975 RPM')
        self.assertEqual(sensor_references(DecoderConfig(data_standard='a058'),dict(year=1991,model='GMC C1500 TBI',engine='5.7L TBI'))['RPM'],'550-650 RPM')
        self.assertEqual(sensor_references(DecoderConfig(data_standard='a179'),dict(model='G2500',engine='5.7L TBI'))['IAC'],'5-30 steps')
        refs=sensor_references(DecoderConfig(data_standard='legacy_13'),{},SimpleNamespace(sensors={'Idle RPM':637.5}))
        self.assertEqual(refs['RPM'],'637.5 RPM')
        self.assertEqual(flag_reference('Not used'),'')
        self.assertEqual(flag_reference('Clear Flood'),'0')
        self.assertEqual(flag_reference('Park/Neutral'),'1')
        self.assertTrue(is_reference_pulse('Distributor Reference Pulse Occurred'))
        self.assertFalse(is_reference_pulse('Mixture Control Solenoid'))

    @patch.object(VanDisplay,'work_area',new=lambda self:(0,0,3000,1200))
    def test_every_family_renders_nominal_on_both_pages(self):
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            settings=AppConfig.load(ensure_user_configuration(Path(folder)/'config.toml'))
            ui=VanDisplay(root,settings=settings,offline=True,log_directory=Path(folder)/'logs')
            try:
                root.deiconify();root.update()
                for family in range(14):
                    ui.settings=replace(settings,decoder=DecoderConfig(data_standard=f'legacy_{family}'),vehicle=dict(year='Not listed',make='GM',model='Manual ECM',engine='Not listed'))
                    sample=decode_frame(bytes([255])*ui.settings.decoder.frame_length,ui.settings.decoder)
                    ui.history.clear()
                    ui.history.appendleft(('12:00:00',display_values(sample),display_values(sample,latest=True),flag_relevance(sample),100))
                    for page in ('Dashboard','Focused'):
                        ui.show_page(page);root.update_idletasks()
                        with patch.object(ui,'draw_binary',wraps=ui.draw_binary) as binary:
                            ui.paint()
                        # Every ordinary status nominal follows the latest
                        # state and relevance, including fixed A/C/TCC refs.
                        calls={}
                        for call in binary.call_args_list:
                            args=call.args
                            calls.setdefault(args[1],[]).append(args)
                        for group in calls.values():
                            if len(group)==2:
                                self.assertEqual(group[0][2:],group[1][2:],(family,page,group))
                        labels=[ui.canvas.itemcget(item,'text') for item in ui.canvas.find_all() if ui.canvas.type(item)=='text']
                        self.assertIn('NOMINAL',labels,(family,page))
                        self.assertIn('0.450 V',labels,(family,page))
                        self.assertIn('0 MPH',labels,(family,page))
                        unused_labels={row[2] for row in ui.rows() if row[0]=='flag' and any(term in row[2].casefold() for term in ('not used','unused'))}
                        for item in ui.canvas.find_all():
                            if ui.canvas.type(item)!='text':continue
                            label=ui.canvas.itemcget(item,'text')
                            if label not in unused_labels:continue
                            y=ui.canvas.coords(item)[1]
                            row_text=[ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all() if ui.canvas.type(i)=='text' and abs(ui.canvas.coords(i)[1]-y)<.01 and ui.canvas.itemcget(i,'text')]
                            self.assertEqual(len(row_text),2,(family,page,row_text)) # Labels only; no nominal or sample icons.
            finally:ui.close();root.mainloop()

if __name__=='__main__':unittest.main()
