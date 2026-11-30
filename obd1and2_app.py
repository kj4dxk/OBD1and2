"""Portable entry point. --obd1 preserves the complete original ALDL display."""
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
    mode=mode or load_config().get('mode','obd2')
    while mode:
        root=tk.Tk();next_mode=[]
        def change(value):
            settings=load_config();settings['mode']=value;save_config(settings);next_mode.append(value)
        try:
            if mode=='obd1':
                from van_display import VanDisplay
                from g2500_aldl.selection import selection_required
                from g2500_aldl.storage import application_directory
                ui=VanDisplay(root,offline=offline,setup_only=selection_required(),log_directory=application_directory()/'OBD1and2-ALDL')
                from g2500_aldl.windows_icon import install
                if ui.window_icon:ui.window_icon.close()
                icon=Path(__file__).resolve().parent/'assets/OBD1and2.ico'
                root.iconbitmap(default=str(icon))
                ui.window_icon=install(root,icon)
                root.aldlai_window_icon=ui.window_icon
                root.title('OBD1and2 · OBD-I ALDL · '+__version__)
                ttk.Button(ui.sidebar,text='OBD-II / RAV4',command=lambda:(change('obd2'),ui.close())).pack(side='bottom',fill='x',padx=10,pady=6)
            else:
                from obd1and2.ui import OBD2Display
                ui=OBD2Display(root,on_mode=change,offline=offline)
            root.mainloop()
        except Exception as exc:
            messagebox.showerror('OBD1and2',str(exc),parent=root);root.destroy()
        mode=next_mode[0] if next_mode else None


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
                for page in ('Dashboard','Focused','Config','Gauges','Maps','Log','Specification'):
                    ui.show(page);root.update();ui.render()
                assert not errors,errors
                assert ui.latest[('7E8',12)]['value']==1500
                assert parse_messages(record['raw'])[0].payload==bytes.fromhex('410C1770')
                log=CaptureLog(folder);assert log.write(record);log.close()
                assert newest_recording(folder)[1][('7E8',12)]['value']==1500
                ui.close();root.mainloop()
                report.update(ok=True,ui_pages=7,log_round_trip=True,graceful_close=True,parser=True)
    except Exception:
        import traceback
        report['error']=traceback.format_exc()
    Path(output).write_text(json.dumps(report,indent=2),encoding='utf-8')
    if not report['ok']:raise SystemExit(1)


if __name__=='__main__':
    if '--smoke-test' in sys.argv:smoke_test(sys.argv[sys.argv.index('--smoke-test')+1])
    elif '--aldl-smoke-test' in sys.argv:
        from g2500_aldl.portable import smoke_test as aldl_smoke
        aldl_smoke(sys.argv[sys.argv.index('--aldl-smoke-test')+1])
    else:run('obd1' if '--obd1' in sys.argv else 'obd2' if '--obd2' in sys.argv else None,'--offline' in sys.argv)
