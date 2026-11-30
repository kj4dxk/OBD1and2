"""Home Assistant MQTT discovery and live Snapshot publishing; no USB ownership.

The dashboard feeds submit() from its existing core decoder stream. Networking
runs independently, keeps only the newest sample, and never blocks FTDI reads.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import re
from pathlib import Path
import threading
import time

from .decoder import decode_frame, DecoderConfig
from .a179 import DTC_LABELS
from .logging_io import documents_directory
from .uptime import uptime_seconds
from .fuel_trim import correction_percent

UPTIME_INTERVAL=5

DEVICE_ID = 'obd1and2_aldl_g2500'
BASE = 'obd1and2/aldl/g2500'
CLOSE_TOPIC = BASE + '/command/close'
CLOSE_PAYLOAD = 'PRESS'
APP_AVAILABILITY = BASE + '/app/availability'

def flag_key(register,bit):
    return re.sub(r'[^a-z0-9]+','_',register.lower()).strip('_')+f'_{bit}'
SENSORS = (
    ('prom_id', 'PROMID Calibration ID', None, None),
    ('iac_steps', 'IAC Idle Air Control', 'steps', None),
    ('coolant_f', 'CT Coolant Temperature', '\u00b0F', 'temperature'),
    ('speed_mph', 'MPH Vehicle Speed', 'mph', 'speed'),
    ('map_kpa', 'MAP Manifold Absolute Pressure', 'kPa', 'pressure'),
    ('rpm', 'RPM Engine Speed', 'RPM', None),
    ('tps_percent', 'TPS Throttle Position', '%', None),
    ('integrator', 'INT Short-term Fuel Correction', '%', None),
    ('oxygen_voltage', 'O2 Oxygen Sensor', 'V', 'voltage'),
    ('battery_voltage', 'VOLT System Voltage', 'V', 'voltage'),
    ('knock_count', 'KNOCK CNT Knock Counter', 'events', None),
    ('block_learn', 'BLM Learned Fuel Correction', '%', None),
    ('oxygen_cross_count', 'O2 CNT Cross Counter', 'counts', None),
    ('switch_voltage', 'FP Fuel Pump Switch Voltage', 'V', 'voltage'),
    ('idle_rpm', 'IDLE RPM Idle Speed Target', 'RPM', None),
    ('scaled_tps_percent', 'SCALED TPS Throttle Position', '%', None),
)


def default_config_path():
    from .configuration import default_config_path as application_config_path
    return application_config_path()


@dataclass(frozen=True)
class MQTTConfig:
    host: str
    username: str
    password: str = field(repr=False)
    port: int = 1883
    discovery_prefix: str = 'homeassistant'
    birth_topic: str = 'homeassistant/status'
    birth_payload: str = 'online'
    tls: bool = False

    def __post_init__(self):
        if not self.host or not self.username or not self.password:
            raise ValueError('MQTT host and credentials are required')
        if not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ValueError('Invalid MQTT port')
        if not self.discovery_prefix or any(c in self.discovery_prefix for c in '+#'):
            raise ValueError('Invalid discovery prefix')

    @classmethod
    def load(cls, path=None):
        # Never include the file contents or credentials in exception messages.
        try:
            path=Path(path or default_config_path())
            if path.suffix.lower()=='.toml':
                from .configuration import read_toml
                data=read_toml(path)
                if data.get('format_version')!=1: raise ValueError('Unsupported configuration version')
                return cls(**data['mqtt'])
            # Explicit legacy JSON paths remain readable for compatibility.
            return cls(**json.loads(path.read_text(encoding='utf-8-sig')))
        except FileNotFoundError:
            raise ValueError('MQTT config missing: ALDLai/config.toml in Documents') from None
        except (TypeError, ValueError, OSError, KeyError):
            raise ValueError('Invalid MQTT config: check ALDLai/config.toml in Documents') from None


def snapshot_packet(snapshot):
    legacy=snapshot.data_standard.startswith('legacy_')
    if legacy:
        from .legacy import key
        packet={key(name):round(value,4) if value is not None else None for name,value in snapshot.sensors.items()}
        for name in ('INT','BLM'):
            if key(name) in packet:packet[key(name)]=correction_percent(snapshot.sensors[name])
    else:
        packet = {key: round(getattr(snapshot, key), 4) for key, *_ in SENSORS
                  if getattr(snapshot,key) is not None}
        for name in ('integrator','block_learn'):
            if name in packet:packet[name]=round(correction_percent(getattr(snapshot,name)),4)
    packet['received_at'] = datetime.now(timezone.utc).isoformat()
    packet['flags'] = {flag_key(f.register,f.bit): int(f.set) for f in snapshot.flags}
    packet['dtc'] = {(f'{register.lower()}_{bit}_{int(label.split()[0])}' if legacy else str(int(label.split()[0]))):
                     int(bool((snapshot.register(register) if legacy else snapshot.raw_fields[register]) & (1 << bit)))
                     for register, labels in snapshot.definitions[1].items()
                     for bit, label in enumerate(labels)}
    codes = sorted(snapshot.trouble_codes, key=lambda t: t.code)
    packet['fault_codes'] = ', '.join(str(t.code) for t in codes) or 'NONE'
    packet['fault_count'] = len(codes)
    packet['fault_details'] = {str(t.code): t.label for t in codes}
    return packet


def discovery_messages(config, decoder_config=None):
    """Return stable topics/payloads for 16 readings, 24 flags, 24 DTCs, 2 summaries."""
    decoder_config=decoder_config or DecoderConfig()
    c1500=decoder_config.profile=='1227747'
    device_id='obd1and2_aldl_c1500' if c1500 else DEVICE_ID
    base='obd1and2/aldl/c1500' if c1500 else BASE
    legacy=decoder_config.data_standard.startswith('legacy_')
    if legacy:
        from .legacy import profile,key,NAMES,sensor_unit
        p=profile(decoder_config.data_standard)
        device_id='aldlai_'+decoder_config.data_standard
        base='aldlai/'+decoder_config.data_standard
    app_availability=base+'/app/availability'
    device = {'identifiers': [device_id], 'name': 'ALDLai GMC G2500',
              'manufacturer': 'GMC', 'model': '1992 G2500 5.7L TBI / WinALDL 16144288'}

    if c1500:device.update(name='ALDLai GMC C1500',model='1991 C1500 5.7L TBI / 1227747 (provisional)')
    if legacy:device.update(name='ALDLai '+p['name'],manufacturer='GM',model=p['name'])

    def item(domain, key, name, template, **extra):
        payload = {'name': name, 'unique_id': f'{device_id}_{key}',
                   'state_topic': f'{base}/state', 'value_template': template,
                   'availability': [{'topic': app_availability}, {'topic': f'{base}/availability'}],
                   'availability_mode': 'all', 'device': device, 'expire_after': 10, **extra}
        return f'{config.discovery_prefix}/{domain}/{device_id}/{key}/config', payload

    result = []
    sensors=SENSORS
    if legacy:
        sensors=tuple((key(n),NAMES.get(n,(n,''))[0],('%' if n in ('INT','BLM') else sensor_unit(decoder_config.data_standard,n)),None) for n in p['sensors'])
    for key, name, unit, device_class in sensors:
        if c1500 and key in ('switch_voltage','idle_rpm','scaled_tps_percent'):continue
        extra = {}
        if unit: extra['unit_of_measurement'] = unit
        if device_class: extra['device_class'] = device_class
        # Event counters can wrap/reset; do not mark them total_increasing.
        result.append(item('sensor', key, name, '{{ value_json.'+key+' }}', **extra))
    for flag in decode_frame(bytes(decoder_config.frame_length),decoder_config).flags:
        key = flag_key(flag.register,flag.bit)
        result.append(item('binary_sensor', key, flag.label.replace('_', ' '),
                           "{{ value_json.flags['"+key+"'] }}", payload_on='1', payload_off='0'))
    for register,labels in decoder_config.definitions[1].items():
        for bit,label in enumerate(labels):
            code = label.split()[0]
            if legacy:code=f'{register.lower()}_{bit}_{int(code)}'
            extra = {'device_class': 'problem'}
            if 'Not Used' in label: extra['enabled_by_default'] = False
            result.append(item('binary_sensor', f'dtc_{code}', 'Stored DTC '+label,
                               "{{ value_json.dtc['"+code+"'] }}",
                               payload_on='1', payload_off='0', **extra))
    result.append(item('sensor', 'fault_codes', 'Stored Fault Codes', '{{ value_json.fault_codes }}',
                       json_attributes_topic=f'{base}/state',
                       json_attributes_template='{{ {"fault_details": value_json.fault_details} | tojson }}'))
    result.append(item('sensor', 'fault_count', 'Stored Fault Count', '{{ value_json.fault_count }}'))
    result.append((f'{config.discovery_prefix}/button/{device_id}/close/config', {
        'name': 'Close Program', 'unique_id': device_id+'_close',
        'device': device, 'command_topic': base+'/command/close', 'payload_press': CLOSE_PAYLOAD,
        'availability_topic': app_availability, 'qos': 1, 'retain': False,
        'entity_category': 'config', 'message_expiry_interval': {'seconds': 10},
    }))
    result.insert(len(result)-1,(f'{config.discovery_prefix}/sensor/{device_id}/uptime/config', {
        'name':'Uptime','unique_id':device_id+'_uptime','device':device,
        'state_topic':base+'/app/state','value_template':'{{ value_json.uptime }}',
        'availability_topic':app_availability,'expire_after':15,
        'unit_of_measurement':'s','device_class':'duration','state_class':'total_increasing',
        'entity_category':'diagnostic','icon':'mdi:timer-outline','suggested_display_precision':0,
    }))
    return result


class MQTTPublisher:
    """One bounded latest-sample slot; MQTT retry/availability independent of USB."""
    def __init__(self, config, on_close=None, decoder_config=None):
        from importlib import import_module
        mqtt = import_module('paho.mqtt.client')
        if not hasattr(mqtt, 'CallbackAPIVersion'):
            raise ImportError('MQTT requires paho-mqtt 2.x; use the project environment')
        self.config = config
        self.decoder_config=decoder_config or DecoderConfig()
        c1500=self.decoder_config.profile=='1227747'
        self.device_id='obd1and2_aldl_c1500' if c1500 else DEVICE_ID
        self.base='obd1and2/aldl/c1500' if c1500 else BASE
        if self.decoder_config.data_standard.startswith('legacy_'):
            self.device_id='aldlai_'+self.decoder_config.data_standard
            self.base='aldlai/'+self.decoder_config.data_standard
        self.close_topic=self.base+'/command/close'
        self.app_availability=self.base+'/app/availability'
        self.on_close = on_close
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id=self.device_id, protocol=mqtt.MQTTv5)
        self.client.connect_timeout = 4.0
        self.client.username_pw_set(config.username, config.password)
        if config.tls: self.client.tls_set()
        self.client.will_set(self.app_availability, 'offline', qos=1, retain=True)
        self.client.max_queued_messages_set(100)
        self.client.reconnect_delay_set(1, 30)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.lock = threading.Lock()
        self.latest = None
        self.connected = threading.Event()
        self.discover = threading.Event()
        self.stop = threading.Event()
        self.done = threading.Event()
        self.error = 'MQTT connecting'
        self.sent = 0
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.client.connect_async(config.host, config.port, keepalive=15)
        self.client.loop_start()
        self.thread.start()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            self.error = 'MQTT broker rejected connection'
            return
        self.error = ''
        client.subscribe(self.config.birth_topic, qos=1)
        client.subscribe(self.close_topic, qos=1)
        client.publish(self.app_availability,'online',qos=1,retain=True)
        self.discover.set()
        self.connected.set()

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        self.connected.clear()
        if not self.stop.is_set(): self.error = 'MQTT disconnected; retrying'

    def _on_message(self, client, userdata, message):
        if (message.topic == self.close_topic and message.payload == CLOSE_PAYLOAD.encode()
                and not getattr(message, 'retain', False) and not self.stop.is_set()):
            if self.on_close is not None: self.on_close()
            return
        if message.topic == self.config.birth_topic and message.payload.decode(errors='replace') == self.config.birth_payload:
            self.discover.set()

    def submit(self, snapshot, received=None):
        with self.lock:
            self.latest = (snapshot, time.monotonic() if received is None else received)

    def _run(self):
        previous = None
        availability = None
        last_uptime=None
        try:
            while not self.stop.wait(0.1):
                if not self.connected.is_set():
                    previous = availability = None
                    last_uptime=None
                    continue
                if self.discover.is_set():
                    self.discover.clear()
                    for topic, payload in discovery_messages(self.config,self.decoder_config):
                        if self.stop.is_set() or not self.connected.is_set(): break
                        info = self.client.publish(topic, json.dumps(payload), qos=1, retain=True)
                        try:
                            info.wait_for_publish(timeout=2)
                        except RuntimeError:
                            pass
                        if not info.is_published():
                            self.discover.set()
                            break
                    previous = availability = None
                    last_uptime=None
                if self.stop.is_set():break
                if not self.connected.is_set():continue
                now=time.monotonic()
                if last_uptime is None or now-last_uptime>=UPTIME_INTERVAL:
                    info=self.client.publish(self.base+'/app/state',json.dumps({'uptime':uptime_seconds()}),qos=0,retain=False)
                    if info.rc==0:last_uptime=now
                with self.lock: latest = self.latest
                fresh = latest is not None and time.monotonic()-latest[1] < 5
                state = 'online' if fresh else 'offline'
                if fresh and latest[1] != previous:
                    info = self.client.publish(f'{self.base}/state', json.dumps(snapshot_packet(latest[0])), qos=0, retain=False)
                    if info.rc == 0:
                        previous = latest[1]
                        self.sent += 1
                if state != availability:
                    info = self.client.publish(f'{self.base}/availability', state, qos=1, retain=True)
                    if info.rc == 0: availability = state
        except Exception:
            self.error = 'MQTT publisher error; restart publisher'
        finally:
            try:
                if self.connected.is_set():
                    self.client.publish(f'{self.base}/availability', 'offline', qos=1, retain=True).wait_for_publish(timeout=2)
                    self.client.publish(self.app_availability, 'offline', qos=1, retain=True).wait_for_publish(timeout=2)
            except Exception:
                pass
            self.client.disconnect()
            self.client.loop_stop()
            self.done.set()

    def request_close(self):
        self.stop.set()

    def status(self):
        return self.error or f'MQTT: {self.sent} sent'
