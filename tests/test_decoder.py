import json,math,unittest
from pathlib import Path
from g2500_aldl import decode_frame, DecoderConfig, coolant_temperature

class DecoderTests(unittest.TestCase):
    def test_original_binary_vectors(self):
        data=json.loads((Path(__file__).parent/'fixtures'/'binary-oracle.json').read_text())
        for vector in data['vectors']:
            actual=decode_frame(bytes.fromhex(vector['hex']))
            for key, expected in vector['expected'].items():
                observed=int(actual.closed_loop)*128 if key=='closed_loop_mask' else getattr(actual,key)
                with self.subTest(frame=vector['hex'],field=key):
                    self.assertTrue(math.isclose(observed,expected,rel_tol=1e-6,abs_tol=0.0001),
                                    f'{key}: {observed} != {expected}')

    def test_one_hot_flags(self):
        for index,register in [(0,'MW2'),(14,'MWAF1'),(16,'MCU2IO')]:
            for bit in range(8):
                payload=bytearray(23);payload[index]=1<<bit
                active=[f for f in decode_frame(payload).flags if f.set]
                self.assertEqual([(f.register,f.bit) for f in active],[(register,bit)])
        payload=bytearray(23);payload[14]=128
        self.assertTrue(decode_frame(payload).closed_loop)
        self.assertEqual([f.label for f in decode_frame(payload).flags if f.set],['Closed-loop oxygen feedback active'])

    def test_van_specific_flag_names_match_source_bit_positions(self):
        flags={(f.register,f.bit):f.label for f in decode_frame(bytes(23)).flags}
        self.assertEqual(flags['MW2',1],'Open-loop idle for AIR switch engagement')
        self.assertEqual(flags['MW2',6],'Regular idle (0=first time, 1=regular)')
        self.assertEqual(flags['MWAF1',3],'Cold Park-to-Drive air/fuel decay complete')
        self.assertEqual(flags['MWAF1',5],'Closed loop for open-loop-idle condition')
        self.assertEqual(flags['MWAF1',2],'Low battery')
        self.assertEqual(flags['MWAF1',4],'Asynchronous pulse')

    def test_diagnostic_bit_order(self):
        # Table is low-bit first: VSS=bit0, engine-not-running=bit7.
        cases={11:[24,23,22,21,15,14,13,12],12:[42,41,35,34,33,32,31,25],13:[55,54,53,52,51,45,44,43]}
        for index,codes in cases.items():
            for bit,code in enumerate(codes):
                payload=bytearray(23);payload[index]=1<<bit
                self.assertEqual([t.code for t in decode_frame(payload).trouble_codes],[code])
        payload=bytearray(23);payload[12]=2
        self.assertTrue(decode_frame(payload).trouble_codes[0].reserved)

    def test_strict_frame_boundary(self):
        for length in [0,1,22,24,46]:
            with self.assertRaises(ValueError):decode_frame(bytes(length))
        for value in [23,[0]*23,'00'*23,None]:
            with self.assertRaises(TypeError):decode_frame(value)

    def test_immutable_copy(self):
        data=bytearray(23);snapshot=decode_frame(data);data[7]=200
        self.assertEqual(snapshot.rpm,0)
        self.assertEqual(snapshot.raw_fields['RPM'],0)
        self.assertEqual(decode_frame(memoryview(bytes(23))),snapshot)

    def test_custom_throttle_scaling_and_invalid_config(self):
        data=bytearray(23);data[8]=50
        self.assertAlmostEqual(decode_frame(data,DecoderConfig(0.98,4.9)).tps_percent,0,places=4)
        self.assertLess(decode_frame(bytes(23)).tps_percent,0)
        for args in [(float('nan'),4.6),(0.54,float('inf')),(-1,4.6),(2.1,4.6),(0.54,2)]:
            with self.assertRaises(ValueError):DecoderConfig(*args)
        for raw in [-1,256,1.5,True]:
            with self.assertRaises(ValueError):coolant_temperature(raw)

    def test_json_round_trip(self):
        d=decode_frame(bytes(range(23))).to_dict()
        self.assertEqual(json.loads(json.dumps(d))['raw_hex'],bytes(range(23)).hex())
        self.assertEqual(d['prom_id'],258)
        self.assertEqual(d['rpm'],175)

if __name__=='__main__':unittest.main()
