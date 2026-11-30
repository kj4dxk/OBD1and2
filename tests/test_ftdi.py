import io,json,unittest
from pathlib import Path
from g2500_aldl.ftdi import *

DEVICE=FTDIDevice(0,0,5,0x04036001,34,'FTVMY5QN','TTL232RG-VREG1V8')
class FakeAPI:
    def __init__(self):self.calls=[];self.data=b'';self.fail_config=False;self.devices=[DEVICE]
    def list_devices(self):return self.devices
    def open(self,serial):self.calls.append(('open',serial));return 123
    def configure(self,handle,config):
        self.calls.append(('configure',handle,config))
        if self.fail_config:raise D2XXError('configuration failed')
    def read(self,handle,limit):
        result=self.data[:limit];self.data=self.data[limit:];return result
    def close(self,handle):self.calls.append(('close',handle))
    def device_info(self,handle):return DEVICE

class FT232RTests(unittest.TestCase):
    def test_open_handle_identity_works_when_enumeration_hides_open_device(self):
        api=FakeAPI()
        with D2XXReader(D2XXConfig(DEVICE.serial_number),api) as reader:
            api.devices=[FTDIDevice(0,1,3,0,0,'','')]
            self.assertEqual(reader.verify_connected().serial_number,DEVICE.serial_number)
            def disconnected(handle):raise D2XXError('FT_GetDeviceInfo failed: disconnected')
            api.device_info=disconnected
            with self.assertRaisesRegex(D2XXError,'disconnected'):reader.verify_connected()
    @unittest.skipUnless((Path(__file__).parents[1]/'captures/ftdi_direct_20261128_probe.uart').exists(), 'USB recording is local-only')
    def test_actual_usb_capture_replays_identically(self):
        root=Path(__file__).parents[1]
        samples=(root/'captures/ftdi_direct_20261128_probe.uart').read_bytes()
        expected=[json.loads(line) for line in (root/'captures/ftdi_direct_20261128_probe.jsonl').read_text().splitlines()]
        api=FakeAPI();api.data=samples;raw=io.BytesIO()
        with D2XXReader(D2XXConfig(DEVICE.serial_number),api) as reader:
            events=[]
            while api.data:events+=reader.read_events(raw)
        self.assertEqual([e.payload.hex() for e in events],[e['payload_hex'] for e in expected])
        self.assertEqual(raw.getvalue(),samples)
        self.assertEqual(api.calls[0],('open',DEVICE.serial_number))
        self.assertEqual(api.calls[-1],('close',123))
        self.assertTrue(all(e.valid for e in events))
        self.assertEqual([e['decoded']['prom_id'] for e in expected],[5861,5861])

    def test_auto_select_only_ft232r(self):
        other=FTDIDevice(1,0,8,0x4036014,1,'OTHER','FT232H')
        self.assertEqual(select_ftdi_device([DEVICE,other]),DEVICE)
        with self.assertRaises(D2XXError):select_ftdi_device([other])
        with self.assertRaises(D2XXError):select_ftdi_device([DEVICE,DEVICE])
        with self.assertRaises(D2XXError):select_ftdi_device([DEVICE],'wrong')

    def test_busy_device_not_opened(self):
        api=FakeAPI();api.devices=[FTDIDevice(0,1,5,0,0,DEVICE.serial_number,'busy')]
        with self.assertRaises(D2XXError):D2XXReader(D2XXConfig(DEVICE.serial_number),api).open()
        self.assertEqual(api.calls,[])

    def test_cleanup_on_configuration_failure(self):
        api=FakeAPI();api.fail_config=True
        with self.assertRaises(D2XXError):D2XXReader(D2XXConfig(DEVICE.serial_number),api).open()
        self.assertEqual(api.calls[-1],('close',123))

    def test_cleanup_on_consumer_error(self):
        api=FakeAPI()
        with self.assertRaises(RuntimeError):
            with D2XXReader(D2XXConfig(DEVICE.serial_number),api):raise RuntimeError('consumer failed')
        self.assertEqual(api.calls[-1],('close',123))

    def test_no_160_uart_mode(self):
        for config in [dict(serial_number=DEVICE.serial_number,baudrate=160),dict(serial_number=''),
                       dict(serial_number='x\0'),dict(serial_number='x',timeout_ms=0)]:
            with self.assertRaises(ValueError):D2XXConfig(**config)

    def test_driver_status_errors_are_not_suppressed(self):
        api=object.__new__(D2XXAPI)
        class DLL:
            def FT_OpenEx(self,*args):return 2
        api.dll=DLL()
        with self.assertRaisesRegex(D2XXError,'FT_STATUS=2'):api.open('FTVMY5QN')

if __name__=='__main__':unittest.main()
