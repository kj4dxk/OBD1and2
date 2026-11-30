import json
import queue
import tempfile
import threading
import time
import unittest
from pathlib import Path
from obd1and2.pids import decode_pid,decode_dtcs,supported_pids
from obd1and2.protocol import PromptTransport,parse_messages,AdapterError,OBDLink,Cancelled
from obd1and2.session import CaptureLog,newest_recording,save_config,load_config,OBD2Session
from g2500_aldl.connections import Port


class FakeSerial:
    instances=[]
    def __init__(self,**kwargs):
        self.kwargs=kwargs;self.buffer=bytearray();self.commands=[];self.closed=False
        self.instances.append(self)
    def open(self):pass
    def reset_input_buffer(self):self.buffer.clear()
    @property
    def in_waiting(self):return len(self.buffer)
    def read(self,n):
        # Deliberately fragment both content and prompt boundaries.
        n=min(n,3);result=bytes(self.buffer[:n]);del self.buffer[:n]
        if not result:time.sleep(.001)
        return result
    def write(self,data):
        command=data.decode().strip();self.commands.append(command)
        responses={'ATI':'ELM327 v1.3a','STI':'STN1100 v3.3.0','STDI':'OBDLink r2.7','STSN':'DEMO',
                   'ATRV':'12.6V','ATDPN':'A6','0100':'7E8 06 41 00 08 18 00 00',
                   '0105':'7E8 03 41 05 7B','010C':'7E8 04 41 0C 17 70',
                   '010D':'7E8 03 41 0D 32','03':'7E8 06 43 02 01 00 C1 23',
                   '07':'7E8 02 47 00','0A':'7E8 02 4A 00','0902':'NO DATA'}
        response=responses.get(command,'OK' if command.startswith('AT') else 'NO DATA')
        self.buffer.extend((response+'\r>').encode())
        return len(data)
    def close(self):self.closed=True


class OBD2ParsingTests(unittest.TestCase):
    def test_pid_formulas(self):
        self.assertEqual(decode_pid(12,bytes.fromhex('1A F8')),1726)
        self.assertEqual(decode_pid(5,bytes([123])),83)
        self.assertEqual(decode_pid(6,bytes([128])),0)
        self.assertEqual(decode_pid(6,bytes([160])),25)
        self.assertEqual(decode_pid(7,bytes([96])),-25)
        self.assertEqual(decode_pid(0x42,bytes.fromhex('36 B0')),14)
        self.assertAlmostEqual(decode_pid(0x10,bytes.fromhex('01 F4')),5)
        self.assertAlmostEqual(decode_pid(0x24,bytes.fromhex('80 00 20 00'))['equivalence_ratio'],1)
        self.assertIn('raw_hex',decode_pid(0xA1,b'\x12\x34'))
        with self.assertRaises(ValueError):decode_pid(12,b'\x00')

    def test_readiness_distinguishes_unsupported_from_incomplete(self):
        result=decode_pid(1,bytes([0x82,0x17,0x21,0x01]))
        self.assertTrue(result['mil']);self.assertEqual(result['stored_dtc_count'],2)
        self.assertFalse(result['misfire_ready']);self.assertTrue(result['fuel_system_ready'])
        self.assertFalse(result['catalyst_ready']);self.assertTrue(result['oxygen_sensor_ready'])
        self.assertIsNone(result['heated_catalyst_ready'])

    def test_bitmap_and_dtcs(self):
        self.assertEqual(supported_pids(0,bytes.fromhex('80 00 00 01')),{1,32})
        self.assertEqual(supported_pids(32,bytes.fromhex('80 00 00 00')),{33})
        self.assertEqual(decode_dtcs(bytes.fromhex('01 00 C1 23 00 00')),['P0100','U0123'])
        with self.assertRaises(ValueError):decode_dtcs(b'\x01')

    def test_headers_and_separate_ecus(self):
        messages=parse_messages('SEARCHING...\r7E8 04 41 0C 17 70 00 00 00\r7E9 04 41 0C 0F A0\r>')
        self.assertEqual([(m.ecu,m.payload) for m in messages],
                         [('7E8',bytes.fromhex('410C1770')),('7E9',bytes.fromhex('410C0FA0'))])
        self.assertEqual(parse_messages('18DAF110 4 04 41 0C 17 70')[0].ecu,'18DAF110')
        self.assertEqual(parse_messages('18 DA F1 10 04 41 0C 17 70')[0].payload,bytes.fromhex('410C1770'))
        self.assertEqual(parse_messages('48 6B 10 41 05 7B AA')[0].payload,bytes.fromhex('41057B'))
        self.assertEqual(parse_messages('41 05 7B')[0].ecu,'ECU')
        self.assertEqual(parse_messages('NO DATA'),[])

    def test_multiframe_sequence_and_truncation(self):
        raw='7E8 10 0A 49 02 01 41 42 43\r7E9 03 41 05 70\r7E8 21 44 45 46 47 00 00 00'
        messages=parse_messages(raw)
        self.assertEqual(messages[-1].payload,bytes.fromhex('49020141424344454647'))
        for raw in ('7E8 10 0A 49 02 01 41 42 43',
                    '7E8 10 0A 49 02 01 41 42 43\r7E8 22 44 45 46 47',
                    '7E8 06 41 0C 17', 'CAN ERROR'):
            with self.assertRaises(AdapterError):parse_messages(raw)

    def test_prompt_fragmentation_and_read_only_services(self):
        port=FakeSerial();adapter=OBDLink(PromptTransport(port))
        self.assertIn('STN1100',adapter.initialize()['STI'])
        self.assertEqual(adapter.request(1,12)[1][0].payload,bytes.fromhex('1770'))
        with self.assertRaises(ValueError):adapter.request(4)
        with self.assertRaises(ValueError):adapter.request(0x2E)
        stop=threading.Event();stop.set()
        with self.assertRaises(Cancelled):PromptTransport(port,stop).command('ATI')

    def test_prompt_timeout_reopens_instead_of_reusing_partial_data(self):
        port=FakeSerial();port.write=lambda data:None
        with self.assertRaises(AdapterError):PromptTransport(port,timeout=.01).command('ATI')


class OBD2SessionTests(unittest.TestCase):
    def test_replay_tolerates_truncated_tail_and_empty_newest_file(self):
        with tempfile.TemporaryDirectory() as folder:
            record=dict(type='pid',time='test',ecu='7E8',pid=12,value=1500,name='RPM',acronym='RPM')
            log=CaptureLog(folder);self.assertTrue(log.write(record));path=log.path;log.close()
            with path.open('a') as stream:stream.write('{broken')
            (Path(folder)/'OBD2_99999999_000000_LOG.jsonl').write_text('')
            selected,values=newest_recording(folder)
            self.assertEqual(selected,path);self.assertEqual(values[('7E8',12)]['value'],1500)

    def test_configuration_atomic_save(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'settings.toml'
            config=dict(mode='obd2',vehicle='2015 Toyota RAV4',baudrate=115200,com_port='COM99')
            save_config(config,path);self.assertEqual(load_config(path),config)

    def test_selected_port_session_poll_capture_and_graceful_stop(self):
        with tempfile.TemporaryDirectory() as folder:
            stop=threading.Event();events=queue.Queue()
            settings=dict(com_port='COM99',com_serial='DEMO',com_vid=1027,com_pid=24577,baudrate=115200)
            session=OBD2Session(settings,stop,events,serial_factory=FakeSerial,
                ports_factory=lambda:[Port('COM99','OBDLink','DEMO',1027,24577)],log_directory=folder)
            worker=threading.Thread(target=session.run);worker.start();records=[]
            deadline=time.monotonic()+3
            try:
                while time.monotonic()<deadline:
                    item=events.get(timeout=1);records.append(item)
                    if item['type']=='pid' and item['pid']==12:break
            finally:stop.set();worker.join(timeout=2)
            self.assertFalse(worker.is_alive())
            self.assertTrue(FakeSerial.instances[-1].closed)
            self.assertTrue(any(r['type']=='pid' and r['value']==1500 for r in records))
            self.assertTrue(any(r['type']=='dtc' and r['codes']==['P0100','U0123'] for r in records))
            self.assertNotIn('04',FakeSerial.instances[-1].commands)
            saved=[json.loads(line) for line in session.log.path.read_text().splitlines()]
            self.assertTrue(any(r['type']=='exchange' and r['command']=='010C' for r in saved))
            self.assertTrue(any(r['type']=='pid' for r in saved))

    def test_missing_selected_adapter_never_opens_another_port(self):
        with tempfile.TemporaryDirectory() as folder:
            stop=threading.Event();events=queue.Queue();opened=[]
            def ports():stop.set();return [Port('COM5','Other')]
            session=OBD2Session(dict(com_port='COM99'),stop,events,
                serial_factory=lambda **kwargs:opened.append(kwargs),ports_factory=ports,log_directory=folder)
            session.run();self.assertFalse(opened)
