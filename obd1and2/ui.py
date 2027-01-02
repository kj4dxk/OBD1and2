"""Dark sidebar/table shell using ALDLai's ports, chrome, gauges and maps."""
import json
import os
import queue
import re
import threading
import time
from collections import deque
from datetime import datetime,timezone
from pathlib import Path
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from g2500_aldl.connections import available_ports
from g2500_aldl.touch_ui import pixels,touch_list
from g2500_aldl.storage import application_directory
from g2500_aldl.map_view import MapView
from g2500_aldl.maps import ObservedMaps
from . import __version__
from .pids import PIDS
from .session import OBD2Session,load_config,save_config,newest_recording

GREEN='#39ff14';ORANGE='#ff9900'
GAUGES=(('RPM','Engine Speed','RPM','',0,6000,0),('Speed','Vehicle Speed','km/h','',0,180,0),
        ('ECT','Coolant Temperature','°C','',-20,130,1),('TPS','Throttle Position','%','',0,100,1),
        ('MAP','Manifold Absolute Pressure','kPa','',0,110,0),('MAF','Mass Air Flow','g/s','',0,200,2),
        ('Advance','Timing Advance','°','',-20,60,1),('ECU Voltage','Control Module Voltage','V','',0,18,2),
        ('LTFT B1','Long-term Fuel Correction','%','',-40,40,1),('STFT B1','Short-term Fuel Correction','%','',-40,40,1))
GAUGE_PIDS=(12,13,5,17,11,16,14,66,7,6)


def format_value(record):
    value=record['value'];unit=record.get('unit','')
    if isinstance(value,(float,int)) and not isinstance(value,bool):return f'{value:.2f}'.rstrip('0').rstrip('.')+(' '+unit if unit else '')
    return json.dumps(value,ensure_ascii=False,separators=(', ',': '))


class OBD2Display:
    def __init__(self,root,on_mode=None,offline=False,auto_connect=True,database=None):
        self.root=root;self.on_mode=on_mode;self.settings=load_config();self.stop=threading.Event()
        if database is None:
            from .archive import ArchiveService
            database=ArchiveService(application_directory()/'OBD1and2-database'/'diagnostics.sqlite3',log_roots=(application_directory(),))
        self.database=database
        self.events=queue.Queue();self.worker=None;self.session=None;self.closing=False;self.page='Dashboard'
        from .mqtt import Publisher
        self.mqtt=Publisher(application_directory()/'OBD1and2-mqtt.json',self.settings.get('vehicle','OBD-II'),
                            lambda:self.events.put(dict(type='close')))
        self.latest={};self.history={};self.received={};self.faults={};self.status='Choose the OBDLink in Config, then Save and connect'
        self.last_live=None;self.ecu=None;self.ports={};self.routes={};self.started=time.monotonic();self.timer=None;self.port_timer=None
        self.adapter_stop=threading.Event();self.adapter_updates=queue.Queue(maxsize=1)
        if not offline:
            from g2500_aldl.connection_ui import inventory
            threading.Thread(target=inventory,args=(self.adapter_stop,self.adapter_updates),daemon=True,name='OBDLink adapter inventory').start()
        from .log_destination import destination
        self.saved_path,self.latest=newest_recording(destination(self.settings))
        for key,record in self.latest.items():self.history[key]=deque([record],maxlen=8)
        root.title(f'OBD1and2 · {self.settings.get("vehicle","OBD-II")} · {__version__}')
        root.configure(bg='#202020')
        w=root.winfo_screenwidth();h=root.winfo_screenheight();width=max(760,w//2)
        root.geometry(f'{width}x{h-50}+{max(0,w-width)}+0');root.minsize(760,650)
        style=ttk.Style(root);style.theme_use('clam')
        style.configure('TFrame',background='#202020');style.configure('TLabel',background='#202020',foreground='white')
        style.configure('TButton',font=('Segoe UI',12),padding=(14,14),background='#3b3b3b',foreground='white')
        style.configure('Treeview',background='#050909',fieldbackground='#050909',foreground=GREEN,rowheight=pixels(root,48),font=('Segoe UI',11))
        style.configure('Treeview.Heading',background='#333333',foreground='white',font=('Segoe UI',11,'bold'))
        self.sidebar=ttk.Frame(root,padding=8);self.sidebar.pack(side='left',fill='y')
        for name in ('Config','Dashboard','Focused','Gauges','Maps','Log','AI Advisor','Database','Specification'):
            ttk.Button(self.sidebar,text=name,command=lambda n=name:self.show(n)).pack(fill='x',pady=3)
        self.content=ttk.Frame(root);self.content.pack(side='left',fill='both',expand=True)
        self.header=ttk.Label(self.content,text=self.status,wraplength=700,font=('Segoe UI',11));self.header.pack(fill='x',padx=10,pady=8)
        self.header.bind('<Configure>',lambda e:self.header.configure(wraplength=max(100,e.width)))
        self.host=ttk.Frame(self.content);self.host.pack(fill='both',expand=True)
        from .replay import ReplayControls
        self.replay_controls=ReplayControls(root,self.content,self.host)
        self.footer=ttk.Label(self.content,text='',wraplength=700,font=('Segoe UI',10));self.footer.pack(fill='x',padx=8,pady=6)
        self.footer.bind('<Button-1>',lambda e:self.open_log_folder())
        self.pages={};self.build_config();self.build_table();self.build_gauges();self.build_log();self.build_advisor()
        from .archive_ui import DatabasePage
        self.pages['Database']=DatabasePage(self.host,self.database,
            recording_path=lambda:self.session.log.path if self.session and self.session.log.path else self.saved_path)
        self.maps=ObservedMaps(application_directory()/'OBD2-maps'/re.sub(r'[^A-Za-z0-9_-]+','_',self.settings.get('vehicle','OBD-II')),'obd2')
        self.map_view=MapView(self.host,self.maps);self.map_view.buttons['IAC'].pack_forget()
        self.map_view.buttons['BLM'].configure(text='LTFT B1');self.map_view.buttons['INT'].configure(text='STFT B1')
        self.pages['Maps']=self.map_view
        spec=ttk.Frame(self.host,padding=20)
        ttk.Label(spec,text=('OBDLink 408101 / hardware r2.7: verified STN1100 v3.3.0 at 115200 baud.\n\n'
            'OBD-II uses ASCII request/response commands, not ALDL pulse sampling. '
            'The OBDLink handles the vehicle bus; use its complete OBD-II cable. No ALDL 10 kΩ resistor.\n\n'
            'Automatic vehicle protocol detection. Only standard read-only services 01, 03, 07, 09 and 0A. '
            'Generic emissions data only: Toyota ABS, SRS, body and enhanced transmission PIDs are not implemented.\n\n'
            'PID support is discovered from the vehicle. Missing data is not zero. Each ECU and PID retains its own timestamp. '
            'Values are polled sequentially, not a simultaneous engine snapshot. Maps require fresh RPM/MAP and matching ECU values. '
            'Map trim labels BLM/INT in inherited explanatory text correspond to LTFT/STFT for this OBD-II view.\n\n'
            'Logs capture raw replies and decoded values in OBD2_*_LOG.jsonl, separate from WinALDL logs. '
            'Newer unsupported PID formats are retained as raw hexadecimal data. '
            'No fault clearing, programming, active tests or firmware flashing commands are sent.'),
            wraplength=650,justify='left',font=('Segoe UI',12)).pack(fill='both',expand=True)
        self.pages['Specification']=spec
        configured=self.settings.get('usb_serial') if self.settings.get('backend')=='d2xx' else self.settings.get('com_port')
        self.show('Focused' if configured and auto_connect else 'Config')
        from g2500_aldl.windows_chrome import apply
        root.update_idletasks();apply(root)
        from g2500_aldl.windows_icon import install
        self.window_icon=install(root,Path(__file__).resolve().parents[1]/'assets/OBD1and2.ico')
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.refresh_ports();self.poll()
        if configured and auto_connect and not offline:self.start()

    def build_config(self):
        frame=ttk.Frame(self.host,padding=15);self.pages['Config']=frame
        from .configuration_ui import system_selector
        system_selector(frame,'obd2',lambda mode:self.on_mode(mode) if self.on_mode else None).pack(fill='x')
        from .log_destination import destination_control
        destination_control(frame,lambda:self.on_mode('obd2',True) if self.on_mode else None).pack(fill='x',pady=4)
        ttk.Label(frame,text='Generic OBD-II / OBDLink',font=('Segoe UI',15,'bold')).pack(anchor='w',pady=8)
        ttk.Label(frame,text='Direct USB / D2XX is preferred for FT232R OBDLink: no COM port is required. Windows COM is an alternative row. The list refreshes without opening adapters. UART baud is separate from vehicle bus speed.',
                  wraplength=650).pack(fill='x',pady=8)
        self.vehicle=tk.StringVar(value=self.settings.get('vehicle','2015 Toyota RAV4'))
        ttk.Entry(frame,textvariable=self.vehicle,font=('Segoe UI',16)).pack(fill='x',pady=8,ipady=12)
        self.port_table=ttk.Treeview(frame,columns=('port','description'),show='headings',height=5,selectmode='browse')
        for key,label in (('port','Adapter / Connection'),('description','Adapter Identity')):self.port_table.heading(key,text=label)
        self.port_table.column('port',width=180,stretch=False);self.port_table.column('description',width=400)
        self.port_table.pack(fill='both',expand=True);touch_list(self.port_table,pixels(self.root,48))
        baud_area=ttk.Frame(frame);baud_area.pack(fill='x',pady=10)
        self.baud=tk.IntVar(value=self.settings.get('baudrate',115200))
        ttk.Label(baud_area,text='Adapter baud:').pack(side='left')
        for rate in (115200,38400,9600):
            tk.Radiobutton(baud_area,text=str(rate),variable=self.baud,value=rate,indicatoron=False,
                           font=('Segoe UI',12),padx=15,pady=12,bg='#333333',fg='white',selectcolor='#004080').pack(side='left',padx=3)
        ttk.Button(frame,text='Save and connect',command=self.save_connect).pack(anchor='e',pady=12)

    def build_table(self):
        frame=ttk.Frame(self.host);self.pages['Dashboard']=self.pages['Focused']=frame
        self.ecu_bar=ttk.Frame(frame);self.ecu_bar.pack(fill='x')
        ttk.Button(frame,text='Selected parameter details',command=self.parameter_details).pack(anchor='e',padx=8,pady=4)
        self.dtc_label=ttk.Label(frame,text='FAULT CODES · not read yet',wraplength=700);self.dtc_label.pack(fill='x',padx=8,pady=6)
        area=ttk.Frame(frame);area.pack(fill='both',expand=True)
        self.table=ttk.Treeview(area,columns=('acro','name','nominal','latest','age',*map(str,range(1,7))),show='headings',height=15)
        for key,label,width in [('acro','Parameter',120),('name','Full Name',240),('nominal','Nominal',80),('latest','Most Recent',160),('age','Age',75),*((str(i),f'Older {i}',140) for i in range(1,7))]:
            self.table.heading(key,text=label);self.table.column(key,width=width,minwidth=60,stretch=key=='name')
        ys=ttk.Scrollbar(area,orient='vertical',command=self.table.yview);ys.pack(side='right',fill='y')
        xs=ttk.Scrollbar(frame,orient='horizontal',command=self.table.xview);xs.pack(side='bottom',fill='x')
        self.table.configure(yscrollcommand=ys.set,xscrollcommand=xs.set);self.table.pack(fill='both',expand=True)
        touch_list(self.table,pixels(self.root,48))
        self.table.tag_configure('stale',foreground='#999999');self.table.tag_configure('live',foreground=GREEN)

    def build_gauges(self):
        self.gauge_canvas=tk.Canvas(self.host,bg='#050909',highlightthickness=0);self.pages['Gauges']=self.gauge_canvas

    def build_log(self):
        frame=ttk.Frame(self.host,padding=20);self.pages['Log']=frame
        ttk.Label(frame,text='Recordings • OBD-II event logs and Android snapshots').pack(anchor='w',pady=8)
        self.log_count=ttk.Label(frame,text='');self.log_count.pack(anchor='w',pady=4)
        area=ttk.Frame(frame);area.pack(fill='both',expand=True,pady=5)
        self.log_list=ttk.Treeview(area,columns=('kind','modified'),show='tree headings',height=8,selectmode='browse')
        self.log_list.heading('#0',text='Recording');self.log_list.heading('kind',text='Format');self.log_list.heading('modified',text='Modified')
        self.log_list.column('#0',width=360);self.log_list.column('kind',width=140);self.log_list.column('modified',width=180)
        self.log_list.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(area,orient='vertical',command=self.log_list.yview);scroll.pack(side='right',fill='y')
        self.log_list.configure(yscrollcommand=scroll.set)
        actions=ttk.Frame(frame);actions.pack(fill='x',pady=6)
        ttk.Button(actions,text='Refresh list',command=self.refresh_log_list).pack(side='left',padx=4)
        ttk.Button(actions,text='Open selected',command=self.open_selected_log).pack(side='left',padx=4)
        ttk.Button(actions,text='Replay selected',command=self.replay_selected_log).pack(side='left',padx=4)
        ttk.Button(actions,text='Export selected…',command=self.export_selected_log).pack(side='left',padx=4)
        ttk.Button(actions,text='Open file…',command=self.choose_log).pack(side='left',padx=4)
        self.log_path=tk.StringVar();ttk.Entry(frame,textvariable=self.log_path,font=('Segoe UI',12),state='readonly').pack(fill='x',ipady=12)
        ttk.Button(frame,text='Open containing folder',command=self.open_log_folder).pack(anchor='w',pady=5)
        self.refresh_log_list()

    def refresh_log_list(self):
        if not hasattr(self,'log_list'):return
        from .log_destination import destination,recordings,protocol
        paths=recordings(destination(self.settings))
        for item in self.log_list.get_children():self.log_list.delete(item)
        for path in paths:
            kind=('ALDL' if protocol(path)=='obd1' else
                  'Android snapshots' if path.name.endswith('_OBD2.jsonl') else 'Desktop events')
            modified=datetime.fromtimestamp(path.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
            self.log_list.insert('','end',iid=str(path),text=path.name,values=(kind,modified))
        self.log_count.configure(text=f'{len(paths)} recordings available')

    def build_advisor(self):
        frame=ttk.Frame(self.host,padding=15);self.pages['AI Advisor']=frame
        ttk.Label(frame,text='AI Advisor • local first',font=('Segoe UI',15,'bold')).pack(anchor='w',pady=5)
        ttk.Label(frame,text='Offline summary stays on this PC. Copy the prompt for any AI service, or open Google AI Mode. Attach the selected log there if the page does not receive it automatically.',wraplength=650).pack(fill='x',pady=5)
        self.advisor_path=tk.StringVar(value='Select a recording in Log')
        ttk.Label(frame,textvariable=self.advisor_path,wraplength=650).pack(anchor='w',pady=5)
        bar=ttk.Frame(frame);bar.pack(fill='x',pady=5)
        ttk.Button(bar,text='Analyze selected log',command=self.analyze_selected).pack(side='left',padx=4)
        ttk.Button(bar,text='Copy prompt',command=self.copy_advisor_prompt).pack(side='left',padx=4)
        ttk.Button(bar,text='Send me to Google',command=self.open_google_advisor).pack(side='left',padx=4)
        self.advisor_output=tk.Text(frame,wrap='word',height=18,bg='#101414',fg='#e5f3ea',font=('Segoe UI',11))
        self.advisor_output.pack(fill='both',expand=True,pady=5);self.advisor_prompt=''

    def analyze_selected(self):
        path=self.selected_log_path() if hasattr(self,'log_list') else None
        if path is None and self.saved_path:path=self.saved_path
        if path is None:
            messagebox.showinfo('Choose a log','Select a recording on the Log page first.',parent=self.root);return
        if path.suffix.lower() in ('.txt','.aldl') and hasattr(self.root,'open_recording'):
            self.root.open_recording(path,advisor=True);return
        self.analyze_path(path)

    def analyze_path(self,path):
        try:
            from .advisor import analyze
            report,self.advisor_prompt=analyze(path)
            self.advisor_path.set(str(path));self.advisor_output.delete('1.0','end');self.advisor_output.insert('1.0',report)
            self.show('AI Advisor')
        except (OSError,ValueError,UnicodeError) as exc:messagebox.showerror('AI Advisor',str(exc),parent=self.root)

    def copy_advisor_prompt(self):
        if not self.advisor_prompt:self.analyze_selected()
        if self.advisor_prompt:
            self.root.clipboard_clear();self.root.clipboard_append(self.advisor_prompt)

    def open_google_advisor(self):
        if not self.advisor_prompt:self.analyze_selected()
        if self.advisor_prompt:
            from .advisor import google_ai
            google_ai(self.advisor_prompt)

    def selected_log_path(self):
        selection=self.log_list.selection()
        return Path(selection[0]) if selection else None

    def choose_log(self):
        name=filedialog.askopenfilename(parent=self.root,title='Open OBD-II recording',filetypes=[('OBD-II logs','*.jsonl'),('All files','*.*')])
        if name:self.load_log(Path(name),replay=False)

    def open_selected_log(self):
        path=self.selected_log_path()
        if path:self.load_log(path,replay=False)

    def replay_selected_log(self):
        path=self.selected_log_path()
        if path:self.load_log(path,replay=True)

    def export_selected_log(self):
        path=self.selected_log_path()
        if not path:return
        target=filedialog.asksaveasfilename(parent=self.root,title='Export recording',initialfile=path.name)
        if target:
            try:
                from .log_destination import export_recording
                export_recording(path,target)
            except OSError as exc:messagebox.showerror('Export recording',str(exc),parent=self.root)

    def load_log(self,path,replay=False):
        if path.suffix.lower() in ('.txt','.aldl') and hasattr(self.root,'open_recording'):
            self.root.open_recording(path,replay);return
        try:
            from .log_reader import read_obd2
            records=list(read_obd2(path))
            pids=[r for r in records if r.get('type')=='pid']
            if not pids:raise ValueError('No decoded OBD-II readings in this recording')
            if replay:
                if self.worker and self.worker.is_alive():
                    messagebox.showinfo('Replay','Stop the live connection before replaying a log.',parent=self.root)
                    return
                self.saved_path=path;self.log_path.set(str(path));self.show('Focused')
                def frames():
                    from datetime import datetime
                    first_group[0]=True
                    last=None;group=[];group_time=None
                    for record in records:
                        if record.get('type') not in ('pid','dtc','error','adapter'):continue
                        try:
                            stamp=record.get('time')
                            current=datetime.fromisoformat(stamp.replace('Z','+00:00')).timestamp() if stamp else None
                        except (ValueError,AttributeError):current=None
                        if group and current!=group_time:
                            yield (0 if last is None or group_time is None else max(50,min(1000,int((group_time-last)*1000)))),group
                            if group_time is not None:last=group_time
                            group=[]
                        group_time=current;group.append(record)
                    if group:
                        yield (0 if last is None or group_time is None else max(50,min(1000,int((group_time-last)*1000)))),group
                def display(group):
                    if first_group[0]:
                        self.latest.clear();self.history.clear();self.received.clear();self.faults.clear()
                        first_group[0]=False
                    for record in group:self.accept(record,live=False)
                    self.status=f'Replaying · {path.name}';self.render()
                first_group=[True]
                self.replay_controls.start(frames,display)
                return
            else:
                self.replay_controls.close()
                for record in pids:self.accept(record,live=False)
                self.status=f'Opened · {path.name} · {len(pids)} readings'
            self.saved_path=path;self.log_path.set(str(path));self.show('Focused');self.render()
        except (OSError,ValueError,UnicodeError) as exc:
            messagebox.showerror('Open recording',str(exc),parent=self.root)

    def show(self,name):
        for frame in set(self.pages.values()):frame.pack_forget()
        self.pages[name].pack(fill='both',expand=True);self.page=name
        if name == 'Focused':
            for widget in (self.header, self.footer, self.dtc_label, self.ecu_bar):
                widget.pack_forget()
        else:
            if not self.ecu_bar.winfo_manager():
                self.ecu_bar.pack(fill='x', before=self.pages['Dashboard'].pack_slaves()[0])
            if not self.header.winfo_manager():self.header.pack(fill='x',padx=10,pady=8,before=self.host)
            if not self.footer.winfo_manager():self.footer.pack(fill='x',padx=8,pady=6)
            if not self.dtc_label.winfo_manager():self.dtc_label.pack(fill='x',padx=8,pady=6,before=self.table.master)

    def refresh_ports(self):
        if self.closing:return
        try:
            ports,error,devices,device_error=self.adapter_updates.get_nowait()
            self.ports={p.device:p for p in ports}
            self.routes={p.device:dict(backend='com',**p.settings()) for p in ports}
            descriptions={p.device:(p.device+' · COM',p.description+' · '+(p.serial or p.hwid)) for p in ports}
            for device in devices:
                if device.device_type==5 and device.serial_number:
                    key='usb:'+device.serial_number
                    self.routes[key]=dict(backend='d2xx',usb_serial=device.serial_number)
                    descriptions[key]=('USB / D2XX',device.description+' · '+device.serial_number+(' · in use' if device.opened else ' · available'))
            if self.settings.get('backend')=='d2xx' and self.settings.get('usb_serial'):
                key='usb:'+self.settings['usb_serial']
                if key not in self.routes:
                    self.routes[key]=dict(backend='d2xx',usb_serial=self.settings['usb_serial'])
                    descriptions[key]=('USB / D2XX','Selected OBDLink · '+self.settings['usb_serial']+' · in use / missing; identity checked on open')
            self.route_descriptions=descriptions
        except queue.Empty:pass
        selected=self.port_table.selection()
        wanted=selected[0] if selected else 'usb:'+self.settings.get('usb_serial','') if self.settings.get('backend')=='d2xx' else self.settings.get('com_port','')
        if not selected and self.settings.get('backend','com')=='com' and self.settings.get('com_serial'):
            try:
                from .session import selected_port
                wanted=selected_port(self.settings,tuple(self.ports.values())).device
            except OSError:pass
        for key in self.port_table.get_children():
            if key not in self.routes:self.port_table.delete(key)
        for key in self.routes:
            values=self.route_descriptions[key]
            if self.port_table.exists(key):self.port_table.item(key,values=values)
            else:self.port_table.insert('','end',iid=key,values=values)
        if wanted in self.routes:self.port_table.selection_set(wanted)
        self.port_timer=self.root.after(1000,self.refresh_ports)

    def save_connect(self):
        if not self.port_table.selection():messagebox.showerror('Choose adapter','Tap the OBDLink USB / D2XX or COM row.',parent=self.root);return
        chosen=self.routes.get(self.port_table.selection()[0])
        if chosen is None:return
        settings=dict(mode='obd2',unified_config=1,vehicle=self.vehicle.get().strip() or 'OBD-II vehicle',baudrate=self.baud.get(),**chosen)
        if 'log_directory' in self.settings:settings['log_directory']=self.settings['log_directory']
        try:save_config(settings)
        except (OSError,ValueError) as exc:messagebox.showerror('Save configuration',str(exc),parent=self.root);return
        if settings['vehicle']!=self.settings.get('vehicle') and self.on_mode:
            self.on_mode('obd2',True);return
        self.settings=settings;self.status='Connecting selected adapter…';self.show('Dashboard')
        self.stop.set()
        def restart():
            if self.worker and self.worker.is_alive():self.root.after(100,restart);return
            self.start()
        restart()

    def start(self):
        self.replay_controls.close()
        self.stop=threading.Event();self.last_live=None;self.received.clear()
        from .log_destination import destination
        self.session=OBD2Session(self.settings,self.stop,self.events,log_directory=destination(self.settings))
        self.worker=threading.Thread(target=self.session.run,daemon=True,name='OBDLink owner');self.worker.start()

    def set_ecu(self,ecu):self.ecu=ecu;self.render()

    def parameter_details(self):
        if not self.table.selection():return
        parts=self.table.selection()[0].split('-');record=self.latest.get((parts[0],int(parts[1])))
        if record is None:return
        window=tk.Toplevel(self.root);window.title('OBD1and2 · '+record['name']);window.geometry('720x600')
        text=tk.Text(window,bg='#050909',fg=GREEN,font=('Consolas',12),wrap='word',padx=15,pady=15)
        text.pack(fill='both',expand=True);text.insert('1.0',json.dumps(record,indent=2,ensure_ascii=False));text.configure(state='disabled')

    def bridge(self,ecu,fresh=True):
        def value(pid):
            key=(ecu,pid)
            if fresh and time.monotonic()-self.received.get(key,-1e9)>3:return None
            result=self.latest.get(key,{}).get('value')
            return result if isinstance(result,(int,float)) and not isinstance(result,bool) else None
        speed=value(13);ect=value(5);ltft=value(7);stft=value(6)
        oxygen=self.latest.get((ecu,0x14),{}).get('value',{})
        oxygen=oxygen.get('voltage_V') if isinstance(oxygen,dict) and (not fresh or time.monotonic()-self.received.get((ecu,0x14),-1e9)<=3) else None
        return SimpleNamespace(rpm=value(12),map_kpa=value(11),tps_percent=value(17),
            speed_mph=speed/1.609344 if speed is not None else 0,
            coolant_f=ect*1.8+32 if ect is not None else None,oxygen_voltage=oxygen,
            block_learn=128*(1+ltft/100) if ltft is not None else None,
            integrator=128*(1+stft/100) if stft is not None else None,
            data_standard='obd2',prom_id=int(ecu,16) if ecu!='ECU' else 0)

    def accept(self,record,live=True):
        kind=record['type']
        if live:self.mqtt.submit(record)
        if kind=='pid':
            key=(record['ecu'],record['pid']);self.latest[key]=record
            self.history.setdefault(key,deque(maxlen=8)).appendleft(record)
            self.received[key]=time.monotonic();self.last_live=time.monotonic()
            if self.ecu is None:self.ecu=record['ecu']
            metrics={6:{'INT'},7:{'BLM'},12:{'Samples'},0x14:{'O2'},17:{'TPS'}}.get(record['pid'])
            if metrics:self.maps.observe(self.bridge(record['ecu']),time.monotonic(),metrics=metrics)
        elif kind=='dtc':self.faults[(record['ecu'],record['category'])]=record['codes']
        elif kind=='status':self.status=record['message']
        elif kind=='error':
            self.status=record['error']
            if record.get('disconnected'):
                self.last_live=None;self.received.clear();self.maps.reset_transients()
        elif kind=='adapter':self.status=f'{record["port"]} · {record["identity"].get("STDI","")} · adapter {record["voltage"]}'

    def render(self):
        ecus=sorted({ecu for ecu,pid in self.latest})
        if ecus and self.ecu not in ecus:self.ecu=ecus[0]
        current=tuple(w.cget('text') for w in self.ecu_bar.winfo_children())
        if current!=tuple('ECU '+e for e in ecus):
            for widget in self.ecu_bar.winfo_children():widget.destroy()
            for ecu in ecus:ttk.Button(self.ecu_bar,text='ECU '+ecu,command=lambda e=ecu:self.set_ecu(e)).pack(side='left',padx=3,pady=4)
        self.dtc_label.configure(text='FAULT CODES · '+(' | '.join(f'{ecu} {category}: '+(', '.join(codes) or 'none') for (ecu,category),codes in sorted(self.faults.items())) or 'not read yet'))
        wanted=set()
        for (ecu,pid),record in sorted(self.latest.items()):
            if ecu!=self.ecu:continue
            key=(ecu,pid);iid=f'{ecu}-{pid}';wanted.add(iid)
            received=self.received.get(key);age=time.monotonic()-received if received is not None else None
            spec=PIDS.get(pid);history=list(self.history.get(key,()))
            values=(record['acronym'],record['name'],spec.nominal if spec else '',format_value(record),
                    f'{age:.1f}s' if age is not None else 'saved',*(format_value(r) for r in history[1:7]))
            tag='live' if age is not None and age<=5 else 'stale'
            if self.table.exists(iid):self.table.item(iid,values=values,tags=(tag,))
            else:self.table.insert('','end',iid=iid,values=values,tags=(tag,))
        for iid in self.table.get_children():
            if iid not in wanted:self.table.delete(iid)
        stale=self.last_live is None or time.monotonic()-self.last_live>5
        rpm=self.latest.get((self.ecu,12),{}).get('value') if time.monotonic()-self.received.get((self.ecu,12),-1e9)<=5 else None
        state='WAITING FOR LIVE DATA' if stale else 'ENGINE RUNNING' if rpm and rpm>0 else 'ECU REPORTING · ENGINE STOPPED' if rpm==0 else 'ECU REPORTING'
        self.header.configure(text=state+' · '+self.status,foreground=ORANGE if stale else GREEN)
        log=self.session.log if self.session else None
        path=log.path if log and log.path else self.saved_path
        self.log_path.set(str(path or ''))
        self.footer.configure(text=f'Uptime {int(time.monotonic()-self.started)}s · {self.mqtt.status} · Log: {path or "not started"}'+(' · LOG ERROR: '+log.error if log and log.error else ''))
        if self.page=='Gauges':
            from g2500_aldl.gauges import draw
            readings={g[0]:self.latest.get((self.ecu,pid),{}).get('value') for g,pid in zip(GAUGES,GAUGE_PIDS)}
            stale_keys={g[0] for g,pid in zip(GAUGES,GAUGE_PIDS) if time.monotonic()-self.received.get((self.ecu,pid),-1e9)>5}
            draw(self.gauge_canvas,None,state,ORANGE if stale else GREEN,readings_override=readings,gauge_specs=GAUGES,stale_keys=stale_keys,nominal_references={'MAP':'101.325 kPa'})
        if self.page=='Maps':
            if self.ecu is not None:self.maps.context=('obd2',int(self.ecu,16) if self.ecu!='ECU' else 0)
            self.map_view.refresh()

    def poll(self):
        if self.closing:return
        for _ in range(1000):
            try:
                record=self.events.get_nowait()
                if record['type']=='close':self.close();return
                self.accept(record)
            except queue.Empty:break
        self.render();self.timer=self.root.after(250,self.poll)

    def open_log(self):
        if self.log_path.get():os.startfile(self.log_path.get())

    def open_log_folder(self):
        from .log_destination import destination
        os.startfile(str(destination()))

    def obd1(self):
        if self.on_mode:self.close(mode='obd1')

    def close(self,mode=None):
        if self.closing:return
        self.replay_controls.close()
        self.closing=True;self.stop.set();self.adapter_stop.set();self.maps.request_close();self.mqtt.close()
        for timer in (self.timer,self.port_timer):
            if timer is not None:self.root.after_cancel(timer)
        def finish():
            if (self.worker and self.worker.is_alive()) or not self.maps.done.is_set():self.root.after(100,finish);return
            if not self.database.done.is_set():
                self.database.request_close();self.root.after(100,finish);return
            if mode and self.on_mode:self.on_mode(mode)
            if self.window_icon:self.window_icon.close()
            callback=getattr(self,'on_closed',None)
            if callback:callback()
            else:self.root.destroy()
        finish()
