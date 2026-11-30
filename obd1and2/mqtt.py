"""Optional Home Assistant discovery, isolated from ALDLai's topics/config."""
import json
import queue
import re
import threading
from pathlib import Path
from g2500_aldl.mqtt import MQTTConfig


class Publisher:
    def __init__(self,path,vehicle,on_close):
        self.status='MQTT disabled';self.client=None;self.thread=None;self.stop=threading.Event()
        self.queue=queue.Queue(maxsize=1000);self.known={};self.vehicle=vehicle
        self.base='obd1and2/'+re.sub(r'[^a-z0-9]+','_',vehicle.lower()).strip('_')
        self.on_close=on_close
        if not Path(path).exists():return
        try:
            self.config=MQTTConfig.load(path)
            import paho.mqtt.client as mqtt
            self.client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            self.client.username_pw_set(self.config.username,self.config.password)
            if self.config.tls:self.client.tls_set()
            self.client.will_set(self.base+'/availability','offline',qos=1,retain=True)
            self.client.on_connect=self.connected;self.client.on_message=self.message
            self.client.on_disconnect=lambda *args:setattr(self,'status','MQTT disconnected; reconnecting')
            self.client.reconnect_delay_set(1,30)
            self.client.connect_async(self.config.host,self.config.port,60);self.client.loop_start()
            self.status='MQTT connecting'
            self.thread=threading.Thread(target=self.run,daemon=True,name='OBD2 MQTT');self.thread.start()
        except Exception:self.status='MQTT configuration/initialization failed'

    def connected(self,client,userdata,flags,reason,properties):
        if reason!=0:self.status='MQTT authentication/connection rejected';return
        self.status='MQTT connected';client.publish(self.base+'/availability','online',qos=1,retain=True)
        client.subscribe('obd1and2/command/close',qos=1);client.subscribe(self.config.birth_topic)
        for record in list(self.known.values()):self.discovery(record)

    def message(self,client,userdata,message):
        if message.topic=='obd1and2/command/close' and message.payload==b'PRESS' and not message.retain:self.on_close()
        elif message.topic==self.config.birth_topic and message.payload.decode(errors='replace')==self.config.birth_payload:
            for record in list(self.known.values()):self.discovery(record)

    def submit(self,record):
        if self.client is None or record['type']!='pid':return
        try:self.queue.put_nowait(record)
        except queue.Full:self.status='MQTT backlog; log capture continues independently'

    def discovery(self,record):
        key=f'{record["ecu"]}_{record["pid"]:02x}'.lower();device=self.base.replace('/','_')+'_'+record['ecu'].lower()
        config=dict(name=record['name'],unique_id=device+'_'+key,
            state_topic=self.base+'/'+key+'/state',value_template='{{ value_json.value }}',
            json_attributes_topic=self.base+'/'+key+'/state',availability_topic=self.base+'/availability',
            device=dict(identifiers=[device],name='OBD1and2 '+self.vehicle+' ECU '+record['ecu'],manufacturer='OBD1and2',model='Generic OBD-II'))
        if record.get('unit') and isinstance(record['value'],(int,float)):config['unit_of_measurement']=record['unit']
        self.client.publish(self.config.discovery_prefix+'/sensor/'+device+'/'+key+'/config',json.dumps(config),qos=1,retain=True)

    def run(self):
        while not self.stop.is_set():
            try:record=self.queue.get(timeout=.25)
            except queue.Empty:continue
            key=f'{record["ecu"]}_{record["pid"]:02x}'.lower()
            if key not in self.known:self.known[key]=record;self.discovery(record)
            value=record['value']
            payload=dict(value=json.dumps(value) if isinstance(value,dict) else value,time=record['time'],raw_hex=record['raw_hex'])
            self.client.publish(self.base+'/'+key+'/state',json.dumps(payload),qos=0,retain=False)

    def close(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=2)
        if self.client:
            self.client.publish(self.base+'/availability','offline',qos=1,retain=True)
            self.client.disconnect();self.client.loop_stop()
