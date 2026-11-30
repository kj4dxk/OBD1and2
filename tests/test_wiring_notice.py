import unittest
from g2500_aldl.vehicle_catalog import APPLICATIONS
from g2500_aldl.wiring import connection_notice


class WiringNoticeTests(unittest.TestCase):
    def test_carburetor_requires_resistor_on_request_not_data(self):
        a=next(a for a in APPLICATIONS if a.year=='1985' and 'LG4' in a.description)
        text=connection_notice(a)
        self.assertIn('ALDL D → adapter RX',text)
        self.assertIn('REQUIRED between ALDL B',text)
        self.assertIn('and A (ground)',text)

    def test_van_normal_stream_and_actual_sampling_setting(self):
        a=next(a for a in APPLICATIONS if a.standard=='a179')
        text=connection_notice(a,2400)
        self.assertIn('ALDL E → adapter RX',text)
        self.assertIn('NOT required',text)
        self.assertIn('ECU data: 160 baud',text)
        self.assertIn('setting: 2400 baud',text)
        self.assertIn('multiple-bit sampling',text)

    def test_ambiguous_family_does_not_invent_resistor_rule(self):
        a=next(a for a in APPLICATIONS if a.year=='Manual' and a.standard=='legacy_0')
        self.assertIn('NOT VERIFIED',connection_notice(a))

    def test_every_choice_has_receive_pin_and_rates(self):
        for a in APPLICATIONS:
            text=connection_notice(a)
            self.assertIn('NOT VERIFIED' if a.standard=='legacy_4' else 'ALDL A → adapter ground',text)
            self.assertIn('4800 baud',text)
            self.assertIn('160 baud',text)
