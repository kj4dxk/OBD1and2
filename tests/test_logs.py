import csv,json,tempfile,unittest
from pathlib import Path
from g2500_aldl import read_winaldl_log, validate_winaldl_log

CAPTURE=Path(__file__).parents[1]/'captures'/'20261128_184147_LOG.txt'
@unittest.skipUnless(CAPTURE.exists(), 'Van log is local-only')
class LogTests(unittest.TestCase):
    def test_real_van_log_matches_every_logged_sensor_and_flag(self):
        report=validate_winaldl_log(CAPTURE)
        self.assertEqual(report.rows,77)
        self.assertEqual(report.compatible_units,('us',))
        self.assertEqual(report.comparisons['us'],4928)
        self.assertEqual(report.mismatch_counts['us'],0)
        self.assertEqual(report.mismatch_counts['metric'],77)
        rows=list(read_winaldl_log(CAPTURE))
        self.assertEqual((rows[0].time_seconds,rows[-1].time_seconds),(2.5,105.7))
        self.assertEqual(set(r.snapshot.prom_id for r in rows),{5861})
        self.assertEqual(rows[0].snapshot.rpm,0)
        self.assertEqual(rows[-1].snapshot.rpm,775)

    def test_invalid_and_sensor_only_logs_rejected(self):
        original=CAPTURE.read_text()
        for text in ['Time\tSENSOR:RPM\n1\t0\n',original.replace('RAW:CT','RAW:CT_MISSING',1),
                     original.replace('\t128\t22\t229','\t999\t22\t229',1),
                     original.replace('Time\tRAW:MW2','Time\tTime',1),
                     original.replace('2.5\t128\t22','nan\t128\t22',1)]:
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/'bad.txt';path.write_text(text)
                with self.assertRaises(ValueError):list(read_winaldl_log(path))

    def test_sensor_mismatch_is_reported(self):
        lines=CAPTURE.read_text().splitlines()
        fields=lines[0].split('\t');values=lines[1].split('\t')
        values[fields.index('SENSOR:RPM')]='999'
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'bad.txt';path.write_text(lines[0]+'\n'+'\t'.join(values)+'\n')
            report=validate_winaldl_log(path)
            self.assertEqual(report.compatible_units,())
            self.assertEqual(report.mismatch_counts['us'],1)
            self.assertEqual(report.examples['us'][0].column,'SENSOR:RPM')

if __name__=='__main__':unittest.main()
