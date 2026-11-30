import unittest
from g2500_aldl.decoder import DecoderConfig,decode_frame
from g2500_aldl.idle_tracking import target_rpm_color,tracking_error_color


class IdleTrackingTests(unittest.TestCase):
    def sample(self,rpm=550,idle=True,speed=0,target=550):
        raw=bytearray(23);raw[0]=128 if idle else 0;raw[5]=speed;raw[7]=rpm//25;raw[21]=round(target/12.5)
        return decode_frame(raw,DecoderConfig(data_standard='a179'))

    def test_smooth_colors_both_above_and_below_target(self):
        for rpm,color in ((550,'#39ff14'),(575,'#9cff0a'),(525,'#9cff0a'),(600,'#ffff00'),(500,'#ffff00'),(650,'#ff9900'),(450,'#ff9900'),(700,'#ff3030'),(400,'#ff3030')):
            self.assertEqual(target_rpm_color(self.sample(rpm)),color)

    def test_continuous_anchor_transitions_and_saturation(self):
        self.assertGreater(len({tracking_error_color(i/10) for i in range(1501)}),400)
        for boundary in (50,100):
            before=tracking_error_color(boundary-.1);after=tracking_error_color(boundary+.1)
            self.assertTrue(all(abs(int(before[i:i+2],16)-int(after[i:i+2],16))<=1 for i in (1,3,5)))
        self.assertEqual(tracking_error_color(500),'#ff3030')

    def test_not_idling_and_invalid_target_are_not_bad_tracking(self):
        for changes in (dict(rpm=0),dict(speed=5),dict(idle=False),dict(target=0)):
            self.assertEqual(target_rpm_color(self.sample(**changes)),'#cccccc')
