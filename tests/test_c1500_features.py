import gc
import hashlib
import json
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace
import tempfile
import threading
import time
import tkinter as tk
import unittest
import urllib.error
from unittest.mock import patch

from g2500_aldl.c1500 import supports_vehicle, measurements, tps_calibration_color
from g2500_aldl.c1500_advisor import MisfireDetector, parse_winaldl_log, analyze_log_locally, query_gemini_api
from g2500_aldl.c1500_logging import C1500Logger, make_logger
from g2500_aldl.c1500_tuning import BLMTunerTracker, estimate_pressure_adjustment
from g2500_aldl.configuration import AppConfig, ensure_user_configuration
from g2500_aldl.decoder import DecoderConfig, decode_frame
from g2500_aldl.logging_io import WinALDLLogger, format_log_row, log_header
from g2500_aldl.logs import read_winaldl_log, validate_winaldl_log
from g2500_aldl.nominals import sensor_references
from g2500_aldl.vehicle_catalog import APPLICATIONS
from van_display import VanDisplay, display_values


class AdvisorStatusTest(unittest.TestCase):
    def test_profile_checks(self):
        from g2500_aldl.c1500_advisor_view import recording_status
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sample.txt'
            def status():
                return recording_status(settings(), folder, path)
            self.assertIn('No metadata', status()[0])
            metadata = path.with_suffix('.meta.toml')
            metadata.write_text('[decoder]\ndata_standard="a058"')
            self.assertFalse(status()[1])
            metadata.write_text('[decoder]\ndata_standard="a179"')
            self.assertIn('Recorded a179', status()[0])
            metadata.write_text('[')
            self.assertTrue(status()[1])


def snapshot(rpm=600, *, standard='a058', closed=True, knock=0, integrator=128):
    raw=bytearray(20)
    raw[3]=20;raw[4]=47;raw[6]=90;raw[7]=rpm//25;raw[8]=28
    raw[9]=integrator;raw[10]=100;raw[14]=128 if closed else 0
    raw[15]=135;raw[17]=knock;raw[18]=128
    return decode_frame(bytes(raw),DecoderConfig(data_standard=standard))


def settings(standard='a058'):
    return SimpleNamespace(decoder=DecoderConfig(data_standard=standard),
        vehicle=dict(year=1991,make='GMC',model='C1500',engine='5.7L TBI',drive='2WD',transmission='700R4'))


def write_log(folder, rows, standard='a058'):
    config=DecoderConfig(data_standard=standard)
    path=Path(folder)/'20261225_220000_LOG.txt'
    path.write_bytes(log_header(config)+b''.join(format_log_row(s,t) for t,s in rows))
    return path


class ScopeTests(unittest.TestCase):
    def test_ecm_selection_including_manual_is_the_gate(self):
        enabled={'a058','winaldl1227747','legacy_0'}
        for standard in ('a058','a179','winaldl','winaldl1227747',*(f'legacy_{i}' for i in range(14))):
            with self.subTest(standard=standard):
                self.assertEqual(supports_vehicle(DecoderConfig(data_standard=standard)),standard in enabled)
        for a in APPLICATIONS:
            self.assertEqual(supports_vehicle(DecoderConfig(data_standard=a.standard)),a.standard in enabled)

    def test_other_families_match_committed_behavior(self):
        fixtures=json.loads(Path(__file__).with_name('fixtures').joinpath('unchanged-ecm-families.json').read_text())
        for standard,expected in fixtures['sha256'].items():
            with self.subTest(standard=standard):
                config=DecoderConfig(data_standard=standard)
                s=decode_frame(bytes(range(config.frame_length)),config)
                ui=VanDisplay.__new__(VanDisplay);ui.settings=SimpleNamespace(decoder=config)
                vehicles=[{}]+[dict(year=a.year,model=a.description,engine=a.engine) for a in APPLICATIONS if a.standard==standard]
                value=dict(rows=ui.rows(),latest=display_values(s,True),older=display_values(s),
                           nominals=[sensor_references(config,v) for v in vehicles],log=format_log_row(s,1.4).hex())
                self.assertEqual(hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest(),expected)
                self.assertNotIn(b'DERIVED:',log_header(config))

    def test_common_accessors_support_all_three_paths(self):
        for standard in ('a058','winaldl1227747','legacy_0'):
            m=measurements(snapshot(standard=standard))
            self.assertEqual(m.rpm,600)
            self.assertAlmostEqual(m.tps_voltage,28*.0196)
            self.assertEqual(m.block_learn,128)
            self.assertEqual(sensor_references(DecoderConfig(data_standard=standard),{})['RPM'],'550-650 RPM')


class AdvisorTests(unittest.TestCase):
    def test_closed_loop_uses_bit_not_label_and_excludes_stopped_frames(self):
        with tempfile.TemporaryDirectory() as td:
            for standard in ('a058','winaldl1227747','legacy_0'):
                rows=[(i*1.4,snapshot(standard=standard)) for i in range(5)]
                rows += [(7,snapshot(0,standard=standard)),(8.4,snapshot(0,standard=standard))]
                path=write_log(td,rows,standard)
                data=parse_winaldl_log(path,settings(standard))
                self.assertEqual(data.closed_loop_pct,100)
                self.assertEqual(data.running_rows,5)
                self.assertEqual(len(data.warm_idle),5)

    def test_trim_direction_and_knock_wrap_are_not_guessed(self):
        with tempfile.TemporaryDirectory() as td:
            rows=[(i*1.4,snapshot(knock=254 if i==0 else 1,integrator=112)) for i in range(5)]
            path=write_log(td,rows)
            data=parse_winaldl_log(path,settings())
            self.assertEqual(data.knock_changes,3)
            report=analyze_log_locally(path,settings())
            self.assertIn('INT: subtracting fuel',report)
            self.assertIn('BLM: within',report)
            self.assertNotIn('INT: adding fuel',report)

    def test_no_warm_idle_does_not_diagnose_driving_average_as_idle(self):
        with tempfile.TemporaryDirectory() as td:
            path=write_log(td,[(i*1.4,snapshot(2000)) for i in range(6)])
            report=analyze_log_locally(path,settings())
            self.assertIn('Insufficient warm-idle data',report)
            self.assertNotIn('RPM: 2000',report)
            with self.assertRaises(ValueError):analyze_log_locally(path,settings('a179'))

    def test_partial_tail_and_faults_preserve_complete_rows(self):
        with tempfile.TemporaryDirectory() as td:
            raw=bytearray(snapshot().raw);raw[11]=4
            path=write_log(td,[(0,decode_frame(raw,DecoderConfig(data_standard='a058')))])
            with path.open('ab') as stream:stream.write(b'1.4\t0\t')
            data=parse_winaldl_log(path,settings())
            self.assertEqual(data.total_rows,1)
            self.assertTrue(data.warning)
            self.assertTrue(any(s.startswith('22:') for s in data.dtcs))

    def test_detector_cannot_count_stops_or_compare_across_a_gap(self):
        detector=MisfireDetector()
        for i in range(5):self.assertEqual(detector.update(600,33,0,.7,i*1.4),(False,0))
        self.assertEqual(detector.update(550,36,0,.1,7),(True,1))
        self.assertEqual(detector.update(550,36,0,.1,8.4),(True,1))
        self.assertEqual(detector.update(0,100,0,.1,9.8),(False,1))
        detector.reset()
        for i in range(5):detector.update(600,33,0,.7,i*1.4)
        self.assertEqual(detector.update(500,40,0,.1,20),(False,0))

    def test_gemini_error_is_redacted_and_key_is_not_in_url(self):
        error=urllib.error.HTTPError('https://example.invalid',403,'denied',{},None)
        with patch('g2500_aldl.c1500_advisor.urllib.request.urlopen',side_effect=error) as call:
            with self.assertRaisesRegex(RuntimeError,'HTTP 403'):query_gemini_api('summary','private-test-key')
            request=call.call_args.args[0]
            self.assertNotIn('private-test-key',request.full_url)
            self.assertEqual(request.get_header('X-goog-api-key'),'private-test-key')


class SessionLoggingTests(unittest.TestCase):
    def test_queued_restart_boundaries_keep_zero_rpm_tail_and_raw_bytes(self):
        entered,release=threading.Event(),threading.Event()
        original=C1500Logger._write_all
        def block(file,data):
            if not entered.is_set():entered.set();release.wait(3)
            original(file,data)
        with tempfile.TemporaryDirectory() as td,patch.object(C1500Logger,'_write_all',staticmethod(block)):
            logger=C1500Logger(td,decoder_config=DecoderConfig(data_standard='a058'),retry_seconds=.01)
            samples=[snapshot(600),snapshot(575),snapshot(0),snapshot(0),snapshot(700),snapshot(625)]
            start=time.monotonic()-20
            try:
                logger.submit(samples[0],start);self.assertTrue(entered.wait(3))
                for i,s in enumerate(samples[1:],1):logger.submit(s,start+i*1.4)
            finally:release.set();self.assertTrue(logger.close())
            paths=sorted(Path(td).glob('*_LOG.txt'))
            self.assertEqual(len(paths),2)
            groups=[list(read_winaldl_log(p)) for p in paths]
            self.assertEqual([[r.snapshot.rpm for r in g] for g in groups],[[600,575,0,0],[700,625]])
            self.assertEqual([r.snapshot.raw for g in groups for r in g],[s.raw for s in samples])
            self.assertEqual(groups[1][0].time_seconds,0)
            self.assertIn('DERIVED:TPS_V',groups[0][0].columns)
            self.assertIn('DERIVED:MISFIRE_CNT',groups[0][0].columns)
            self.assertTrue(all(validate_winaldl_log(p).mismatch_counts['us']==0 for p in paths))

    def test_lazy_start_and_all_family_paths(self):
        with tempfile.TemporaryDirectory() as td:
            for standard in ('a058','winaldl1227747','legacy_0'):
                logger=make_logger(settings(standard),td)
                self.assertIsInstance(logger,C1500Logger)
                self.assertEqual(logger.status()['path'],'')
                logger.submit(snapshot(standard=standard));self.assertTrue(logger.close())
                self.assertEqual(len(list(read_winaldl_log(logger.path))),1)
            ordinary=make_logger(settings('a179'),td)
            self.assertIs(type(ordinary),WinALDLLogger)
            self.assertEqual(ordinary.directory,Path(td));self.assertTrue(ordinary.close())

    def test_extended_logs_import_into_database_and_saved_gauge_ranges(self):
        from g2500_aldl.gauge_history import GaugeHistory
        from obd1and2.archive import ArchiveStore
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'1227747'/'logs'
            cfg=DecoderConfig(data_standard='a058')
            logger=C1500Logger(folder,decoder_config=cfg)
            s=snapshot();raw=bytearray(s.raw);raw[1:3]=bytes((1,2))
            s=decode_frame(bytes(raw),cfg)
            logger.submit(s,100);self.assertIsNotNone(logger.live_features(100))
            self.assertEqual(logger.live_features(100)[1][1],0)
            self.assertIsNone(logger.live_features(101));self.assertTrue(logger.close())
            store=ArchiveStore(Path(td)/'database.sqlite3')
            try:
                store.add_root(folder);store.scan()
                self.assertEqual(store.db.execute('SELECT count(*) FROM samples').fetchone()[0],1)
            finally:store.close()
            with patch('g2500_aldl.gauge_history.threading.Thread.start'):
                history=GaugeHistory(td,cfg,extra_directories=(folder,))
            history.scan()
            self.assertEqual(history.ranges(s)['RPM'],(600,600))
            history.request_close()

    def test_recovery_retains_session_rows(self):
        original=C1500Logger._open
        with tempfile.TemporaryDirectory() as td:
            blocked=Path(td)/'blocked'
            def fail(logger,directory):
                if directory==blocked:raise PermissionError('offline')
                return original(logger,directory)
            with patch.object(C1500Logger,'_open',fail),patch('g2500_aldl.c1500_logging.tempfile.gettempdir',return_value=td):
                logger=C1500Logger(blocked,decoder_config=DecoderConfig(data_standard='a058'),retry_seconds=.01)
                logger.submit(snapshot());logger.submit(snapshot(0));logger.submit(snapshot(700))
                logger.request_close(.02);self.assertTrue(logger.done.wait(3))
                self.assertEqual(logger.status()['pending'],0)
                self.assertIn('Recovered',logger.status()['error'])
                self.assertEqual(sum(len(list(read_winaldl_log(p))) for p in (Path(td)/'ALDLai-recovery').glob('*_LOG.txt')),3)


class TuningTests(unittest.TestCase):
    def test_pressure_requires_measurement_and_rate_handles_wrap_and_gap(self):
        self.assertAlmostEqual(estimate_pressure_adjustment(128,13),13)
        self.assertAlmostEqual(estimate_pressure_adjustment(112,13),13*(112/128)**2)
        with self.assertRaises(ValueError):estimate_pressure_adjustment(-10,13)
        tracker=BLMTunerTracker()
        tracker.update(0,600,33,128,254,True)
        packet=tracker.update(2,600,33,128,2,True)
        self.assertEqual(packet['o2_crosses_per_10s'],20)
        self.assertEqual(packet['grid'][0],128)
        self.assertIsNone(tracker.update(20,600,33,128,30,True)['o2_crosses_per_10s'])


class AdvisorUITests(unittest.TestCase):
    def tearDown(self):gc.collect()

    def test_family_gates_sidebar_and_table_and_scope_can_change(self):
        root=tk.Tk();root.withdraw()
        with tempfile.TemporaryDirectory() as td:
            config=AppConfig.load(ensure_user_configuration(Path(td)/'config.toml'))
            ui=VanDisplay(root,settings=config,offline=True,log_directory=Path(td)/'logs')
            try:
                self.assertNotIn('AI Advisor',ui.nav_buttons)
                for standard in ('a058','legacy_0','a179'):
                    ui.settings=replace(config,decoder=DecoderConfig(data_standard=standard))
                    ui.reset_disturbance();ui.refresh_feature_scope()
                    enabled=standard!='a179'
                    self.assertEqual('AI Advisor' in ui.nav_buttons,enabled)
                    self.assertEqual(any(r[1]=='Stumble Cnt' for r in ui.rows()),enabled)
                    if enabled:
                        ui.show_advisor();root.update_idletasks()
                        self.assertIn('AI Advisor',ui.pages)
                        s=snapshot(standard=standard)
                        values=display_values(s,latest=True,show_tps_voltage=ui.features_enabled)
                        index=8 if standard=='legacy_0' else 6
                        # Determine the legacy sensor index from the actual definition.
                        if standard=='legacy_0':index=list(s.sensors).index('TPS')
                        self.assertIn('V)',values[index])
                self.assertEqual(ui.active_page,'Focused')
                self.assertNotIn('AI Advisor',ui.pages)
            finally:ui.close();root.mainloop()


if __name__=='__main__':unittest.main()
