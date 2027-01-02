"""One application/window and Config flow, with protocol-specific acquisition owners."""
from pathlib import Path
from tkinter import ttk
from .configuration_ui import system_selector
from .session import load_config, save_config
from . import __version__
from van_display import VanDisplay


class ALDLDisplay(VanDisplay):
    def __init__(self, root, configure, **kwargs):
        self.configure_system=configure
        super().__init__(root, **kwargs)
        from g2500_aldl.windows_icon import install
        if self.window_icon:self.window_icon.close()
        icon=Path(__file__).resolve().parents[1]/'assets/OBD1and2.ico'
        root.iconbitmap(default=str(icon));self.window_icon=install(root,icon)
        root.aldlai_window_icon=self.window_icon
        root.title('OBD1and2 · GM ALDL · '+__version__)

    def configure_vehicle(self):
        if self.closing:return
        if self.config_view is None or getattr(self,'config_discarded',False):
            if self.config_view is not None:self.config_view.destroy()
            from g2500_aldl.selection import build_chooser
            frame=ttk.Frame(self.view_host)
            system_selector(frame,'obd1',self.configure_system).pack(fill='x')
            from .log_destination import destination_control
            destination_control(frame,lambda:self.configure_system('obd1',True)).pack(fill='x',padx=8,pady=4)
            self.aldl_chooser=build_chooser(frame,on_save=self.apply_vehicle)
            self.aldl_chooser.pack(fill='both',expand=True)
            frame.save_pulse=self.aldl_chooser.save_pulse
            self.config_view=frame;self.config_discarded=False;self.pages['Config']=frame
        self.show_page('Config')
        if self.sidebar_collapsed:self.update_sidebar()

    def apply_vehicle(self,application):
        settings=load_config();settings.update(mode='obd1',unified_config=1)
        save_config(settings)
        self.configure_system('obd1',True)


class Application:
    def __init__(self,root,mode=None,offline=False):
        root.install_update=self.install_update
        root.open_recording=self.open_recording
        self.root=root;self.offline=offline;self.ui=None;self.transitioning=False
        settings=load_config()
        selected=mode or settings.get('mode','obd1')
        # Existing OBD-II-only settings need one visit to the unified chooser.
        self.open(selected,connect=bool(settings.get('unified_config')))

    def open(self,mode,connect=False):
        if mode not in ('obd1','obd2'):raise ValueError('Unknown diagnostic system')
        self.mode=mode
        from g2500_aldl.storage import application_directory
        from .archive import ArchiveService
        base=application_directory()
        from .log_destination import destination
        log_root=destination()
        database=ArchiveService(base/'OBD1and2-database'/'diagnostics.sqlite3',
                                log_roots=(log_root,base/'OBD1and2-ALDL',base,
                                           base/'OBD1and2-ALDL'/'1227747'/'logs'))
        if mode=='obd1':
            from g2500_aldl.selection import selection_required
            from g2500_aldl.storage import application_directory
            self.ui=ALDLDisplay(self.root,self.configure,offline=self.offline,
                setup_only=not connect or selection_required(),
                log_directory=log_root,database=database)
        else:
            from .ui import OBD2Display
            self.ui=OBD2Display(self.root,on_mode=self.configure,offline=self.offline,auto_connect=connect,database=database)
        self.transitioning=False
        pending=getattr(self,'pending_recording',None)
        if pending is not None:
            self.pending_recording=None
            path,replay,advisor=pending
            if advisor:
                self.ui.analyze_path(path)
            elif mode=='obd1':
                self.ui.replay_aldl_log(path,replay=replay)
            else:
                self.ui.load_log(path,replay=replay)

    def open_recording(self,path,replay=True,advisor=False):
        from .log_destination import protocol
        self.pending_recording=(path,replay,advisor)
        self.configure(protocol(path),False)

    def install_update(self,path,digest):
        if self.transitioning or self.ui.closing:
            return False
        self.transitioning=True
        def drained():
            from .updates import launch_swap
            from tkinter import messagebox
            try:
                launch_swap(path,digest)
            except (ValueError,OSError) as exc:
                messagebox.showerror('Unable to install update',str(exc),parent=self.root)
            self.root.destroy()
        self.ui.on_closed=drained
        self.ui.close()
        return True

    def configure(self,mode,connect=False):
        if self.transitioning:return
        self.transitioning=True
        owner=self.ui
        def drained():
            if getattr(owner,'window_icon',None):owner.window_icon.close()
            for widget in self.root.winfo_children():widget.destroy()
            self.root.after_idle(lambda:self.open(mode,connect))
        owner.on_closed=drained
        owner.close()
