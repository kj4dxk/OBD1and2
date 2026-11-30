import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from g2500_aldl import decode_frame
from g2500_aldl.mqtt import MQTTConfig, MQTTPublisher, discovery_messages, snapshot_packet, BASE, CLOSE_TOPIC, APP_AVAILABILITY


class Info:
    rc = 0
    def wait_for_publish(self, timeout=None): pass
    def is_published(self): return True


class Client:
    def __init__(self, *args, **kwargs): self.messages = []
    def username_pw_set(self, *args): pass
    def will_set(self, *args, **kwargs): self.will = (args, kwargs)
    def max_queued_messages_set(self, n): pass
    def reconnect_delay_set(self, *args): pass
    def connect_async(self, *args, **kwargs): pass
    def loop_start(self): pass
    def loop_stop(self): pass
    def disconnect(self): pass
    def subscribe(self, *args, **kwargs): pass
    def publish(self, topic, payload, **kwargs):
        self.messages.append((topic, payload, kwargs))
        return Info()


class MQTTTests(unittest.TestCase):
    def config(self): return MQTTConfig('pdeffenb.homeip.net', 'test-user', 'secret')

    def test_uptime_heartbeat_without_ecm_and_after_mqtt_reconnect(self):
        module=SimpleNamespace(Client=Client,CallbackAPIVersion=SimpleNamespace(VERSION2=2),MQTTv5=5)
        clock=[123]
        def wait_uptime(value):
            deadline=time.monotonic()+3
            while time.monotonic()<deadline:
                if any(t==BASE+'/app/state' and json.loads(p)['uptime']==value for t,p,_ in client.messages):return
                time.sleep(.01)
            self.fail('Missing independent app uptime heartbeat')
        with patch.dict('sys.modules',{'paho.mqtt.client':module}),patch('g2500_aldl.mqtt.UPTIME_INTERVAL',.05),patch('g2500_aldl.mqtt.uptime_seconds',side_effect=lambda:clock[0]):
            publisher=MQTTPublisher(self.config());client=publisher.client
            try:
                publisher._on_connect(client,None,None,SimpleNamespace(is_failure=False),None)
                wait_uptime(123)
                self.assertIsNone(publisher.latest)
                self.assertTrue(any(t==BASE+'/availability' and p=='offline' for t,p,_ in client.messages))
                clock[0]=128;wait_uptime(128)
                publisher._on_disconnect(client,None,None,None,None)
                clock[0]=200
                publisher._on_connect(client,None,None,SimpleNamespace(is_failure=False),None)
                wait_uptime(200)
                self.assertTrue(all(not options['retain'] for t,p,options in client.messages if t==BASE+'/app/state'))
            finally:publisher.request_close();self.assertTrue(publisher.done.wait(3))

    def test_credentials_load_and_not_in_repr_or_payloads(self):
        config = self.config()
        self.assertNotIn('secret', repr(config))
        self.assertNotIn('test-user', json.dumps(discovery_messages(config)))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'mqtt.json'
            path.write_text(json.dumps(dict(host=config.host, username=config.username, password=config.password)))
            loaded = MQTTConfig.load(path)
            self.assertEqual(loaded.host, 'pdeffenb.homeip.net')
            self.assertEqual(loaded.port, 1883)
            path.write_text('{"password":"secret", broken')
            with self.assertRaisesRegex(ValueError, '^Invalid MQTT config:'):
                MQTTConfig.load(path)

    def test_discovery_matches_all_packet_fields_and_stable_unique_ids(self):
        configs = discovery_messages(self.config())
        self.assertEqual(len(configs), 68)
        self.assertEqual(len({p['unique_id'] for _, p in configs}), 68)
        self.assertEqual(len({t for t, _ in configs}), 68)
        packet = snapshot_packet(decode_frame(bytes(23)))
        self.assertEqual(len(packet['flags']), 24)
        self.assertEqual(len(packet['dtc']), 24)
        self.assertEqual(packet['fault_codes'], 'NONE')
        for topic, p in configs:
            self.assertTrue(topic.startswith('homeassistant/'))
            if '/button/' in topic:
                self.assertEqual(p['command_topic'], CLOSE_TOPIC)
                self.assertFalse(p['retain'])
                self.assertEqual(p['availability_topic'], APP_AVAILABILITY)
            elif p['name']=='Uptime':
                self.assertEqual(p['availability_topic'],APP_AVAILABILITY)
                self.assertEqual(p['state_topic'],BASE+'/app/state')
                self.assertEqual(p['device_class'],'duration')
            else:
                self.assertEqual(p['availability_mode'], 'all')
                self.assertEqual(p['expire_after'], 10)
                self.assertNotIn('command_topic', p)

    def test_faults_use_raw_bit_order_and_do_not_claim_active_status(self):
        raw = bytearray(23)
        raw[12] = 41
        packet = snapshot_packet(decode_frame(raw))
        self.assertEqual(packet['fault_codes'], '32, 34, 42')
        self.assertEqual(packet['fault_count'], 3)
        self.assertEqual({k for k, v in packet['dtc'].items() if v}, {'32', '34', '42'})
        self.assertEqual(set(packet['fault_details']), {'32', '34', '42'})

    def test_each_flag_survives_publication(self):
        for register, offset in [('MW2', 0), ('MWAF1', 14), ('MCU2IO', 16)]:
            for bit in range(8):
                raw = bytearray(23)
                raw[offset] = 1 << bit
                values = snapshot_packet(decode_frame(raw))['flags']
                self.assertEqual([k for k, v in values.items() if v], [f'{register.lower()}_{bit}'])

    def test_live_reconnect_stale_and_clean_shutdown(self):
        module = SimpleNamespace(Client=Client, CallbackAPIVersion=SimpleNamespace(VERSION2=2), MQTTv5=5)
        def wait_for(predicate):
            deadline = time.monotonic()+3
            while time.monotonic() < deadline:
                if predicate(): return
                time.sleep(.02)
            self.fail('publisher did not produce expected message')
        with patch.dict('sys.modules', {'paho.mqtt.client': module}):
            publisher = MQTTPublisher(self.config())
        try:
            client = publisher.client
            publisher.submit(decode_frame(bytes(23)))
            self.assertEqual(client.messages, [])  # No network connection, no backlog.
            publisher._on_connect(client, None, None, SimpleNamespace(is_failure=False), None)
            wait_for(lambda: any(t == BASE+'/availability' and p == 'online' for t, p, _ in client.messages))
            self.assertEqual(sum(t.endswith('/config') for t, _, _ in client.messages), 68)
            self.assertTrue(all(k['retain'] for t, _, k in client.messages if t.endswith('/config')))
            states = [json.loads(p) for t, p, _ in client.messages if t == BASE+'/state']
            self.assertEqual(states[-1]['rpm'], 0)
            publisher._on_message(client, None, SimpleNamespace(topic='homeassistant/status', payload=b'online'))
            wait_for(lambda: sum(t.endswith('/config') for t, _, _ in client.messages) == 136)
            publisher.submit(decode_frame(bytes(23)), time.monotonic()-6)
            wait_for(lambda: client.messages[-1][1] == 'offline')
        finally:
            publisher.request_close()
            self.assertTrue(publisher.done.wait(3))
            self.assertEqual(client.messages[-1][0:2], (APP_AVAILABILITY, 'offline'))

    def test_close_only_accepts_exact_nonretained_button_press(self):
        publisher = MQTTPublisher.__new__(MQTTPublisher)
        publisher.close_topic = CLOSE_TOPIC
        import threading
        publisher.stop = threading.Event()
        calls = []
        publisher.on_close = lambda: calls.append('close')
        publisher.config = self.config()
        publisher.discover = threading.Event()
        for payload, retain in [(b'close', False), (b'PRESS', True), (b'', False)]:
            publisher._on_message(None, None, SimpleNamespace(topic=CLOSE_TOPIC,payload=payload,retain=retain))
        self.assertEqual(calls, [])
        publisher._on_message(None, None, SimpleNamespace(topic=CLOSE_TOPIC,payload=b'PRESS',retain=False))
        self.assertEqual(calls, ['close'])
        publisher.stop.set()
        publisher._on_message(None, None, SimpleNamespace(topic=CLOSE_TOPIC,payload=b'PRESS',retain=False))
        self.assertEqual(calls, ['close'])
