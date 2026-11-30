import io,json,unittest
from pathlib import Path
from g2500_aldl import UARTFrameDecoder, SerialConfig, SerialReader

FIXTURES=Path(__file__).parent/'fixtures'

class TransportTests(unittest.TestCase):
    def test_original_worker_oracle_and_chunk_boundaries(self):
        for case in json.loads((FIXTURES/'uart-binary-oracle.json').read_text()):
            samples=bytes.fromhex(case['samples_hex'])
            for chunks in [case['chunks'],[1],[1024],[3,17,2,99]]:
                with self.subTest(case=case['name'],chunks=chunks):
                    decoder=UARTFrameDecoder();out=[];i=step=0
                    while i<len(samples):
                        size=chunks[step%len(chunks)]
                        out.extend(decoder.feed(samples[i:i+size]));i+=size;step+=1
                    self.assertEqual([e.payload.hex() for e in out],case['expected_payloads_hex'])
                    self.assertTrue(all(e.valid==(e.received_length==23) for e in out))

    def test_bounded_malformed_frame_and_resync(self):
        # Encoder is deliberately a test helper, never used to decode input.
        def encode(payload):
            bits=[1]*12
            for b in payload:bits += [0]+[(b>>i)&1 for i in range(7,-1,-1)]
            return bytes(0 if x else 16 for x in bits)
        stream=encode(bytes(40))+encode(bytes(range(23)))+bytes(12)
        d=UARTFrameDecoder(max_frame_bytes=23);events=d.feed(stream)
        self.assertEqual([e.received_length for e in events],[40,23])
        self.assertEqual(len(events[0].payload),23)
        self.assertFalse(events[0].valid)
        self.assertIn('buffer limit',events[0].error)
        self.assertTrue(events[1].valid)
        self.assertEqual(events[1].payload,bytes(range(23)))

    def test_timeout_does_not_flush(self):
        case=json.loads((FIXTURES/'uart-binary-oracle.json').read_text())[-1]
        d=UARTFrameDecoder();self.assertEqual(d.feed(bytes.fromhex(case['samples_hex'])),[])
        self.assertEqual(d.pending_bytes,23)
        self.assertEqual(d.feed(b''),[])
        self.assertEqual(d.pending_bytes,23)
        events=d.feed(bytes(12));self.assertEqual(len(events),1)
        self.assertTrue(events[0].valid)
        d.reset();self.assertEqual(d.pending_bytes,0)

    def test_invalid_input(self):
        for arg in ['bad',[],None]:
            with self.assertRaises(TypeError):UARTFrameDecoder().feed(arg)
        with self.assertRaises(ValueError):UARTFrameDecoder(22)

class FakePort:
    def __init__(self,**kwargs):
        self.settings=kwargs;self.data=b'';self.closed=False;self.opened=False
        self.fail=False;self.input_resets=0;self.output_resets=0
    def open(self):
        if self.fail:raise OSError('Simulated open failure')
        self.opened=True
    def close(self):self.closed=True
    def set_buffer_size(self,**kwargs):self.buffers=kwargs
    def reset_input_buffer(self):self.input_resets+=1
    def reset_output_buffer(self):self.output_resets+=1
    @property
    def in_waiting(self):return len(self.data)
    def read(self,n):
        result=self.data[:n];self.data=self.data[n:];return result
    def write(self,data):raise AssertionError('No writes are allowed')

class SerialTests(unittest.TestCase):
    def test_configuration_capture_and_close(self):
        ports=[]
        def factory(**kwargs):
            p=FakePort(**kwargs);ports.append(p);return p
        reader=SerialReader(SerialConfig('COM7'),factory)
        with reader:
            port=ports[0]
            self.assertEqual(port.settings,dict(port=None,baudrate=4800,bytesize=8,parity='N',stopbits=1,
                             timeout=0.25,write_timeout=1,xonxoff=False,rtscts=False,dsrdtr=False))
            self.assertEqual(port.port,'COM7');self.assertTrue(port.dtr and port.rts)
            case=json.loads((FIXTURES/'uart-binary-oracle.json').read_text())[1]
            data=bytes.fromhex(case['samples_hex']);port.data=data
            output=io.BytesIO();events=[]
            while port.in_waiting:events+=reader.read_events(output)
            self.assertEqual(output.getvalue(),data)
            self.assertEqual([e.payload.hex() for e in events],case['expected_payloads_hex'])
            self.assertEqual(reader.read_events(output),[])
        self.assertTrue(port.closed)
        with self.assertRaises(RuntimeError):reader.read_events()

    def test_failed_open_closes_port(self):
        port=FakePort();port.fail=True
        with self.assertRaises(OSError):SerialReader(SerialConfig('COM9'),lambda **kw:port).open()
        self.assertTrue(port.closed)

    def test_exception_in_context_closes_port(self):
        port=FakePort()
        with self.assertRaises(RuntimeError):
            with SerialReader(SerialConfig('COM9'),lambda **kw:port):
                raise RuntimeError('Simulated consumer failure')
        self.assertTrue(port.closed)

    def test_invalid_configuration(self):
        for kwargs in [dict(port=''),dict(port='COM1',baudrate=160),dict(port='COM1',timeout=0),dict(port='COM1',timeout=float('nan'))]:
            with self.assertRaises(ValueError):SerialConfig(**kwargs)

if __name__=='__main__':unittest.main()
