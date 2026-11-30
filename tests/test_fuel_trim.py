import unittest
from g2500_aldl.fuel_trim import correction_percent,correction_text
from g2500_aldl.decoder import DecoderConfig,decode_frame
from g2500_aldl.gauges import readings
from g2500_aldl.mqtt import snapshot_packet,discovery_messages,MQTTConfig
from g2500_aldl.nominals import sensor_references
from g2500_aldl.logging_io import format_log_row
from van_display import display_values,SENSORS


class FuelTrimTests(unittest.TestCase):
    def test_conversion_is_centered_at_128_not_255(self):
        for counts,expected in ((0,-100),(105,-17.96875),(112,-12.5),(128,0),(140,9.375),(255,99.21875)):
            self.assertEqual(correction_percent(counts),expected)
        self.assertEqual(correction_text(128),'0.0 %')
        self.assertEqual(correction_text(112),'-12.5 %')
        self.assertIsNone(correction_percent(None))

    def test_all_profiles_display_gauges_mqtt_and_nominals(self):
        for standard in ('a179','a058',*(f'legacy_{i}' for i in range(14))):
            cfg=DecoderConfig(data_standard=standard)
            s=decode_frame(bytes([112])*cfg.frame_length,cfg)
            values=display_values(s,True)
            names=list(s.sensors) if standard.startswith('legacy_') else [row[0] for row in SENSORS]
            packet=snapshot_packet(s)
            refs=sensor_references(cfg,{})
            discovery=[p for _,p in discovery_messages(MQTTConfig('localhost','test','test'),cfg)]
            for name,attribute in (('INT','integrator'),('BLM','block_learn')):
                if name not in names:continue
                raw=s.sensors[name] if standard.startswith('legacy_') else getattr(s,attribute)
                self.assertEqual(values[names.index(name)],correction_text(raw))
                self.assertEqual(readings(s)[name],correction_percent(raw))
                key=name.lower() if standard.startswith('legacy_') else attribute
                self.assertAlmostEqual(packet[key],correction_percent(raw),places=4)
                self.assertEqual(refs[name],'0 %')
                self.assertTrue(any(p.get('unit_of_measurement')=='%' and p.get('value_template')=='{{ value_json.'+key+' }}' for p in discovery))
            # Display conversion must never mutate native count data or raw logs.
            self.assertEqual(s.raw,bytes([112])*cfg.frame_length)
            self.assertIn(b'112',format_log_row(s,0))

    def test_event_counters_remain_counts(self):
        raw=bytearray(23);raw[17]=25;raw[19]=40
        s=decode_frame(raw,DecoderConfig(data_standard='a179'))
        packet=snapshot_packet(s)
        self.assertEqual(packet['knock_count'],25)
        self.assertEqual(packet['oxygen_cross_count'],40)
        units={p.get('unique_id'):p.get('unit_of_measurement') for _,p in discovery_messages(MQTTConfig('localhost','test','test'))}
        self.assertEqual(units['obd1and2_aldl_g2500_knock_count'],'events')
        self.assertEqual(units['obd1and2_aldl_g2500_oxygen_cross_count'],'counts')
