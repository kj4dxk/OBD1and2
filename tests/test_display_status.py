import unittest
from g2500_aldl import decode_frame
from van_display import FLAG_ROWS, flag_relevance


class ApplicabilityTests(unittest.TestCase):
    def test_readable_label_case_preserves_acronyms_units_and_bits(self):
        from g2500_aldl.display_labels import short_label,full_label
        self.assertEqual(short_label('SPEED'),'Speed')
        self.assertEqual(short_label('Knock counter'),'Knock Counter')
        self.assertEqual(short_label('KNOCK_CNT'),'Knock Counter')
        self.assertEqual(short_label('rich / lean counter'),'Rich / Lean Counter')
        for acronym in ('RPM','MPH','TPS','MAP','IAC','BLM','PROMID','EGRDC'):
            self.assertEqual(short_label(acronym),acronym)
        self.assertEqual(full_label('closed-loop oxygen feedback active'),'Closed-Loop Oxygen Feedback Active')
        self.assertEqual(full_label('Reference pulse occurred (6.25 ms check)'),'Reference Pulse Occurred (6.25 ms Check)')
        self.assertEqual(full_label('Vss Pulse Occured'),'VSS Pulse Occurred')
        self.assertEqual(full_label('AIR switch solenoid engaged'),'AIR Switch Solenoid Engaged')

    def test_register_bit_names_keep_descriptions_separate(self):
        from types import SimpleNamespace
        from van_display import VanDisplay
        from g2500_aldl.decoder import DecoderConfig
        for standard in ('a179','a058',*(f'legacy_{i}' for i in range(14))):
            ui=VanDisplay.__new__(VanDisplay);ui.settings=SimpleNamespace(decoder=DecoderConfig(data_standard=standard))
            flags=[r for r in ui.rows() if r[0]=='flag']
            for row in flags:
                self.assertEqual(row[1],f'{row[4].split(" (")[0]} b{row[5]}')
                self.assertTrue(row[2])
            labels={r[4:6]:r for r in flags}
            if ('MW2',2) in labels:self.assertEqual(labels['MW2',2][1],'MW2 b2')
            if ('MWAF1',6) in labels:self.assertEqual(labels['MWAF1',6][1],'MWAF1 b6')

    def flags(self, raw):
        return {(r,b):v for (r,b,*_),v in zip(FLAG_ROWS,flag_relevance(decode_frame(raw)))}

    def test_idle_only_conditions_follow_each_sample(self):
        raw=bytearray(23);raw[7]=30;raw[0]=128
        idle=self.flags(raw)
        raw[0]=0
        driving=self.flags(raw)
        for key in [('MW2',1)]:
            self.assertTrue(idle[key]);self.assertFalse(driving[key])
        self.assertTrue(idle[('MWAF1',5)])
        self.assertTrue(driving[('MWAF1',5)])
        self.assertTrue(driving[('MWAF1',7)])
        self.assertTrue(driving[('MWAF1',6)])

    def test_b5_values_visible_without_idle_and_when_stopped(self):
        from van_display import display_values,SENSORS
        from g2500_aldl.decoder import DecoderConfig
        flag_index=next(i for i,row in enumerate(FLAG_ROWS) if row[:2]==('MWAF1',5))
        for rpm_byte in (0,40):
            for bit_value in (0,32):
                raw=bytearray(23);raw[7]=rpm_byte;raw[14]=bit_value
                sample=decode_frame(raw,DecoderConfig(data_standard='a179'))
                self.assertTrue(flag_relevance(sample)[flag_index])
                self.assertEqual(display_values(sample)[len(SENSORS)+flag_index],bool(bit_value))

    def test_unexpected_assertions_stay_visible(self):
        raw=bytearray(23);raw[7]=30;raw[16]=144
        self.assertFalse(self.flags(raw)[('MCU2IO',3)])
        self.assertTrue(self.flags(raw)[('MCU2IO',2)])
        raw[16]|=12
        self.assertTrue(self.flags(raw)[('MCU2IO',3)])
        self.assertTrue(self.flags(raw)[('MCU2IO',2)])
        self.assertTrue(self.flags(raw)[('MWAF1',2)])

    def test_engine_off_rich_is_gray_but_fault_related_bits_remain(self):
        flags=self.flags(bytes(23))
        self.assertFalse(flags[('MWAF1',6)])
        self.assertTrue(flags[('MWAF1',2)])
        self.assertTrue(flags[('MW2',4)])


class ReferenceAverageTests(unittest.TestCase):
    def test_percentage_uses_sample_count_and_sixty_second_cutoff(self):
        from van_display import ReferencePulseAverage
        average=ReferencePulseAverage()
        self.assertEqual(average.add(0, True),100)
        self.assertEqual(average.add(1, False),50)
        self.assertAlmostEqual(average.add(60, True),200/3)
        self.assertAlmostEqual(average.add(60.1, False),100/3)
        self.assertEqual(average.add(125,True),100)

    def test_all_67_set_samples_are_100_percent(self):
        from van_display import ReferencePulseAverage
        average=ReferencePulseAverage()
        for i in range(67): result=average.add(i*.5,True)
        self.assertEqual(result,100)
