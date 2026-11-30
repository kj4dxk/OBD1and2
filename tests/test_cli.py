import unittest,subprocess,sys,tempfile,json
from pathlib import Path

ROOT=Path(__file__).parents[1]
class CLITests(unittest.TestCase):
    def run_cli(self,*args):
        return subprocess.run([sys.executable,'-m','g2500_aldl',*args],cwd=ROOT,capture_output=True,text=True)
    @unittest.skipUnless((ROOT/'captures/20261128_184147_LOG.txt').exists(), 'Van log is local-only')
    def test_real_log_cli(self):
        result=self.run_cli('log','captures/20261128_184147_LOG.txt')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['compatible_units'],['us'])
    def test_uart_replay_cli(self):
        case=json.loads((ROOT/'tests/fixtures/uart-binary-oracle.json').read_text())[0]
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'synthetic.uart';path.write_bytes(bytes.fromhex(case['samples_hex']))
            result=self.run_cli('replay-uart',str(path))
            self.assertEqual(result.returncode,0,result.stderr)
            frames=[json.loads(line) for line in result.stdout.splitlines()]
            self.assertEqual(len(frames),77)
            self.assertTrue(all(f['valid'] for f in frames))
            self.assertEqual(frames[0]['decoded']['prom_id'],5861)
    def test_existing_capture_output_not_overwritten(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'existing.uart';path.write_bytes(b'preserve')
            result=self.run_cli('capture','--port','COM_TEST','--uart',str(path),'--jsonl',str(Path(td)/'out.jsonl'))
            self.assertEqual(result.returncode,2)
            self.assertEqual(path.read_bytes(),b'preserve')
            self.assertFalse((Path(td)/'out.jsonl').exists())
    def test_legacy_hex_command(self):
        result=self.run_cli(bytes(range(23)).hex())
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['rpm'],175)
if __name__=='__main__':unittest.main()
