import unittest
from g2500_aldl.temperature_color import temperature_color


class TemperatureColorTests(unittest.TestCase):
    def test_vehicle_range_and_smooth_transitions(self):
        reference = '196-222 °F'
        for value, expected in ((100,'#0080ff'),(196,'#39ff14'),
                                (212,'#39ff14'),(222,'#ffff00'),
                                (232,'#ff9900'),(247,'#ff0000')):
            self.assertEqual(temperature_color(value,reference),expected)
        def rgb(value):
            color=temperature_color(value,reference)
            return tuple(int(color[i:i+2],16) for i in (1,3,5))
        for boundary in (196,212,222,232,247):
            self.assertLessEqual(max(abs(a-b) for a,b in zip(rgb(boundary-.01),rgb(boundary+.01))),1)
        self.assertEqual(temperature_color(211,'185-221 °F'),'#39ff14')
        self.assertEqual(temperature_color(221,'185-221 °F'),'#ffff00')

    def test_unknown_reference_does_not_invent_limits(self):
        for reference in ('','unknown','222-196 °F'):
            self.assertEqual(temperature_color(220,reference),'#39ff14')
        self.assertEqual(temperature_color(None,'196-222 °F'),'#39ff14')
