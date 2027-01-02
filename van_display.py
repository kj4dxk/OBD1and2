"""ALDLai: display-only dashboard for the 1992 GMC G2500 Vandura 5.7L TBI / 700R4 and FT232R cable.
Run: python van_display.py (or pythonw van_display.py). Close window to stop.
"""
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
import queue
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox

from g2500_aldl import D2XXConfig, D2XXReader, decode_frame, __version__
from g2500_aldl.ftdi import D2XXAPI, select_ftdi_device
from g2500_aldl.transport import KnownProfileDetector
from g2500_aldl.logging_io import WinALDLLogger, documents_directory
from g2500_aldl.history import newest_history_in
from g2500_aldl.mqtt import MQTTConfig, MQTTPublisher
from g2500_aldl.configuration import AppConfig
from g2500_aldl.display_labels import short_label,full_label
from g2500_aldl.uptime import uptime_text
from g2500_aldl.storage import application_directory
from g2500_aldl.fuel_trim import correction_text
from g2500_aldl.idle_tracking import target_rpm_color
from g2500_aldl.temperature_color import temperature_color
from g2500_aldl.dashboard_colors import trim_color,voltage_color,knock_count,knock_color,dim_color,fault_color

# Vehicle and cable selection come from config.toml beside the EXE.
BACKGROUND = '#050909'
GREEN = '#39ff14'
IRRELEVANT = '#cccccc'
O2_LEAN = '#0080ff'
O2_RICH = '#ff9900'
GRID = '#004080'  # 50% intensity of neon blue #0080ff.
SENSORS = (
    ('PROMID', 'Combined PROM / calibration ID', 'prom_id', 'int'),
    ('IAC', 'Idle Air Control', 'iac_steps', 'int'),
    ('CT', 'Coolant Temperature', 'coolant_f', '.1f'),
    ('MPH', 'Vehicle Speed', 'speed_mph', 'int'),
    ('MAP', 'Manifold Absolute Pressure', 'map_kpa', '.1f'),
    ('RPM', 'Engine Speed', 'rpm', 'int'),
    ('TPS', 'Throttle Position', 'tps_percent', '.1f'),
    ('INT', 'Integrator - short-term fuel trim', 'integrator', 'int'),
    ('O2', 'Oxygen Sensor - filtered voltage', 'oxygen_voltage', '.3f'),
    ('VOLT', 'Battery / System Voltage', 'battery_voltage', '.1f'),
    ('KNOCK_CNT', 'Knock Event Counter', 'knock_count', 'int'),
    ('BLM', 'Block Learn Multiplier - learned trim', 'block_learn', 'int'),
    ('O2_CNT', 'Oxygen Rich/Lean Cross Counter', 'oxygen_cross_count', 'int'),
    ('FP', 'Fuel Pump Switch Voltage', 'switch_voltage', '.1f'),
    ('IDLE_RPM', 'Idle Speed Target', 'idle_rpm', '.1f'),
    ('SCALED_TPS', 'ECM-scaled Throttle Position', 'scaled_tps_percent', '.1f'),
)

SENSOR_UNITS = ('','steps','\N{DEGREE SIGN}F','MPH','kPa','RPM','%','%',
                'V','V','events','%','counts','V','RPM','%')

# Values only; conditions and sources are in docs/Nominal-References.txt.
# Blank means no defensible single reference (calibration/counter/state dependent).
SENSOR_NOMINALS = ('', '5-30 steps', '196-222 °F', '0 MPH', '101.325 kPa',
                   '525 RPM', '0 %', '0 %', '0.450 V', '13.8-14.2 V',
                   '', '0 %', '', '', '525 RPM', '0 %')
FLAG_NOMINALS = ('0', '', '', '0', '0', '0', '', '1',
                 '0', '', '0', '', '', '', '1', '',
                 '', '', '', '0', '1', '', '', '1')

DTC_NAMES = {
    12: 'Engine not running', 13: 'Oxygen sensor circuit',
    14: 'Coolant temperature high', 15: 'Coolant temperature low',
    21: 'Throttle position high', 22: 'Throttle position low',
    23: 'Not used', 24: 'Vehicle speed sensor',
    25: 'Not used', 31: 'Not used',
    32: 'Exhaust gas recirculation', 33: 'Manifold absolute pressure high',
    34: 'Manifold absolute pressure low', 35: 'Not used', 41: 'Not used',
    42: 'Electronic spark timing', 43: 'Electronic spark control / knock',
    44: 'Oxygen sensor lean', 45: 'Oxygen sensor rich', 51: 'PROM error',
    52: 'Calibration pack missing', 53: 'Not used', 54: 'Fuel pump relay failure',
    55: 'ADU error',
}


def dtc_text(snapshot):
    return ';  '.join(f'{t.code}: {full_label(DTC_NAMES.get(t.code, t.label) if snapshot.profile=="16144288" else t.label)}'
                      for t in sorted(snapshot.trouble_codes, key=lambda t: t.code)) or 'NONE'


# WinALDL flag registers/bits, with abbreviations expanded for this van.
FLAG_ROWS = (
    ('MW2',0,'MW2 b0','Road speed pulse occurred (6.25 ms check)'),
    ('MW2',1,'MW2 b1','Open-loop idle for AIR switch engagement'),
    ('MW2',2,'MW2 b2','Reference pulse occurred (6.25 ms check)'),
    ('MW2',3,'MW2 b3','Factory test mode'),
    ('MW2',4,'MW2 b4','Diagnostic mode'),
    ('MW2',5,'MW2 b5','Assembly Line Diagnostic Link mode'),
    ('MW2',6,'MW2 b6','Regular idle (⭕ first time; 🟢 regular)'),
    ('MW2',7,'MW2 b7','Idle'),
    ('MWAF1',0,'MWAF1 b0','Cranked in clear-flood mode'),
    ('MWAF1',1,'MWAF1 b1','Learn storage enabled'),
    ('MWAF1',2,'MWAF1 b2','Low battery (trip voltage unverified)'),
    ('MWAF1',3,'MWAF1 b3','Cold Park-to-Drive air/fuel decay complete'),
    ('MWAF1',4,'MWAF1 b4','Asynchronous fuel delivery'),
    ('MWAF1',5,'MWAF1 b5','Closed loop for open-loop-idle condition'),
    ('MWAF1',7,'MWAF1 b7','Closed-loop oxygen feedback active'),
    ('MWAF1',6,'MWAF1 b6','Rich mixture'),
    ('MCU2IO',0,'MCU2IO b0','AIR switch solenoid engaged'),
    ('MCU2IO',1,'MCU2IO b1','AIR divert solenoid engaged'),
    ('MCU2IO',2,'MCU2IO b2','Governor overspeed light'),
    ('MCU2IO',3,'MCU2IO b3','Torque converter clutch locked'),
    ('MCU2IO',4,'MCU2IO b4','Park / neutral input'),
    ('MCU2IO',5,'MCU2IO b5','High-gear switch (0=high gear active)'),
    ('MCU2IO',6,'MCU2IO b6','Not used'),
    ('MCU2IO',7,'MCU2IO b7','No air-conditioning request'),
)

def group_voltage_rows(rows):
    """Keep presentation rows together without changing their decoder indices."""
    battery=next((r for r in rows if r[0]=='data' and 'battery' in r[2].lower() and 'voltage' in r[2].lower()),None)
    if battery is None:return rows
    low=[r for r in rows if r[0]=='flag' and 'low battery' in r[2].lower()]
    pump=[r for r in rows if r[0]=='data' and 'fuel pump' in r[2].lower() and 'voltage' in r[2].lower()]
    moved=low+pump
    result=[r for r in rows if r not in moved]
    position=result.index(battery)+1
    result[position:position]=moved
    return result


def group_rpm_rows(rows):
    rpm=next((r for r in rows if r[0]=='data' and r[1]=='RPM'),None)
    targets=[r for r in rows if r[0]=='data' and r[2]=='Idle Speed Target']
    if rpm is None or not targets:return rows
    result=[r for r in rows if r not in targets]
    position=result.index(rpm)+1
    result[position:position]=targets
    return result


class ReferencePulseAverage:
    """Sample-count percentage over an elapsed-time window, not a pulse rate."""
    def __init__(self):
        self.samples=deque()

    def add(self, received, is_set):
        self.samples.append((received,bool(is_set)))
        while self.samples and received-self.samples[0][0]>60:
            self.samples.popleft()
        return 100.0*sum(value for _,value in self.samples)/len(self.samples)


def flag_relevance(snapshot):
    """Display-only applicability; never modify/log a different bit value.

    MW2's idle-only AIR indication follows the ECM idle indication.
    MWAF1 b5 stays visible: A179 logs assert it outside the MW2 idle state.
    Unexpected asserted TCC/A-C-disable states remain visible.
    """
    if snapshot.data_standard.startswith('legacy_'):
        return ['not used' not in f.label.lower() and not (
            f.register=='MCUIO3 (Not in 10k mode)' and not snapshot.raw[0]&0x20) for f in snapshot.flags]
    running=snapshot.rpm > 0
    idle=running and bool(snapshot.raw_fields['MW2'] & 0x80)
    park_neutral=bool(snapshot.raw_fields['MCU2IO'] & 0x10)
    relevance=[]
    for register,bit,_,_ in FLAG_ROWS:
        asserted=bool(snapshot.raw_fields[register] & (1 << bit))
        applies=True
        if snapshot.profile=='1227747' and (register,bit) in (('MW2',1),('MWAF1',5)):
            applies=True
        elif snapshot.profile=='1227747' and (register,bit)==('MWAF1',0):
            applies=False  # Published A058 explicitly says this indication is unreliable.
        elif (register,bit)==('MW2',1):
            applies=idle
        elif (register,bit)==('MCU2IO',3):
            applies=asserted or (running and not park_neutral and snapshot.speed_mph > 0)
        elif (register,bit)==('MCU2IO',6):
            applies=False  # A179 explicitly reserves FRTH.
        elif (register,bit)==('MWAF1',6):
            applies=running  # Rich/lean remains useful in open loop too.
        relevance.append(applies)
    return relevance


def display_values(snapshot, latest=False, show_tps_voltage=False):
    if snapshot.data_standard.startswith('legacy_'):
        from g2500_aldl.legacy import sensor_unit
        values=[]
        for name,value in snapshot.sensors.items():
            if name in ('INT','BLM'):
                values.append(correction_text(value));continue
            unit=sensor_unit(snapshot.data_standard,name)
            text='—' if value is None else str(value) if isinstance(value,int) else f'{value:.3f}'
            if value is not None and latest:
                text+=' '+unit if unit else ''
                if show_tps_voltage and name=='TPS':
                    from g2500_aldl.c1500 import measurements
                    voltage=measurements(snapshot).tps_voltage
                    if voltage is not None:text+=f' ({voltage:.2f}V)'
                if name=='O2':text+=' lean' if value<.45 else ' rich' if value>.45 else ' reference'
            values.append(text)
        return values+[f.set for f in snapshot.flags]+[dtc_text(snapshot)]
    values = []
    for (_, _, attribute, spec),unit in zip(SENSORS,SENSOR_UNITS):
        value = getattr(snapshot, attribute)
        if attribute in ('integrator','block_learn'):
            values.append(correction_text(value));continue
        if value is None:
            values.append('\u2014');continue
        text = str(value) if spec == 'int' else format(value, spec)
        if latest and attribute == 'oxygen_voltage':
            mixture = 'lean' if value < 0.45 else 'rich' if value > 0.45 else 'reference'
            text = f'{value:.2f} V {mixture}'
            values.append(text)
        elif latest and show_tps_voltage and attribute=='tps_percent':
            values.append(f'{text} % ({snapshot.tps_voltage:.2f}V)')
        else:
            values.append(text + (' '+unit if latest and unit else ''))
    values += [bool(snapshot.raw_fields[register] & (1 << bit))
               for register,bit,_,_ in FLAG_ROWS]
    values += [dtc_text(snapshot)]
    return values


def receive(stop, messages, logger, mqtt=None, settings=None,maps=None):
    """One connection owner for both backends; close before interruptible retry."""
    settings = settings or AppConfig.load()
    serial = settings.serial_number
    baud = settings.baudrate
    pinned_serial=None if serial=='auto' else serial
    from g2500_aldl.serial_io import SerialReader,SerialConfig
    from g2500_aldl.connections import available_ports,resolve_port
    from g2500_aldl.live_status import missing_ftdi_status
    delay=1
    while not stop.is_set():
        try:
            frame_length=None if settings.auto_profile else settings.decoder.frame_length
            if settings.backend=='com':
                ports=available_ports()
                if not ports:
                    raise OSError('NO COM PORTS — connect the serial adapter')
                try:chosen=resolve_port(settings,ports)
                except OSError as exc:
                    raise OSError('SELECTED SERIAL ADAPTER MISSING — '+str(exc)) from exc
                # Pin an identity learned from older configs for this session too.
                from dataclasses import replace
                if not settings.com_serial and not settings.com_hwid:settings=replace(settings,**chosen.settings())
                connection=SerialReader(SerialConfig(chosen.device,baudrate=baud,frame_length=frame_length))
                label=f'{chosen.device} / COM {baud}'
            else:
                devices=D2XXAPI().list_devices()
                matches=[d for d in devices if d.device_type==5 and (pinned_serial is None or d.serial_number==pinned_serial)]
                if not matches:
                    raise OSError(missing_ftdi_status(devices,pinned_serial))
                if pinned_serial is None:pinned_serial=select_ftdi_device(devices).serial_number
                connection=D2XXReader(D2XXConfig(pinned_serial,baudrate=baud,frame_length=frame_length))
                label=f'FT232R {pinned_serial} / D2XX {baud}'
            with connection as reader:
                if maps is not None:maps.reset_transients()
                detector=KnownProfileDetector()
                messages.put(('connection',True))
                messages.put(('status', f'CONNECTED  |  {label}  |  waiting for van data'))
                checked=time.monotonic()
                while not stop.is_set():
                    if time.monotonic()-checked>=2:
                        if settings.backend=='com':
                            ports=available_ports()
                            if not ports:raise OSError('NO COM PORTS — connect the serial adapter')
                            if resolve_port(settings,ports).device!=chosen.device:raise OSError('COM assignment changed; reopening selected adapter')
                        else:
                            reader.verify_connected()
                        checked=time.monotonic()
                    for event in reader.read_events():
                        if stop.is_set():
                            break
                        received=time.monotonic()
                        if settings.auto_profile:
                            accepted=detector.feed(event,received)
                            if not accepted:
                                messages.put(('status','Detecting known profile: waiting for 3 matching 20/23-byte frames' if event.valid else f'Waiting for sync: {event.error}'))
                                continue
                        else:
                            accepted=[(event.payload,received)] if event.valid else []
                        if not accepted:
                            messages.put(('status', f'Waiting for sync: {event.error}'))
                            continue
                        selected=settings.for_frame_length(len(accepted[0][0])) if settings.auto_profile else settings
                        if selected.decoder!=settings.decoder:
                            logger.request_close()
                            if mqtt is not None:mqtt.request_close()
                            while not logger.done.is_set() or (mqtt is not None and not mqtt.done.is_set()):
                                if stop.wait(.05):return
                            change={'settings':selected,'ready':threading.Event(),'received':accepted[0][1],
                                    'previous_log_error':logger.status()['error']}
                            messages.put(('profile',change))
                            while not change['ready'].wait(.05):
                                if stop.is_set():return
                            if 'error' in change:
                                messages.put(('status','Profile setup failed: '+change['error']))
                                stop.set();return
                            settings=selected;logger=change['logger'];mqtt=change['mqtt']
                        for payload,received in accepted:
                            delay=1
                            if stop.is_set():break
                            snapshot=decode_frame(payload,settings.decoder)
                            if maps is not None:maps.observe(snapshot,received)
                            logger.submit(snapshot,received)
                            if mqtt is not None:mqtt.submit(snapshot,received)
                            timestamp=(datetime.now()-timedelta(seconds=max(0,time.monotonic()-received))).strftime('%H:%M:%S')
                            features=(logger.live_features(received),) if hasattr(logger,'live_features') else ()
                            messages.put(('frame',(timestamp,snapshot,received)+features))
        except Exception as exc:
            if not stop.is_set():
                messages.put(('connection',False))
                messages.put(('status', f'{exc} | serial disconnected; retrying'))
                stop.wait(delay)
                delay=min(5,delay*2)
    messages.put(('stopped', None))


class VanDisplay:
    def __init__(self, root, settings=None, offline=False, log_directory=None,setup_only=False,database=None):
        self.root = root
        self.database = database
        from pathlib import Path
        icon=Path(__file__).resolve().parent/'assets'/'ALDLai.ico'
        self.icon_error=None
        self.window_icon=None
        try:
            if icon.is_file():
                self.root.iconbitmap(default=str(icon))
                from g2500_aldl.windows_icon import install
                previous=getattr(self.root,'aldlai_window_icon',None)
                if previous is not None:previous.close()
                self.window_icon=install(self.root,icon)
                self.root.aldlai_window_icon=self.window_icon
        except (tk.TclError,OSError) as exc:self.icon_error=str(exc)
        self.setup_only=setup_only
        self.resume_offline=offline
        self.offline=offline or setup_only
        self.log_directory=log_directory
        self.settings = settings or AppConfig.load()
        from g2500_aldl.gauge_history import GaugeHistory
        from g2500_aldl.c1500_logging import log_directory as family_log_directory
        extras=(family_log_directory(self.settings,log_directory),) if self.features_enabled and log_directory is None else ()
        self.gauge_history=GaugeHistory(log_directory or application_directory(),self.settings.decoder,extra_directories=extras)
        from g2500_aldl.maps import ObservedMaps
        self.maps=ObservedMaps(log_directory or application_directory(),self.settings.decoder.data_standard)
        self.root.title(self.settings.title+' - '+self.settings.connection_label+' - '+__version__)
        self.root.configure(bg=BACKGROUND)
        # Use the primary monitor's usable area, keeping the taskbar accessible.
        x, y, width, height = self.work_area()
        self.root.geometry(f'{width//2}x{height-32}+{x+width//2}+{y}')
        self.fonts = {}
        self.root.after(100, self.place_window)
        self.sidebar_collapsed=False
        self.nav_hint=None
        from g2500_aldl.touch_ui import pixels
        self.touch_target=pixels(root,48)
        self.sidebar_expanded_width=pixels(root,200)
        self.sidebar_collapsed_width=self.touch_target+pixels(root,8)
        self.sidebar=tk.Frame(root,bg='#202020',width=self.sidebar_expanded_width)
        self.sidebar.pack(side='left',fill='y');self.sidebar.pack_propagate(False)
        self.menu_button=tk.Button(self.sidebar,text='☰',command=self.toggle_sidebar,
            bg='#202020',fg='#ffffff',activebackground='#383838',activeforeground='#ffffff',
            relief='flat',borderwidth=0,font=('Segoe UI Symbol',-pixels(root,20)),padx=0,pady=0,takefocus=True)
        self.menu_button.place(x=pixels(root,4),y=pixels(root,8),width=self.touch_target,height=self.touch_target)
        tk.Frame(self.sidebar,bg='#202020',height=self.touch_target+pixels(root,16)).pack(fill='x')
        self.menu_button.lift()
        self.nav_buttons={};self.nav_indicators={}
        self.nav_rows={}
        self.nav_icons={'Dashboard':'\ue80f','Focused':'\ue71d','Gauges':'\ue9d9','Maps':'\ue80a','Log':'\ue8a5','Database':'\ue8f1','Config':'\ue713','Specification':'\ue8a5','Clear Faults':'\ue7ba','AI Advisor':'\ue99a'}
        for name,command in [('Config',self.configure_vehicle),('Dashboard',self.show_dashboard),('Focused',self.show_focused),('Gauges',self.show_gauges),('Maps',self.show_maps),
                             ('Log',self.show_log),('AI Advisor',self.show_advisor),*([('Database',self.show_database)] if self.database is not None else []),('Specification',self.open_specification),('Clear Faults',self.clear_faults)]:
            self.add_navigation(name,command)
        self.sidebar_version=tk.Label(self.sidebar,text=__version__+'\n'+self.settings.connection_label,bg='#202020',fg='#999999',
                 font=('Segoe UI',-11),anchor='w',justify='left')
        self.sidebar_version.pack(side='bottom',fill='x',padx=18,pady=18)
        self.content=tk.Frame(root,bg='#202020');self.content.pack(side='left',fill='both',expand=True)
        # Give the footer its own measured layout space instead of painting it
        # against the canvas edge, where DPI/font descenders can be clipped.
        self.footer=tk.Label(self.content,bg='#202020',fg=GREEN,anchor='w',justify='left',
                             font=('Consolas',-pixels(root,14)),height=2,padx=8,pady=pixels(root,10))
        self.footer.pack(side='bottom',fill='x')
        self.footer.configure(cursor='hand2')
        self.footer.bind('<Button-1>',self.open_log_folder)
        self.view_host=tk.Frame(self.content,bg='#202020');self.view_host.pack(fill='both',expand=True)
        from obd1and2.replay import ReplayControls
        self.replay_controls=ReplayControls(root,self.content,self.view_host)
        self.connection_notice=tk.Frame(self.content,bg='#202020',padx=10,pady=6)
        self.connect_button=tk.Button(self.connection_notice,text='Connect',command=self.connect_available,
            bg='#3b3b3b',fg=GREEN,activebackground='#484848',activeforeground=GREEN,
            relief='flat',font=('Segoe UI',12),padx=18,pady=pixels(root,14),takefocus=True)
        self.connect_button.pack(side='right',padx=(10,0))
        self.connection_notice_text=tk.Label(self.connection_notice,bg='#202020',fg=O2_RICH,
            font=('Segoe UI',11),anchor='w',justify='left',wraplength=500)
        self.connection_notice_text.pack(side='left',fill='both',expand=True)
        self.connection_offer=None;self.offer_seen=None;self.offer_checking=False
        self.dashboard=tk.Frame(self.view_host,bg=BACKGROUND);self.dashboard.pack(fill='both',expand=True)
        self.pages={'Dashboard':self.dashboard,'Focused':self.dashboard,'Gauges':self.dashboard};self.config_view=None
        self.log_refresh=0;self.log_path=None
        self.canvas = tk.Canvas(self.dashboard, bg=BACKGROUND, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.clear_button=self.nav_buttons['Clear Faults'];self.config_button=self.nav_buttons['Config']
        self.specification_button=self.nav_buttons['Specification']
        self.show_page('Focused')
        self.history = deque(maxlen=60)
        self.stop = threading.Event()
        self.adapter_stop=threading.Event();self.adapter_updates=queue.Queue(maxsize=1)
        self.messages = queue.Queue()
        self.status = 'Starting '+self.settings.connection_label+' connection...'
        self.recorded_history = None
        self.knock_previous = None
        self.last_frame = None
        self.drp_average = ReferencePulseAverage()
        self.frame_times = deque(maxlen=6)  # Six arrivals give five intervals.
        self.frame_count = 0
        self.latest_o2_voltage = None
        self.latest_snapshot=None
        self.link_connected=False
        self.closing = False
        self.restart_settings=None
        self.previous_log_errors=[]
        from g2500_aldl.c1500_logging import make_logger
        self.reset_disturbance()
        self.logger=make_logger(self.settings,directory=log_directory,flat=log_directory is not None)
        self.start_mqtt()
        def restore_history(directory,decoder,messages):
            try:
                directories=[directory] if log_directory is not None else [directory,documents_directory()/'WinALDL']
                if self.features_enabled:directories.insert(0,self.logger.directory)
                saved=newest_history_in(directories,decoder)
                messages.put(('recorded',saved))
            except (OSError,ValueError):
                messages.put(('recorded',None))
        threading.Thread(target=restore_history,args=(log_directory or application_directory(),self.settings.decoder,self.messages),daemon=True).start()
        self.worker = threading.Thread(target=self.stop.wait,daemon=True) if self.offline else threading.Thread(target=receive, args=(self.stop,self.messages,self.logger,self.mqtt,self.settings,self.maps), daemon=True)
        self.worker.start()
        if not self.offline:
            from g2500_aldl.connection_ui import inventory
            threading.Thread(target=inventory,args=(self.adapter_stop,self.adapter_updates),daemon=True,name='Reconnect inventory').start()
        self.canvas.bind('<Configure>', lambda event: self.paint())
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.poll_timer=self.root.after(100,self.poll)
        if setup_only:
            self.configure_vehicle()
            self.footer.configure(text='Choose your vehicle, then Save and connect. Settings: config.toml beside the EXE',fg='#aaaaaa')
            for label,button in self.nav_buttons.items():
                if label!='Config':button.configure(state='disabled')

    def start_mqtt(self):
        self.mqtt=None
        self.mqtt_error=''
        if not self.offline:
            from g2500_aldl.configuration import read_toml, default_config_path
            try:
                if 'mqtt' in read_toml(default_config_path()):
                    messages=self.messages
                    self.mqtt=MQTTPublisher(MQTTConfig.load(),on_close=lambda: messages.put(('close',None)),decoder_config=self.settings.decoder)
                else:self.mqtt_error='MQTT disabled'
            except (ImportError, ValueError, OSError):
                self.mqtt_error='MQTT unavailable: check config.toml beside the EXE'
        else:self.mqtt_error='Offline package verification'

    def activate_profile(self,change):
        try:
            if change.get('previous_log_error'):self.previous_log_errors.append(change['previous_log_error'])
            self.settings=change['settings']
            self.gauge_history.request_close()
            from g2500_aldl.gauge_history import GaugeHistory
            from g2500_aldl.c1500_logging import log_directory as family_log_directory
            extras=(family_log_directory(self.settings,self.log_directory),) if self.features_enabled and self.log_directory is None else ()
            self.gauge_history=GaugeHistory(self.log_directory or application_directory(),self.settings.decoder,extra_directories=extras)
            self.root.title(self.settings.title+' - '+self.settings.connection_label+' - '+__version__)
            self.history.clear();self.recorded_history=None
            self.frame_times.clear();self.drp_average=ReferencePulseAverage()
            self.last_frame=None;self.frame_count=0;self.latest_o2_voltage=None
            self.latest_snapshot=None
            from g2500_aldl.c1500_logging import make_logger
            self.reset_disturbance()
            self.logger=make_logger(self.settings,directory=self.log_directory,started=change['received'],flat=self.log_directory is not None)
            self.refresh_feature_scope()
            self.start_mqtt()
            change.update(logger=self.logger,mqtt=self.mqtt)
        except Exception as exc:
            change['error']=str(exc)
        finally:
            change['ready'].set()

    @property
    def features_enabled(self):
        from g2500_aldl.c1500 import supports_vehicle
        return supports_vehicle(getattr(getattr(self,'settings',None),'decoder',None))

    def add_navigation(self,name,command,before=None):
        from g2500_aldl.touch_ui import pixels
        row=tk.Frame(self.sidebar,bg='#202020',height=self.touch_target)
        options=dict(fill='x',padx=8,pady=3)
        if before is not None:options['before']=before
        row.pack(**options);row.pack_propagate(False);self.nav_rows[name]=row
        indicator=tk.Frame(row,bg='#202020',width=3);indicator.pack(side='left',fill='y',pady=10)
        button=tk.Button(row,text=name,command=command,bg='#202020',fg='#ffffff',
            activebackground='#383838',activeforeground='#ffffff',relief='flat',borderwidth=0,
            anchor='w',padx=12,pady=12,font=('Segoe UI',-pixels(self.root,15)),takefocus=True)
        button.pack(side='left',fill='both',expand=True)
        button.bind('<Enter>',lambda event:self.show_nav_hint(event.widget,name))
        button.bind('<Leave>',lambda event:self.hide_nav_hint())
        self.nav_buttons[name]=button;self.nav_indicators[name]=indicator

    def refresh_feature_scope(self):
        # The auto-profile transition must add/remove the whole feature surface.
        if 'AI Advisor' in self.pages:self.pages.pop('AI Advisor').destroy()
        if self.active_page=='AI Advisor':self.show_focused()
        if 'AI Advisor' not in self.nav_buttons:
            self.add_navigation('AI Advisor',self.show_advisor,before=self.nav_rows.get('Database',self.nav_rows['Specification']))
        self.update_sidebar()

    def reset_disturbance(self):
        from g2500_aldl.c1500_advisor import MisfireDetector
        self.disturbance_detector=MisfireDetector() if self.features_enabled else None
        self.truck_seen_running=self.truck_stopped=False

    def feature_sample(self,snapshot,received,recorded_count=None):
        if not self.features_enabled:return ()
        from g2500_aldl.c1500 import measurements
        if self.disturbance_detector is None:self.reset_disturbance()
        s=measurements(snapshot)
        if s.rpm>0 and self.truck_seen_running and self.truck_stopped:self.disturbance_detector.reset()
        if s.rpm>0:self.truck_seen_running,self.truck_stopped=True,False
        else:self.truck_stopped=self.truck_seen_running
        active,count=self.disturbance_detector.update(s.rpm,s.map_kpa,s.tps_percent,s.oxygen_voltage,received)
        if recorded_count is not None:
            try:count=max(0,int(recorded_count))
            except (TypeError,ValueError):pass
        return s.tps_voltage,(active,count)

    def show_advisor(self):
        if 'AI Advisor' not in self.pages:
            if self.features_enabled:
                from g2500_aldl.c1500_advisor_view import AdvisorPage
                self.pages['AI Advisor']=AdvisorPage(self.view_host,self.settings,self.logger)
            else:
                from g2500_aldl.log_advisor_view import LogAdvisorPage
                self.pages['AI Advisor']=LogAdvisorPage(self.view_host,self.settings,self.logger)
        self.show_page('AI Advisor')
        self.pages['AI Advisor'].start('local')

    def work_area(self):
        try:
            import ctypes
            from ctypes import wintypes
            rect=wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48,0,ctypes.byref(rect),0):
                return rect.left,rect.top,rect.right-rect.left,rect.bottom-rect.top
        except (ImportError,AttributeError,OSError):
            pass
        return 0,0,self.root.winfo_screenwidth(),self.root.winfo_screenheight()

    def place_window(self):
        # Exact outer-window bounds: right half, full usable monitor height.
        try:
            import ctypes
            x,y,width,height=self.work_area()
            handle=ctypes.windll.user32.GetParent(self.root.winfo_id())
            ctypes.windll.user32.MoveWindow(handle,x+width//2,y,width-width//2,height,True)
            from g2500_aldl.windows_chrome import apply
            self.title_bar_style=apply(self.root)
        except (AttributeError,OSError):
            pass

    def rows(self):
        if self.settings.decoder.data_standard.startswith('legacy_'):
            from g2500_aldl.legacy import profile,NAMES
            p=profile(self.settings.decoder.data_standard)
            rows=[('section','FAULT CODES'),('dtc','DTC',''),('section','DECODED SENSOR DATA - WinALDL interpretation')]
            for i,name in enumerate(p['sensors']):
                rows.append(('data',short_label(name),full_label(NAMES.get(name,(name,''))[0]),i))
                if self.features_enabled and name in ('Knock counter','KNOCK_CNT'):
                    rows.append(('derived','Stumble Cnt','Estimated Stumble Events (RPM/MAP)',-2))
            rows.append(('section','STATUS FLAGS - green=1; red ring=0; gray=N/A'))
            for i,(reg,bit,label) in enumerate((reg,b,label) for reg,labels in p['flags'].items() for b,label in enumerate(labels)):
                short=f'{reg.split(" (")[0]} b{bit}'
                rows.append(('flag',short,full_label(label),len(p['sensors'])+i,reg,bit))
            return group_rpm_rows(group_voltage_rows(rows))
        rows=[('section','FAULT CODES'), ('dtc','DTC',''),
              ('section','DECODED SENSOR DATA')]
        # Keep source indices explicit so display ordering never changes decoding
        # or associates a history/nominal value with the wrong row.
        rich_index=next(i for i,r in enumerate(FLAG_ROWS) if r[:2]==('MWAF1',6))
        rich=FLAG_ROWS[rich_index]
        c1500=self.settings.decoder.profile=='1227747'
        for i,(name,full,_,_) in enumerate(SENSORS):
            if c1500 and i>=13:continue
            rows.append(('data',short_label(name),full_label(full),i))
            if self.features_enabled and name=='KNOCK_CNT':
                rows.append(('derived','Stumble Cnt','Estimated Stumble Events (RPM/MAP)',-2))
            if name=='O2':
                rows.append(('flag',f'{rich[0]} b{rich[1]}',full_label(rich[3]),len(SENSORS)+rich_index,rich[0],rich[1]))
        rows += [('section','STATUS FLAGS - green=1; red ring=0; gray=N/A')]
        for i,(register,bit,short,full) in enumerate(FLAG_ROWS):
            if i==rich_index:continue
            if c1500:
                full=self.settings.decoder.definitions[0][register][bit].replace('_',' ')
            rows.append(('flag',f'{register} b{bit}',full_label(full),len(SENSORS)+i,register,bit))
            if (register,bit)==('MW2',2):
                rows.append(('derived','MW2 b2 60s','Reference Activity - Last 60 Seconds',-1))
        return group_rpm_rows(group_voltage_rows(rows))

    def paint(self):
        if getattr(self,'active_page','Dashboard')=='Maps':
            self.pages['Maps'].refresh()
            return
        if getattr(self,'active_page','Dashboard')=='Gauges':
            from g2500_aldl.gauges import draw,reference_labels
            status=self.live_status_text()
            from g2500_aldl.nominals import sensor_references
            from g2500_aldl.rpm_reference import rpm_warning_reference
            references=sensor_references(self.settings.decoder,self.settings.vehicle,self.latest_snapshot)
            draw(self.canvas,self.latest_snapshot,status,status_color=self.data_status_color(),temperature_reference=references.get('Coolant Temp',''),nominal_references=reference_labels(references),rpm_warning=rpm_warning_reference(self.settings.vehicle),observed_ranges=self.gauge_history.ranges(self.latest_snapshot))
            return
        c=self.canvas
        w,h=c.winfo_width(),c.winfo_height()
        if w<100 or h<100:return
        c.delete('all')
        rows=self.rows()
        from g2500_aldl.nominals import sensor_references,sensor_names,flag_reference,is_reference_pulse
        references=sensor_references(self.settings.decoder,self.settings.vehicle,self.latest_snapshot)
        names=sensor_names(self.settings.decoder)
        focused=getattr(self,'active_page','Dashboard')=='Focused'
        if focused:
            rows = [r for r in rows if r[0] != 'dtc'
                    and not (r[0] == 'section' and r[1] == 'FAULT CODES')
                    and not (r[0] == 'data' and names[r[3]] == 'PROMID')]
        top,bottom=(8 if focused else 77),12
        dtc = self.history[0][2][-1] if self.history else 'Waiting for data'
        # Reserve enough height for every fault description, including a full bitmap.
        dtc_units = 0 if focused else max(2, (len(dtc)+59)//60)
        row_height=(h-top-bottom)/(len(rows)+(1 if focused else dtc_units))
        size=max(8,min(22,int(row_height*0.78)))
        font=('Consolas',-size)
        bold=('Consolas',-size,'bold')
        name_font=('Consolas',-max(6,round(size*0.75)))
        title=('Consolas',-max(12,min(24,size+3)),'bold')
        if not focused:self.paint_dashboard_header(w,size,title)
        measure=tkfont.Font(font=font)
        acronym_width=min(w*.20,max(measure.measure(row[1]) for row in rows if row[0] in ('data','flag','derived'))+14)
        name_measure=tkfont.Font(font=name_font)
        name_width=min(w*.35,max(name_measure.measure(row[2]) for row in rows if row[0] in ('data','flag','derived'))+14)
        nominal_width=max(measure.measure('NOMINAL'),
                          max(measure.measure(v) for v in references.values()))+14
        nominal_width=min(nominal_width,w*.18)
        nominal_start=acronym_width+name_width
        start=nominal_start+nominal_width
        value_width=max(80,measure.measure('0.97 V rich')+14,measure.measure('255 counts')+14)
        if self.features_enabled:value_width=max(value_width,measure.measure('0.0 % (0.58V)')+14)
        columns=max(1,int((w-start)/value_width))
        value_width=(w-start)/columns
        boundaries=[0,acronym_width,nominal_start,start]+[start+value_width*i for i in range(1,columns+1)]
        header_y=top+row_height/2
        self.text(5,header_y,'ACRONYM',acronym_width-10,bold,color='#ffffff')
        self.text(acronym_width+5,header_y,'FULL NAME',name_width-10,bold,color='#ffffff')
        self.text(nominal_start+5,header_y,'NOMINAL',nominal_width-10,bold,color='#ffffff')
        for i in range(columns):
            label=self.history[i][0] if i<len(self.history) else ('LATEST' if i==0 else f'-{i}')
            self.text(start+i*value_width+4,header_y,label,value_width-8,bold,color='#ffffff')
        value_row=0
        yy=top+row_height
        horizontal=[top,yy]
        dtc_y=dtc_end=top
        for row in rows:
            if row[0]=='section':
                c.create_rectangle(0,yy,w,yy+row_height,fill='#071b12',outline='')
                self.text(5,yy+row_height/2,row[1],w-10,bold,color='#ffffff')
            elif row[0]=='dtc':
                dtc_y=yy
                dtc_end=yy+dtc_units*row_height
                self.text(5,yy+row_height/2,'DTC',acronym_width-10,font)
                # One merged cell replaces full name, nominal and all timestamps.
                # Canvas wrapping preserves the complete descriptions; no ellipsis.
                c.create_text(acronym_width+5,yy+4,text=dtc,anchor='nw',
                              width=w-acronym_width-12,fill=fault_color(dtc),font=name_font)
            else:
                value_row=row[3]
                if value_row%2==0:c.create_rectangle(0,yy,w,yy+row_height,fill='#07100c',outline='')
                self.text(5,yy+row_height/2,row[1],acronym_width-10,font)
                self.text(acronym_width+5,yy+row_height/2,row[2],name_width-10,name_font)
                legacy=self.settings.decoder.data_standard.startswith('legacy_')
                unused=row[0]=='flag' and any(term in row[2].casefold() for term in ('not used','unused'))
                if unused:nominal=''
                elif row[0]=='data':nominal=references[names[value_row]]
                elif row[0]=='derived':nominal='0 events' if row[3]==-2 else ''
                elif legacy:nominal=flag_reference(self.settings.decoder.definitions[0][row[4]][row[5]])
                else:nominal=FLAG_NOMINALS[value_row-len(SENSORS)]
                mirror_nominal=not unused and row[0]=='flag' and bool(self.history)
                if mirror_nominal:nominal='1' if self.history[0][2][value_row] else '0'
                if not unused and row[0]=='flag' and row[4:6]==('MWAF1',6) and 'rich' in row[2].lower():
                    # The nominal oxygen-feedback state switches lean/rich.
                    for fraction,on in ((0.35,False),(0.65,True)):
                        self.draw_binary(nominal_start+nominal_width*fraction,yy+row_height/2,on,True,True,row_height)
                elif not unused and row[0]=='flag' and is_reference_pulse(row[2]):
                    # Either sampled state is expected for the brief reference check.
                    radius=min(8,row_height*0.28)
                    cy=yy+row_height/2
                    for fraction,on in ((0.35,True),(0.65,False)):
                        cx=nominal_start+nominal_width*fraction
                        c.create_text(cx,cy,text='🟢' if on else '⭕',
                                      font=('Segoe UI Emoji',-max(8,int(row_height*0.65))),fill=GREEN if on else '#ff0000')
                elif row[0]=='flag' and nominal in ('0','1'):
                    radius=min(8,row_height*0.28)
                    cx=nominal_start+nominal_width/2
                    cy=yy+row_height/2
                    on=nominal=='1'
                    if mirror_nominal:
                        if legacy:
                            from g2500_aldl.legacy import profile
                            count=len(profile(self.settings.decoder.data_standard)['sensors'])
                        else:count=len(SENSORS)
                        self.draw_binary(cx,cy,on,self.history[0][3][value_row-count],row[4:6]==('MWAF1',6),row_height)
                    else:self.draw_binary(cx,cy,on,True,False,row_height)
                else:
                    self.text(nominal_start+5,yy+row_height/2,nominal,nominal_width-10,font)
                for j in range(0 if unused else min(columns,len(self.history))):
                    if row[0]=='derived' and row[3]==-2:
                        active,count=self.history[j][8] if len(self.history[j])>8 else (False,None)
                        value='N/A' if count is None else str(count)+(' events' if j==0 else '')
                    else:
                        value=(f'{self.history[j][4]:.1f}'+(' %' if j==0 else '')) if row[0]=='derived' else self.history[j][2 if j==0 else 1][value_row]
                    if row[0]=='flag':
                        radius=min(8,row_height*0.28)
                        cx=start+(j+0.5)*value_width
                        cy=yy+row_height/2
                        if legacy:
                            from g2500_aldl.legacy import profile
                            count=len(profile(self.settings.decoder.data_standard)['sensors'])
                        else:count=len(SENSORS)
                        relevant=self.history[j][3][value_row-count]
                        rich_bit=row[4:6]==('MWAF1',6)
                        self.draw_binary(cx,cy,value,relevant,rich_bit,row_height)
                    else:
                        color=GREEN
                        if row[0]=='derived' and row[3]==-2:
                            active,count=self.history[j][8] if len(self.history[j])>8 else (False,None)
                            color=IRRELEVANT if count is None else '#ff3030' if active else O2_RICH if count else GREEN
                        elif self.features_enabled and row[0]=='data' and names[value_row]=='TPS':
                            from g2500_aldl.c1500 import tps_calibration_color
                            voltage=self.history[j][7] if len(self.history[j])>7 else None
                            color=tps_calibration_color(float(self.history[j][1][value_row]),voltage)
                        elif row[1]=='O2':
                            # Each history cell carries its own voltage; never use
                            # the newest sample to color older measurements.
                            voltage=float(self.history[j][1][value_row])
                            if voltage < 0.45: color=O2_LEAN
                            elif voltage > 0.45: color=O2_RICH
                        elif row[0]=='data' and names[value_row]=='Coolant Temp':
                            color=temperature_color(float(self.history[j][1][value_row]),references[names[value_row]])
                        elif row[0]=='data' and names[value_row]=='Idle RPM':
                            color=self.history[j][5] if len(self.history[j])>5 else IRRELEVANT
                        elif row[0]=='data' and names[value_row] in ('INT','BLM'):
                            color=trim_color(self.history[j][1][value_row])
                        elif row[0]=='data' and names[value_row] in ('Battery Voltage','BAT','BAT (Not in 10k mode)'):
                            color=voltage_color(self.history[j][1][value_row],references[names[value_row]])
                        elif row[0]=='data' and names[value_row] in ('Knock counter','KNOCK_CNT'):
                            color=self.history[j][6] if len(self.history[j])>6 else GREEN
                        if self.data_status_color()!=GREEN:color=dim_color(color)
                        self.text(start+j*value_width+4,yy+row_height/2,value,value_width-8,
                                  bold if j==0 else font,color=color)
                value_row+=1
            yy += row_height*(dtc_units if row[0]=='dtc' else 1)
            horizontal.append(yy)
        end=h-bottom
        for xx in boundaries:
            if xx in (0,acronym_width,w):
                c.create_line(xx,top,xx,end,fill=GRID)
            else:
                c.create_line(xx,top,xx,dtc_y,fill=GRID)
                c.create_line(xx,dtc_end,xx,end,fill=GRID)
        for yline in horizontal:
            c.create_line(0,yline,w,yline,fill=GRID)
        c.create_line(0,end,w,end,fill=GRID)
        if focused:return
        log=self.logger.status()
        log_text=(log['error'] if log['error'] else f"LOGGING: {log['written']} saved / {log['pending']} queued  |  {log['path']}")
        if self.features_enabled and not log['error']:
            if log.get('state')=='armed':log_text='LOGGING: Armed — waiting for valid ECU data'
            elif log.get('state')=='engine_stopped':log_text='LOGGING: Engine stopped; retaining ECU data  |  '+log_text
        if self.previous_log_errors:log_text+='  |  EARLIER LOG: '+self.previous_log_errors[-1]
        if self.maps.error:log_text+=' | '+self.maps.error
        if log['dropped']:log_text+=f"  |  UNSAVED: {log['dropped']}"
        if self.setup_only:log_text='Choose your vehicle, then Save and connect. Settings: config.toml beside the EXE'
        self.footer.configure(text=log_text,wraplength=max(100,w-16),
                              font=('Consolas',-max(self.touch_target*14//48,size-2)))

    def draw_binary(self,cx,cy,value,relevant,rich_bit,row_height):
        """Shared circle convention for latest/history and mirrored nominals."""
        radius=min(8,row_height*0.28)
        if relevant and not rich_bit:
            self.canvas.create_text(cx,cy,text='🟢' if value else '⭕',
                font=('Segoe UI Emoji',-max(8,int(row_height*0.65))),fill=GREEN if value else '#ff0000')
        else:
            fill=(O2_RICH if rich_bit else GREEN) if value else '#000000'
            outline=(O2_RICH if value else O2_LEAN) if rich_bit else (GREEN if value else '#ff3030')
            if not relevant:fill=outline=IRRELEVANT
            self.canvas.create_oval(cx-radius,cy-radius,cx+radius,cy+radius,fill=fill,outline=outline,width=2)

    def data_status_color(self):
        flowing=self.link_connected and self.recorded_history is None and self.last_frame is not None and time.monotonic()-self.last_frame<=4
        return GREEN if flowing else O2_RICH

    def live_status_text(self):
        from g2500_aldl.live_status import live_status
        return live_status(self.status,self.link_connected,self.last_frame,time.monotonic(),
                           getattr(self.latest_snapshot,'rpm',None),
                           self.recorded_history is not None,backend=self.settings.backend)

    def paint_dashboard_header(self,w,size,title):
        heading=self.settings.title+' | ECU '+str(self.settings.ecu.get('service_number','Unknown'))
        heading_font=tkfont.Font(font=title)
        fitted_title=title
        if heading_font.measure(heading)>w-20:
            fitted_title=(title[0],-max(7,int(abs(title[1])*(w-20)/heading_font.measure(heading))),title[2])
        self.canvas.create_text(10,14,text=heading,anchor='w',fill='#ffffff',font=fitted_title)
        status=self.live_status_text()
        age=''
        if self.last_frame is not None:
            elapsed=time.monotonic()-self.last_frame
            age=f'  |  last frame {elapsed:.1f}s ago'
            if len(self.frame_times)>1:
                span=self.frame_times[-1]-self.frame_times[0]
                hz=(len(self.frame_times)-1)/span if span>0 else 0.0
                age+=f'  |  {hz:.2f} Hz'
            else:
                age+='  |  -- Hz'
        self.text(10,39,status+age,w-20,('Consolas',-max(8,size-1)),color=self.data_status_color())
        self.text(10,61,'Uptime '+uptime_text()+' | '+(self.recorded_history.warning if self.recorded_history and self.recorded_history.warning else (self.mqtt.status() if self.mqtt else self.mqtt_error)),w-20,('Consolas',-max(8,size-2)))

    def text(self,x,y,text,width,font,color=GREEN):
        if font not in self.fonts:self.fonts[font]=tkfont.Font(font=font)
        f=self.fonts[font]
        text=str(text)
        if f.measure(text)>width:
            while text and f.measure(text+'...')>width:text=text[:-1]
            text+='...'
        if '⭕' in text or '🟢' in text:
            for character in text:
                self.canvas.create_text(x,y,text=character,anchor='w',
                                        fill='#ff0000' if character=='⭕' else color,font=font)
                x+=f.measure(character)
        else:
            self.canvas.create_text(x,y,text=text,anchor='w',fill=color,font=font)

    def poll(self):
        if self.closing:return
        if self.active_page=='Log' and time.monotonic()-self.log_refresh>=2:self.refresh_log_page()
        while True:
            try:kind,value=self.messages.get_nowait()
            except queue.Empty:break
            if kind=='close':
                self.close()
                return
            if kind=='profile':
                self.activate_profile(value)
            elif kind=='connection':
                self.link_connected=bool(value)
                self.reset_disturbance()
                # Previous-session frames cannot establish this connection's state.
                self.last_frame=None
                self.knock_previous=None
                self.frame_times.clear();self.drp_average=ReferencePulseAverage()
            elif kind=='recorded':
                self.restore_recorded(value)
            elif kind=='status':self.status=value
            elif kind=='connect_candidate':
                self.offer_checking=False
                if value is not None and not self.link_connected:
                    try:
                        from g2500_aldl.configuration import read_toml,default_config_path
                        from g2500_aldl.vehicle_catalog import find_application
                        from g2500_aldl.selection import save_selection
                        selection=read_toml(default_config_path()).get('selection',{})
                        application=find_application(selection)
                        if application is None:raise ValueError('Choose the vehicle in Config before connecting')
                        save_selection(application,transport=value.transport,vin=selection.get('vin',''))
                        self.apply_vehicle(application)
                        return
                    except (OSError,ValueError) as exc:messagebox.showerror('Unable to connect',str(exc),parent=self.root)
                if self.connection_offer is not None:
                    self.connection_notice_text.configure(text=self.connection_offer.label+' · Could not verify adapter; retry Connect or choose an adapter in Config.')
                    self.connect_button.configure(state='normal')
            elif kind=='frame':
                if getattr(self,'log_replay_active',False):
                    self.log_replay_active=False
                    self.replay_controls.close()
                self.link_connected=True
                timestamp,snapshot,received=value[:3]
                if self.recorded_history is not None:
                    self.history.clear();self.drp_average=ReferencePulseAverage()
                    self.recorded_history=None
                    self.reset_disturbance()
                self.latest_o2_voltage=snapshot.oxygen_voltage
                self.latest_snapshot=snapshot
                self.gauge_history.observe(snapshot)
                if self.last_frame is None or received-self.last_frame>4:self.knock_previous=None
                count=knock_count(snapshot)
                knock_sample_color=knock_color(count,self.knock_previous)
                self.knock_previous=count
                features=(value[3] if len(value)>3 else None) or self.feature_sample(snapshot,received)
                self.history.appendleft((timestamp,display_values(snapshot),display_values(snapshot,latest=True,show_tps_voltage=self.features_enabled),
                                         flag_relevance(snapshot),
                                         self.drp_average.add(received,bool(snapshot.raw_fields.get('MW2',0) & 4)),
                                         target_rpm_color(snapshot),knock_sample_color)+features)
                # Do not average across a disconnected/stale reception gap.
                if self.last_frame is not None and received-self.last_frame>4:
                    self.frame_times.clear()
                self.frame_times.append(received)
                self.last_frame=received;self.frame_count+=1
                self.status=f'LIVE  |  {"AUTO " if self.settings.auto_profile else ""}{self.settings.decoder.display_name} / {len(snapshot.raw)} bytes  |  PROM {snapshot.prom_id}  |  {snapshot.rpm} RPM'
        try:self.update_connection_offer(*self.adapter_updates.get_nowait())
        except queue.Empty:pass
        if self.link_connected:
            self.connection_offer=None;self.connection_notice.pack_forget()
        self.paint()
        self.poll_timer=self.root.after(250,self.poll)

    def update_connection_offer(self,ports,error='',devices=(),device_error=''):
        from g2500_aldl.connection_offer import replacement_offer
        self.offer_seen=time.monotonic()
        if self.link_connected or self.closing or self.setup_only:
            self.connection_offer=None
        else:
            candidate=None if error or device_error else replacement_offer(self.settings,ports,devices)
            # Keep the named choice through uncertain enumeration. A newly
            # clear replacement can update it; gaps must not remove a target
            # while the user is reaching for it. Every click rechecks identity.
            if candidate is not None:self.connection_offer=candidate
        if self.connection_offer is None:self.connection_notice.pack_forget();return
        self.connection_notice_text.configure(text='Connect to '+self.connection_offer.label+' · Availability checked when clicked',
            wraplength=max(150,self.content.winfo_width()-150))
        self.connect_button.configure(state='disabled' if self.offer_checking else 'normal')
        if not self.connection_notice.winfo_manager():self.connection_notice.pack(side='top',fill='x',before=self.view_host)

    def connect_available(self):
        if self.connection_offer is None or self.offer_checking or self.closing or self.link_connected:return
        expected=self.connection_offer;self.offer_checking=True;self.connect_button.configure(state='disabled')
        settings=self.settings;messages=self.messages;stop=self.stop
        def check():
            from g2500_aldl.connections import available_ports
            from g2500_aldl.connection_offer import offer_available
            try:available=offer_available(settings,expected,available_ports(),D2XXAPI().list_devices())
            except Exception:available=False
            if not stop.is_set():messages.put(('connect_candidate',expected if available else None))
        threading.Thread(target=check,daemon=True,name='Validate replacement cable').start()

    def restore_recorded(self,saved):
        # A slow disk read must never replace live data already received.
        if saved is None or self.last_frame is not None:return
        if hasattr(self,'settings') and saved.rows[-1].snapshot.profile!=self.settings.decoder.profile:return
        self.recorded_history=saved
        self.history.clear()
        average=ReferencePulseAverage()
        previous=None
        self.reset_disturbance()
        for row in saved.rows:
            snapshot=row.snapshot
            count=knock_count(snapshot)
            self.history.appendleft((saved.timestamp(row).split(' ')[1],
                                     display_values(snapshot),display_values(snapshot,latest=True,show_tps_voltage=self.features_enabled),
                                     flag_relevance(snapshot),
                                     average.add(row.time_seconds,bool(snapshot.raw_fields.get('MW2',0) & 4)),
                                     target_rpm_color(snapshot),knock_color(count,previous))
                                    +self.feature_sample(snapshot,row.time_seconds,row.columns.get('DERIVED:MISFIRE_CNT')))
            previous=count
        self.latest_o2_voltage=saved.rows[-1].snapshot.oxygen_voltage
        self.latest_snapshot=saved.rows[-1].snapshot

    def open_specification(self):
        if self.settings.decoder.data_standard.startswith('legacy_'):
            from g2500_aldl.legacy import profile
            from g2500_aldl.vehicle_catalog import REFERENCE
            p=profile(self.settings.decoder.data_standard)
            self.show_text_page('Specification','Specification',
                'WinALDL 1.10a family: '+p['name']+'\n\n'+REFERENCE['notes'].get(str(p['index']),'')+
                '\n\nSource: https://winaldl.joby.se/aldldata.htm\n\nThese are WinALDL interpretations; confirm the installed ECM and calibration.')
            return
        from pathlib import Path
        path=Path(__file__).resolve().parent/'research'/('A058.DS' if self.settings.decoder.profile=='1227747' else 'A179.DS')
        try:
            if not path.is_file():raise FileNotFoundError(f'Specification not found: {path}')
            self.show_text_page('Specification','Specification',path.read_text(encoding='utf-8',errors='replace'),monospace=True)
        except OSError as exc:
            messagebox.showerror('Specification',str(exc),parent=self.root)

    def open_log_folder(self, event=None):
        import os
        from pathlib import Path
        path=self.logger.status().get('path')
        if not path:return
        try:
            os.startfile(str(Path(path).parent))
        except OSError as exc:
            messagebox.showerror('Open log folder',str(exc),parent=self.root)

    def clear_faults(self):
        # No verified electronic erase operation on this van's 160-baud path.
        # Keep the actual ECM-reported bits visible; never clear them locally.
        self.show_text_page('Clear Faults','Clear Faults - manual ECM reset required',
            'This 160-baud ALDL connection has no supported electronic '
            'clear-code command. This button does not erase ECM memory.\n\n'
            '1992 GMC G2500 Vandura 5.7L TBI - manual reset procedure:\n'
            '1. Stop the engine and turn the ignition OFF.\n'
            '2. Remove the 10 A ECM B fuse (constant battery / memory power) '
            'for at least 30 seconds. The 10 A ECM I fuse is ignition power; '
            'removing ECM I alone does not disconnect the memory feed. '
            'GM labels these ECM B and ECM I, not ECM A.\n'
            '3. Reinstall the fuse, restart, and watch the DTC row for codes '
            'that return. Allow a normal warm-up and appropriate operating conditions.\n\n'
            'GM explicitly describes stored codes remaining after the light goes out '
            'when an intermittent fault disappears.\n\n'
            'Resetting ECM memory also resets learned fuel corrections. '
            'The dashboard continues logging and only updates codes from received data.',
            )

    def close(self):
        if self.closing:return
        self.replay_controls.close()
        self.gauge_history.request_close()
        pulse=getattr(getattr(self,'config_view',None),'save_pulse',None)
        if pulse is not None:pulse.stop()
        if getattr(self,'poll_timer',None):self.root.after_cancel(self.poll_timer)
        self.closing=True;self.stop.set();self.status='Disconnecting adapter...';self.paint()
        self.adapter_stop.set()
        if self.mqtt is not None: self.mqtt.request_close()
        self.await_close()

    def await_close(self):
        if self.worker.is_alive():self.root.after(50,self.await_close)
        else:
            self.logger.request_close()
            self.maps.request_close()
            if self.logger.done.is_set() and self.maps.done.is_set() and (self.mqtt is None or self.mqtt.done.is_set()):
                if self.database is not None and not self.database.done.is_set():
                    self.database.request_close()
                    self.root.after(50,self.await_close)
                    return
                if getattr(self,'restart_settings',None) is not None:
                    root=self.root;settings=self.restart_settings
                    collapsed=self.sidebar_collapsed
                    for widget in root.winfo_children():widget.destroy()
                    self.__init__(root,settings=settings,offline=self.resume_offline,log_directory=self.log_directory)
                    if collapsed:self.toggle_sidebar()
                elif getattr(self,'on_closed',None):self.on_closed()
                else:self.root.destroy()
            else:
                self.status='Saving and closing log file...'
                self.paint()
                self.root.after(50,self.await_close)

    def configure_vehicle(self):
        if self.closing:return
        from g2500_aldl.selection import build_chooser
        if self.config_view is None or getattr(self,'config_discarded',False):
            if self.config_view is not None:self.config_view.destroy()
            self.config_view=build_chooser(self.view_host,on_save=self.apply_vehicle)
            self.config_discarded=False
            self.pages['Config']=self.config_view
        self.show_page('Config')
        if self.sidebar_collapsed:self.update_sidebar()

    def apply_vehicle(self,application):
        self.restart_settings=AppConfig.load()
        self.show_dashboard()
        self.close()

    def toggle_sidebar(self):
        self.hide_nav_hint()
        self.sidebar_collapsed=not self.sidebar_collapsed
        self.update_sidebar()

    def update_sidebar(self):
        from g2500_aldl.touch_ui import pixels
        collapsed=self.sidebar_collapsed
        self.sidebar.configure(width=self.sidebar_collapsed_width if collapsed else self.sidebar_expanded_width)
        self.menu_button.configure(text='☰')
        self.sidebar_version.configure(text='' if collapsed or self.active_page=='Focused' else __version__+'\n'+self.settings.connection_label)
        for name,button in self.nav_buttons.items():
            self.nav_rows[name].pack_configure(padx=4 if collapsed else 8)
            button.configure(text=self.nav_icons[name] if collapsed else name,
                font=('Segoe MDL2 Assets',-pixels(self.root,20)) if collapsed else ('Segoe UI',-pixels(self.root,15)),
                padx=7 if collapsed else 12)
        self.root.after_idle(self.paint)

    def show_nav_hint(self,button,label):
        self.hide_nav_hint()
        if not self.sidebar_collapsed:return
        self.nav_hint=tk.Label(self.root,text=label,bg='#383838',fg='#ffffff',
                              font=('Segoe UI',-13),padx=10,pady=7,relief='solid',borderwidth=1)
        self.nav_hint.place(x=self.sidebar.winfo_width()+6,y=button.winfo_rooty()-self.root.winfo_rooty())
        self.nav_hint.lift()

    def hide_nav_hint(self):
        if self.nav_hint is not None:self.nav_hint.destroy();self.nav_hint=None

    def show_page(self,name):
        self.hide_nav_hint()
        if getattr(self,'active_page',None)=='Config' and name!='Config':
            self.config_discarded=True
            if self.config_view is not None:self.config_view.save_pulse.stop()
        self.active_page=name
        for page in self.pages.values():page.pack_forget()
        self.pages[name].pack(fill='both',expand=True)
        for label,button in self.nav_buttons.items():
            button.configure(bg='#333333' if label==name else '#202020')
            self.nav_indicators[label].configure(bg='#60cdff' if label==name else '#202020')
        self.footer.pack_forget()
        if name!='Focused':self.footer.pack(side='bottom',fill='x',before=self.view_host)
        self.sidebar_version.configure(text='' if name=='Focused' or self.sidebar_collapsed else __version__+'\n'+self.settings.connection_label)
        self.root.after_idle(self.paint)

    def show_dashboard(self):self.show_page('Dashboard')

    def show_focused(self):self.show_page('Focused')

    def show_gauges(self):self.show_page('Gauges')

    def show_maps(self):
        if 'Maps' not in self.pages:
            from g2500_aldl.map_view import MapView
            self.pages['Maps']=MapView(self.view_host,self.maps,self.settings.vehicle)
        self.show_page('Maps')

    def show_log(self):
        from g2500_aldl.touch_ui import pixels
        if 'Log' not in self.pages:
            frame=tk.Frame(self.view_host,bg='#202020',padx=24,pady=24)
            tk.Label(frame,text='Log',bg='#202020',fg='#ffffff',font=('Segoe UI',-pixels(self.root,26),'bold'),anchor='w').pack(fill='x',pady=(0,20))
            tk.Label(frame,text='Most recent log',bg='#202020',fg='#ffffff',font=('Segoe UI',12,'bold'),anchor='w').pack(fill='x',pady=(0,12))
            entry_frame=tk.Frame(frame,bg='#202020',height=self.touch_target)
            entry_frame.pack(fill='x');entry_frame.pack_propagate(False)
            self.log_path_entry=tk.Entry(entry_frame,state='readonly',
                readonlybackground='#2b2b2b',fg='#ffffff',font=('Segoe UI',12),relief='solid',borderwidth=1)
            self.log_path_entry.pack(fill='both',expand=True)
            self.log_path_entry.bind('<ButtonRelease-1>',lambda event:self.log_path_entry.selection_range(0,'end'))
            self.log_info=tk.Label(frame,text='',bg='#202020',fg='#cccccc',font=('Segoe UI',12),anchor='w',justify='left',wraplength=750)
            self.log_info.pack(fill='x',pady=16)
            self.aldl_count=tk.Label(frame,text='',bg='#202020',fg='white',anchor='w',font=('Segoe UI',12,'bold'))
            self.aldl_count.pack(fill='x')
            self.aldl_list=tk.Listbox(frame,bg='#181c1a',fg='white',selectbackground='#315b52',
                                     font=('Segoe UI',12),height=6,exportselection=False)
            self.aldl_list.pack(fill='both',expand=True,pady=6)
            self.aldl_log_paths=[]
            self.log_buttons=[]
            for label,action in [('Replay selected',self.replay_selected_log),('Open external log…',self.choose_replay_log),
                                 ('Export selected…',self.export_selected_log),('AI Advisor · selected',self.analyze_selected_log),('Open most recent log',self.open_latest_log),
                                 ('Open Explorer location',self.open_latest_log_folder),('Copy file path',self.copy_latest_log_path)]:
                area=tk.Frame(frame,bg='#202020',height=self.touch_target)
                area.pack(fill='x',pady=6);area.pack_propagate(False)
                button=tk.Button(area,text=label,command=action,bg='#3b3b3b',fg='#ffffff',
                    activebackground='#484848',activeforeground='#ffffff',relief='flat',anchor='w',
                    padx=18,font=('Segoe UI',12),takefocus=True)
                button.pack(fill='both',expand=True)
                if label=='Open external log…':self.log_external_button=button
                else:self.log_buttons.append(button)
            self.pages['Log']=frame
        self.refresh_log_page();self.show_page('Log')

    def show_database(self):
        if self.database is None:return
        if 'Database' not in self.pages:
            from obd1and2.archive_ui import DatabasePage
            self.pages['Database']=DatabasePage(self.view_host,self.database,
                recording_path=lambda:self.logger.status().get('path') or (self.recorded_history.path if self.recorded_history else None))
        self.show_page('Database')

    def refresh_log_page(self):
        from g2500_aldl.logging_io import most_recent_log
        self.log_refresh=time.monotonic()
        try:
            latest=most_recent_log(self.logger.directory)
            self.log_path=latest.absolute() if latest else None
            status='Tap the path to select it, or use Copy file path. Updated automatically.' if self.log_path else 'No timestamped WinALDL log files found.'
        except OSError as exc:self.log_path=None;status='Unable to read the log folder: '+str(exc)
        value=str(self.log_path) if self.log_path else ''
        if self.log_path_entry.get()!=value:
            self.log_path_entry.configure(state='normal');self.log_path_entry.delete(0,'end')
            self.log_path_entry.insert(0,value);self.log_path_entry.configure(state='readonly')
        self.log_info.configure(text=status)
        for button in self.log_buttons:button.configure(state='normal' if self.log_path or button is getattr(self,'log_external_button',None) else 'disabled')
        if hasattr(self,'aldl_list'):
            from obd1and2.log_destination import recordings
            paths=recordings(self.log_directory or self.logger.directory)
            if paths!=self.aldl_log_paths:
                selected=self.selected_aldl_log()
                self.aldl_list.delete(0,'end');self.aldl_log_paths=paths
                for path in paths:self.aldl_list.insert('end',path.name)
                if selected in paths:self.aldl_list.selection_set(paths.index(selected))
            self.aldl_count.configure(text=f'{len(paths)} ALDL recordings available')

    def selected_aldl_log(self):
        if not hasattr(self,'aldl_list'):return None
        selected=self.aldl_list.curselection()
        return self.aldl_log_paths[selected[0]] if selected else None

    def choose_replay_log(self):
        from tkinter import filedialog
        name=filedialog.askopenfilename(parent=self.root,title='Choose ALDL log',initialdir=self.logger.directory,
                                        filetypes=[('ALDL recordings','*.aldl *.txt'),('All files','*.*')])
        if name:self.replay_aldl_log(Path(name))

    def replay_selected_log(self):
        path=self.selected_aldl_log()
        if path:
            if path.suffix.lower()=='.jsonl' and hasattr(self.root,'open_recording'):
                self.root.open_recording(path)
            else:self.replay_aldl_log(path)

    def analyze_selected_log(self):
        path=self.selected_aldl_log()
        if not path:return
        if path.suffix.lower()=='.jsonl' and hasattr(self.root,'open_recording'):
            self.root.open_recording(path,advisor=True);return
        self.analyze_path(path)

    def analyze_path(self,path):
        from g2500_aldl.log_advisor_view import LogAdvisorPage
        name='Selected AI Advisor'
        if name in self.pages:self.pages[name].destroy()
        page=LogAdvisorPage(self.view_host,self.settings,self.logger)
        self.pages[name]=page
        self.show_page(name);page.load(path)

    def export_selected_log(self):
        from tkinter import filedialog
        import shutil
        path=self.selected_aldl_log()
        if not path:return
        obd=path.suffix.lower()=='.jsonl'
        target=filedialog.asksaveasfilename(parent=self.root,title='Export recording',
            initialfile=path.name if obd else path.stem+'.aldl',
            defaultextension='.jsonl' if obd else '.aldl',
            filetypes=[('OBD-II recording','*.jsonl')] if obd else [('Portable ALDL','*.aldl'),('WinALDL text','*.txt')])
        if target:
            try:
                from obd1and2.log_destination import export_recording
                export_recording(path,target)
            except (OSError,ValueError) as exc:messagebox.showerror('Export log',str(exc),parent=self.root)

    def replay_aldl_log(self,path,replay=True):
        if self.link_connected:
            messagebox.showinfo('Replay log','Disconnect the live adapter before replaying a log.',parent=self.root);return
        try:
            from g2500_aldl.configuration import read_toml
            from g2500_aldl.decoder import DecoderConfig
            from g2500_aldl.logs import read_winaldl_log
            import zipfile, tempfile
            from g2500_aldl.log_bundle import unpack_bundle
            with tempfile.TemporaryDirectory() as temporary:
                source=unpack_bundle(path,temporary) if zipfile.is_zipfile(path) else path
                sidecar=source.with_suffix('.meta.toml')
                config=DecoderConfig(**read_toml(sidecar)['decoder']) if sidecar.exists() else self.settings.decoder
                if config.profile!=self.settings.decoder.profile:
                    raise ValueError('Select the matching decoder profile in Config before replaying this log.')
                rows=list(read_winaldl_log(source,config))
            if not rows:raise ValueError('No complete frames in this log.')
        except (OSError,ValueError,KeyError,TypeError) as exc:
            messagebox.showerror('Replay log',str(exc),parent=self.root);return
        from datetime import datetime
        try:started=datetime.strptime(path.name,'%Y%m%d_%H%M%S_LOG.txt')
        except ValueError:started=datetime.fromtimestamp(path.stat().st_mtime)
        if not replay:
            from g2500_aldl.history import RecordedHistory
            self.restore_recorded(RecordedHistory(path,tuple(rows[-60:]),started))
            self.status=f'OPENED  |  {path.name}  |  {len(rows)} frames'
            self.show_focused();self.paint();return
        self.last_frame=None
        self.show_focused()
        def frames():
            for index,row in enumerate(rows):
                delay=0 if index==0 else max(50,min(5000,int((row.time_seconds-rows[index-1].time_seconds)*1000)))
                yield delay,index
        def step(index):
            from g2500_aldl.history import RecordedHistory
            self.restore_recorded(RecordedHistory(path,tuple(rows[max(0,index-59):index+1]),started))
            self.status=f'REPLAY  |  {path.name}  |  {index+1}/{len(rows)} frames'
            self.paint()
        self.log_replay_active=True
        self.replay_controls.start(frames,step)

    def open_latest_log(self):
        import os
        self.refresh_log_page()
        if self.log_path:
            try:os.startfile(str(self.log_path))
            except OSError as exc:messagebox.showerror('Open log',str(exc),parent=self.root)

    def open_latest_log_folder(self):
        import os
        self.refresh_log_page()
        if self.log_path:
            try:os.startfile(str(self.log_path.parent))
            except OSError as exc:messagebox.showerror('Open Explorer location',str(exc),parent=self.root)

    def copy_latest_log_path(self):
        self.refresh_log_page()
        if self.log_path:
            self.root.clipboard_clear();self.root.clipboard_append(str(self.log_path))
            self.log_info.configure(text='File path copied.')

    def show_text_page(self,name,title,text,monospace=False):
        from g2500_aldl.touch_ui import pixels,touch_text
        if name in self.pages:self.pages[name].destroy()
        frame=tk.Frame(self.view_host,bg='#202020',padx=24,pady=24)
        tk.Label(frame,text=title,bg='#202020',fg='#ffffff',font=('Segoe UI',-26,'bold'),anchor='w').pack(fill='x',pady=(0,20))
        area=tk.Frame(frame,bg='#202020');area.pack(fill='both',expand=True)
        body=tk.Text(area,wrap='word',bg='#2b2b2b',fg='#ffffff',relief='flat',padx=18,pady=18,
                     font=('Consolas' if monospace else 'Segoe UI',-pixels(self.root,15)))
        scroll=tk.Scrollbar(area,command=body.yview,width=self.touch_target);scroll.pack(side='right',fill='y')
        body.configure(yscrollcommand=scroll.set);body.pack(side='left',fill='both',expand=True)
        body.insert('1.0',text);body.configure(state='disabled')
        touch_text(body)
        self.pages[name]=frame;self.show_page(name)


def main():
    import sys
    if len(sys.argv)>1 and sys.argv[1]=='--smoke-test':
        from g2500_aldl.portable import smoke_test
        smoke_test(sys.argv[2])
        return
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('kj4dxk.ALDLai')
    except (AttributeError,OSError):
        pass
    root=tk.Tk()
    try:
        from g2500_aldl.selection import selection_required
        from g2500_aldl.configuration import migrate_legacy_configuration
        migrate_legacy_configuration()
        VanDisplay(root,setup_only=selection_required())
        root.mainloop()
    except Exception as exc:
        messagebox.showerror('ALDLai startup',f'Unable to open ALDLai:\n{exc}\n\nCheck config.toml beside the EXE and folder permissions.',parent=root)
        root.destroy()

if __name__=='__main__':main()
