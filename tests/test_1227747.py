import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from g2500_aldl import DecoderConfig, decode_frame, UARTFrameDecoder
from g2500_aldl.logging_io import WinALDLLogger
from g2500_aldl.logs import read_winaldl_log, validate_winaldl_log
from g2500_aldl.mqtt import MQTTConfig, discovery_messages, snapshot_packet
from g2500_aldl.configuration import AppConfig
from van_display import VanDisplay, display_values, flag_relevance, FLAG_ROWS

class C1500DecoderTests(unittest.TestCase):
    def test_original_x86_numeric_oracle(self):
        fixture=Path(__file__).parent/'fixtures/1227747-binary-oracle.json'
        vectors=json.loads(fixture.read_text())['vectors']
        self.assertEqual(len(vectors),1895)
        for case in vectors:
            snapshot=decode_frame(bytes.fromhex(case['hex']),DecoderConfig(data_standard='winaldl1227747'))
            for key,value in case['expected'].items():
                if key=='closed_loop_mask':self.assertEqual(snapshot.closed_loop,bool(value))
                else:self.assertAlmostEqual(getattr(snapshot,key),value,delta=0.0002,msg=f"{case['hex']} {key}")

    def test_published_conversions_and_missing_values(self):
        raw=bytearray(20);raw[1:3]=bytes([0x12,0x34]);raw[4]=255
        raw[5]=50;raw[6]=100;raw[7]=30;raw[8]=100;raw[10]=200;raw[15]=135
        s=decode_frame(raw,DecoderConfig(data_standard='a058'))
        self.assertEqual(s.prom_id,0x1234);self.assertEqual(s.coolant_c,-40)
        self.assertAlmostEqual(s.map_voltage,1.96,places=6)
        self.assertAlmostEqual(s.oxygen_voltage,.868,places=6)
        self.assertEqual(s.rpm,750);self.assertEqual(len(s.raw_fields),20)
        self.assertIsNone(s.switch_voltage);self.assertIsNone(s.idle_rpm)
        self.assertIsNone(s.scaled_tps_percent)
        self.assertEqual(s.to_dict()['profile'],'1227747')
        raw[4]=253
        self.assertEqual(decode_frame(raw,DecoderConfig(data_standard='a058')).coolant_c,-35)
        self.assertEqual(decode_frame(bytes(23),DecoderConfig(data_standard='a179')).profile,'16144288')

    def test_flag_and_dtc_disagreements_stay_separate(self):
        cfg=DecoderConfig(data_standard='a058')
        for bit,published,legacy in [(0,55,52),(1,54,53),(2,53,54),(3,52,55)]:
            raw=bytearray(20);raw[13]=1<<bit
            self.assertEqual(decode_frame(raw,cfg).trouble_codes[0].code,published)
            self.assertEqual(decode_frame(raw,DecoderConfig(data_standard='winaldl1227747')).trouble_codes[0].code,legacy)
        s=decode_frame(bytes(20),cfg)
        labels={(f.register,f.bit):f.label for f in s.flags}
        self.assertIn('second power enrichment',labels['MW2',1])
        self.assertIn('disabled',labels['MCU2IO',2])
        self.assertIn('Old high-gear',labels['MWAF1',5])
        self.assertFalse(flag_relevance(s)[next(i for i,r in enumerate(FLAG_ROWS) if r[:2]==('MWAF1',0))])

    def test_frame_lengths_and_chunked_transport(self):
        def encode(payload):
            bits=[1]*12
            for b in payload:bits += [0]+[(b>>i)&1 for i in range(7,-1,-1)]
            return bytes(0 if bit else 16 for bit in bits)
        raw=bytes(range(20));wire=encode(raw)+bytes(12)
        d=UARTFrameDecoder(frame_length=20);events=[]
        for b in wire:events.extend(d.feed(bytes([b])))
        self.assertEqual(len(events),1);self.assertTrue(events[0].valid)
        self.assertEqual(events[0].payload,raw)
        self.assertFalse(UARTFrameDecoder().feed(wire)[0].valid)
        with self.assertRaises(ValueError):decode_frame(raw)
        with self.assertRaises(ValueError):decode_frame(bytes(23),DecoderConfig(data_standard='a058'))

    def test_logging_metadata_round_trip(self):
        for standard in ('a058','winaldl1227747'):
            cfg=DecoderConfig(data_standard=standard)
            raw=bytearray(range(20));raw[13]=1
            s=decode_frame(raw,cfg)
            with TemporaryDirectory() as directory:
                logger=WinALDLLogger(directory=directory,decoder_config=cfg)
                self.assertTrue(logger.submit(s));self.assertTrue(logger.close())
                path=Path(logger.status()['path']);rows=list(read_winaldl_log(path))
                self.assertEqual(len(rows),1);self.assertEqual(rows[0].snapshot,s)
                self.assertNotIn('RAW:SWITCH_VOLTAGE',rows[0].columns)
                self.assertEqual(rows[0].columns['SENSOR:Idle RPM'],'')
                self.assertEqual(validate_winaldl_log(path).mismatch_counts['us'],0)

    def test_dashboard_and_mqtt_use_profile(self):
        cfg=DecoderConfig(data_standard='a058');s=decode_frame(bytes(20),cfg)
        ui=VanDisplay.__new__(VanDisplay);ui.settings=SimpleNamespace(decoder=cfg)
        rows=ui.rows();names=[r[1] for r in rows]
        self.assertEqual([r[3] for r in rows if r[0]=='data'],list(range(13)))
        self.assertTrue(any('Air-Conditioning Disabled' in str(r) for r in rows))
        self.assertFalse(any('Governor Overspeed' in str(r) for r in rows))
        self.assertEqual(len(display_values(s)),41)
        packet=snapshot_packet(s)
        self.assertNotIn('idle_rpm',packet);self.assertNotIn('switch_voltage',packet)
        mqtt=MQTTConfig('localhost','user','password')
        messages=discovery_messages(mqtt,cfg)
        self.assertEqual(len(messages),65)
        self.assertTrue(all('obd1and2_aldl_c1500' in topic for topic,_ in messages))
        self.assertTrue(all(p.get('state_topic','obd1and2/aldl/c1500').startswith('obd1and2/aldl/c1500') for _,p in messages))
        self.assertEqual(messages[-1][1]['command_topic'],'obd1and2/aldl/c1500/command/close')
        self.assertTrue(all('obd1and2_aldl_g2500' in topic for topic,_ in discovery_messages(mqtt)))

    def test_cli_explicit_profile(self):
        import subprocess,sys
        result=subprocess.run([sys.executable,'-m','g2500_aldl','decode',bytes(20).hex(),'--standard','a058'],text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['profile'],'1227747')
