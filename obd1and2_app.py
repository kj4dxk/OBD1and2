"""Portable entry point for the integrated OBD-I/OBD-II application."""
import sys
from pathlib import Path


def run(mode=None,offline=False):
    import tkinter as tk
    from tkinter import ttk,messagebox
    from obd1and2.session import load_config,save_config
    from obd1and2 import __version__
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('kj4dxk.OBD1and2')
    except (AttributeError,OSError):pass
    from obd1and2.application import Application
    root=tk.Tk()
    application=Application(root,mode=mode,offline=offline)
    root.mainloop()


def smoke_test(output):
    """No real COM port opens; exercises packaged UI, parser and log replay."""
    import json,tempfile,tkinter as tk
    from unittest.mock import patch
    from obd1and2 import __version__
    from obd1and2.ui import OBD2Display
    from obd1and2.protocol import parse_messages
    from obd1and2.session import CaptureLog,newest_recording
    report=dict(ok=False,version=__version__,frozen=bool(getattr(sys,'frozen',False)))
    try:
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            with patch('obd1and2.session.application_directory',return_value=folder),patch('obd1and2.ui.application_directory',return_value=folder):
                root=tk.Tk();errors=[]
                root.report_callback_exception=lambda cls,error,tb:errors.append(str(error))
                ui=OBD2Display(root,offline=True)
                record=dict(type='pid',time='2026-11-30T15:00:00+00:00',ecu='7E8',pid=12,acronym='RPM',name='Engine Speed',unit='RPM',value=1500,raw_hex='17 70',raw='7E8 04 41 0C 17 70')
                ui.accept(record)
                for page in ('Dashboard','Focused','Config','Gauges','Maps','Log','Database','Specification'):
                    ui.show(page);root.update();ui.render()
                assert not errors,errors
                assert ui.latest[('7E8',12)]['value']==1500
                assert parse_messages(record['raw'])[0].payload==bytes.fromhex('410C1770')
                log=CaptureLog(folder);assert log.write(record);log.close()
                assert newest_recording(folder)[1][('7E8',12)]['value']==1500
                ui.database.queue_note('Packaged database annotation smoke test',recording_path=log.path)
                ui.close();root.mainloop()
                import sqlite3
                from contextlib import closing
                with closing(sqlite3.connect(folder/'OBD1and2-database'/'diagnostics.sqlite3')) as db:
                    assert db.execute('SELECT count(*) FROM samples').fetchone()[0]>=1
                    assert db.execute("SELECT count(*) FROM annotations WHERE origin='user'").fetchone()[0]==1
                report.update(ok=True,ui_pages=8,log_round_trip=True,graceful_close=True,parser=True,database_import=True,database_annotations=True)
            # Exercise both systems in the same native window without opening USB.
            with patch('g2500_aldl.storage.application_directory',return_value=folder),patch('obd1and2.session.application_directory',return_value=folder),patch('obd1and2.ui.application_directory',return_value=folder):
                import time
                from obd1and2.application import Application,ALDLDisplay
                root=tk.Tk();app=Application(root,mode='obd1',offline=True)
                assert isinstance(app.ui,ALDLDisplay)
                assert app.ui.aldl_chooser.year_list.get_children()
                app.ui.show_database();root.update()
                assert app.ui.active_page=='Database'
                window=root.winfo_id();app.configure('obd2')
                deadline=time.monotonic()+5
                while app.transitioning and time.monotonic()<deadline:root.update();time.sleep(.01)
                assert not app.transitioning
                assert isinstance(app.ui,OBD2Display) and root.winfo_id()==window
                assert app.ui.page=='Config'
                app.ui.close();root.mainloop()
                report.update(unified_config=True,aldl_vehicle_chooser=True,same_window_switch=True)
                # Exercise the optional family-specific modules in the frozen EXE.
                from g2500_aldl.configuration import ensure_user_configuration,AppConfig
                from g2500_aldl.selection import save_selection
                from g2500_aldl.vehicle_catalog import APPLICATIONS
                from g2500_aldl.decoder import decode_frame
                from g2500_aldl.c1500_logging import C1500Logger
                config=ensure_user_configuration(folder/'OBD1and2-ALDL'/'config.toml')
                truck=next(a for a in APPLICATIONS if a.standard=='a058')
                save_selection(truck,config)
                root=tk.Tk();errors=[]
                root.report_callback_exception=lambda cls,error,tb:errors.append(str(error))
                ui=ALDLDisplay(root,lambda *args:None,settings=AppConfig.load(config),offline=True,
                               log_directory=folder/'OBD1and2-ALDL')
                assert isinstance(ui.logger,C1500Logger)
                raw=bytearray(20);raw[7]=24;raw[8]=28;raw[14]=128;raw[18]=128
                sample=decode_frame(bytes(raw),ui.settings.decoder)
                received=time.monotonic();ui.logger.submit(sample,received)
                ui.messages.put(('frame',('12:00:00',sample,received,ui.logger.live_features(received))))
                root.after_cancel(ui.poll_timer);ui.poll()
                root.update();ui.show_focused();root.update();ui.paint()
                assert any(row[1]=='Stumble Cnt' for row in ui.rows())
                assert 'V)' in ui.history[0][2][6]
                deadline=time.monotonic()+5
                while ui.logger.status()['written']<1 and time.monotonic()<deadline:root.update();time.sleep(.01)
                assert ui.logger.status()['written']==1
                ui.show_advisor();root.update()
                assert 'AI Advisor' in ui.pages
                deadline=time.monotonic()+5
                page=ui.pages['AI Advisor']
                while page.busy and time.monotonic()<deadline:root.update();time.sleep(.01)
                assert not page.busy
                assert 'Closed-loop oxygen feedback' in page.output.get('1.0','end')
                assert not errors,errors
                ui.close();root.mainloop()
                report.update(c1500_family=True,c1500_advisor=True,c1500_derived_log=True)
    except Exception:
        import traceback
        report['ok']=False
        report['error']=traceback.format_exc()
    Path(output).write_text(json.dumps(report,indent=2),encoding='utf-8')
    if not report['ok']:raise SystemExit(1)


if __name__=='__main__':
    if '--smoke-test' in sys.argv:smoke_test(sys.argv[sys.argv.index('--smoke-test')+1])
    elif '--aldl-smoke-test' in sys.argv:
        from g2500_aldl.portable import smoke_test as aldl_smoke
        aldl_smoke(sys.argv[sys.argv.index('--aldl-smoke-test')+1])
    elif '--database-import' in sys.argv:
        from obd1and2.archive import main as database_main
        database_main(sys.argv[sys.argv.index('--database-import')+1:])
    else:run('obd1' if '--obd1' in sys.argv else 'obd2' if '--obd2' in sys.argv else None,'--offline' in sys.argv)
