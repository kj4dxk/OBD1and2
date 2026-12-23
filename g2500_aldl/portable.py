"""Exercise the packaged app on a fresh configuration without touching USB/MQTT."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time


def smoke_test(output):
    report={'frozen':bool(getattr(sys,'frozen',False)), 'ok':False}
    try:
        import tkinter as tk
        from . import __version__, decode_frame
        from .decoder import DecoderConfig
        from .legacy import PROFILES
        from .selection import selection_required,save_selection
        from .vehicle_catalog import APPLICATIONS
        from .configuration import ensure_user_configuration, AppConfig, read_toml
        from .ftdi import D2XXAPI
        from .logs import read_winaldl_log
        from .mqtt import MQTTConfig, discovery_messages
        from van_display import VanDisplay
        import paho.mqtt.client as mqtt
        with TemporaryDirectory(prefix='ALDLai-portable-test-') as directory:
            folder=Path(directory)
            config_path=ensure_user_configuration(folder/'ALDLai'/'config.toml')
            settings=AppConfig.load(config_path)
            assert settings.serial_number=='auto'
            assert 'mqtt' not in read_toml(config_path)
            assert selection_required(config_path)
            chosen=next(a for a in APPLICATIONS if 'G2500 Vandura' in a.description)
            save_selection(chosen,config_path)
            assert not selection_required(config_path)
            for profile in PROFILES:
                cfg=DecoderConfig(data_standard='legacy_'+str(profile['index']))
                sample=decode_frame(bytes(cfg.frame_length),cfg)
                assert len(sample.sensors)==len(profile['sensors'])
                assert discovery_messages(MQTTConfig('localhost','test','test'),cfg)
            assert hasattr(mqtt,'CallbackAPIVersion')
            assert len(discovery_messages(MQTTConfig('localhost','test','test')))==68
            resources=Path(__file__).resolve().parents[1]
            if report['frozen']:
                report['build']=json.loads((resources/'build-info.json').read_text(encoding='utf-8'))
                runtime = f'python{sys.version_info.major}{sys.version_info.minor}.dll'
                assert (resources / runtime).is_file(), runtime
                assert report['build']['python'] == sys.version.split()[0]
                assert report['build']['version'] == __version__
                assert (resources/'third_party_licenses/pyserial-LICENSE.txt').is_file()
            for name in ('research/A179.DS','research/A058.DS',
                         'assets/ALDLai.ico','assets/ALDLai.png',
                         'g2500_aldl/legacy_profiles.json','g2500_aldl/applicability.json',
                         'LICENSING.md','LICENSE-ORIGINAL-CC-BY-SA-3.0.txt'):
                assert (resources/name).is_file(), name
            root=tk.Tk()
            callback_errors=[]
            root.report_callback_exception=lambda kind,error,trace:callback_errors.append(str(error) or kind.__name__)
            ui=VanDisplay(root,settings=settings,offline=True,log_directory=folder/'WinALDL')
            assert ui.icon_error is None
            raw=bytearray(23);raw[1:3]=bytes([22,229]);raw[4]=100;raw[7]=30
            raw[9]=128;raw[15]=135;raw[18]=128
            snapshot=decode_frame(raw,settings.decoder)
            received=time.monotonic()
            ui.logger.submit(snapshot,received)
            ui.maps.observe(snapshot,received)
            ui.messages.put(('frame',('12:00:00',snapshot,received)))
            loggers=[ui.logger]
            def switch(length):
                import threading
                assert ui.logger.close()
                change={'settings':ui.settings.for_frame_length(length),
                        'ready':threading.Event(),'received':time.monotonic()}
                ui.activate_profile(change)
                assert change['ready'].is_set() and 'error' not in change
                loggers.append(ui.logger)
                sample=decode_frame(raw[:length],ui.settings.decoder)
                now=time.monotonic()
                ui.logger.submit(sample,now)
                ui.messages.put(('frame',('12:00:01',sample,now)))
            root.after(500,lambda:switch(20))
            root.after(1000,lambda:switch(23))
            def navigation():
                ui.configure_vehicle()
                assert ui.config_view.winfo_manager()=='pack'
                assert not ui.dashboard.winfo_manager()
                assert ui.config_view.year_list.winfo_class()=='Treeview'
                assert ui.config_view.engine_list.winfo_class()=='Treeview'
                report['touch_choices']=True
                assert ui.window_icon is not None and len(ui.window_icon.handles)==2
                assert ui.window_icon.error is None
                report['native_window_icons']=True
                ui.show_gauges();root.update_idletasks();ui.paint()
                rendered=[ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all() if ui.canvas.type(i)=='text']
                from .gauges import GAUGES
                assert sum(text.startswith(tuple(g[0]+' · ' for g in GAUGES)) for text in rendered)==10
                report['gauges']=True
                ui.show_maps();root.update_idletasks();ui.paint()
                assert ui.pages['Maps'].winfo_manager()=='pack'
                assert ui.maps.view('BLM')[1]
                report['maps']=True
                ui.pages['Maps'].buttons['ALDL'].invoke()
                root.update_idletasks()
                ui.paint()
                assert ui.pages['Maps'].metric == 'ALDL'
                report['aldl_stream_view'] = True
                ui.pages['Maps'].buttons['IAC'].invoke();root.update_idletasks();ui.paint()
                assert len(ui.pages['Maps'].iac_view.panels)==2
                report['iac_maps']=True
                ui.pages['Maps'].buttons['TPS'].invoke();root.update_idletasks();ui.paint()
                assert len(ui.pages['Maps'].tps_view.panels)==2
                report['tps_maps']=True
                ui.pages['Maps'].buttons['O2'].invoke();root.update_idletasks();ui.paint()
                assert [p.metric for p in ui.pages['Maps'].o2_view.panels]==['O2','O2_TPS']
                assert all(len(p.legend.find_withtag('legend-value'))==5 for p in ui.pages['Maps'].o2_view.panels)
                report['o2_maps']=True
                ui.configure_vehicle()
                from .connections import available_ports
                assert isinstance(available_ports(),tuple)
                assert ui.config_view.connection.port_list.winfo_class()=='Treeview'
                assert not hasattr(ui.config_view.connection,'backend_buttons')
                assert ui.config_view.save_button.pack_info()['side']=='right'
                report['com_support']=True
                report['unified_adapter_list']=True
                ui.menu_button.invoke();root.update_idletasks()
                assert ui.sidebar_collapsed and ui.sidebar.winfo_width()==ui.sidebar_collapsed_width
                assert ui.config_view.winfo_manager()=='pack'
                ui.menu_button.invoke()
                ui.show_focused();root.update_idletasks();ui.paint()
                assert not ui.footer.winfo_manager()
                rendered=[ui.canvas.itemcget(i,'text') for i in ui.canvas.find_all() if ui.canvas.type(i)=='text']
                assert 'FAULT CODES' not in rendered and ui.settings.title not in rendered
                ui.clear_faults()
                assert ui.pages['Clear Faults'].winfo_manager()=='pack'
                ui.show_log()
                assert ui.log_path is not None and ui.log_path_entry.get()
                report['focused_view']=True
                report['log_page']=True;report['app_icon']=True
                ui.show_dashboard()
            root.after(1200,navigation)
            def finish():
                report['gui_visible']=bool(root.winfo_ismapped())
                report['frames_displayed']=ui.frame_count
                ui.close()
            root.after(1500,finish)
            root.mainloop()
            assert not callback_errors, callback_errors
            # UI receipt can straddle the scheduled profile changes on slower
            # machines; exact per-profile acquisition is checked in the logs below.
            assert report['gui_visible'] and 1<=report['frames_displayed']<=3
            rows=[list(read_winaldl_log(logger.status()['path'])) for logger in loggers]
            assert [len(group) for group in rows]==[1,1,1]
            assert [len(group[0].snapshot.raw) for group in rows]==[23,20,23]
            assert all(group[0].snapshot.rpm==750 for group in rows)
            assert ui.logger.done.is_set()
            assert ui.maps.done.is_set()
            assert len(list((folder/'WinALDL').glob('map-*.json')))==4
            report.update(version=__version__,first_run_config=True,mqtt_bundled=True,
                          log_round_trip=True,graceful_close=True,profile_switches=2,
                          decoder_families=len(PROFILES),config_navigation=True,selection_persistence=True,
                          collapsible_sidebar=True)
            try:
                devices=D2XXAPI().list_devices()
                report['driver_available']=True
                report['ft232r_count']=sum(device.device_type==5 for device in devices)
            except OSError:
                report['driver_available']=False
            report['ok']=True
    except Exception as exc:
        import traceback
        report['error']=str(exc)
        report['traceback']=traceback.format_exc()
    Path(output).write_text(json.dumps(report,indent=2),encoding='utf-8')
    if not report['ok']:raise SystemExit(1)
