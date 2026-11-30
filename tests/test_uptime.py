import unittest
from unittest.mock import patch
from g2500_aldl.uptime import uptime_seconds,uptime_text

class UptimeTests(unittest.TestCase):
    def test_monotonic_epoch_seconds_and_day_rollover(self):
        with patch('g2500_aldl.uptime._STARTED',0),patch('g2500_aldl.uptime.time.monotonic',return_value=90061.9):
            self.assertEqual(uptime_seconds(),90061)
            self.assertEqual(uptime_text(),'1d 01:01:01')
        with patch('g2500_aldl.uptime._STARTED',100),patch('g2500_aldl.uptime.time.monotonic',return_value=123.9):
            self.assertEqual(uptime_seconds(),23)
            self.assertEqual(uptime_text(),'00:00:23')

if __name__=='__main__':unittest.main()
