from dataclasses import replace
from pathlib import Path
import queue,threading,time
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from g2500_aldl.transport import FrameEvent,KnownProfileDetector,UARTFrameDecoder
from g2500_aldl.configuration import AppConfig,ensure_user_configuration
from g2500_aldl.logging_io import WinALDLLogger
from g2500_aldl.logs import read_winaldl_log
from van_display import receive


def event(length,prom=5861):
    raw=bytearray(length);raw[1:3]=bytes([prom>>8,prom&255]);raw[7]=30
    return FrameEvent(bytes(raw),length,True)


class AutoProfileTests(unittest.TestCase):
    def test_confirmation_and_switch_preserve_all_samples(self):
        d=KnownProfileDetector()
        self.assertEqual(d.feed(event(23),0),[])
        self.assertEqual(d.feed(event(23),1),[])
        accepted=d.feed(event(23),2)
        self.assertEqual([t for _,t in accepted],[0,1,2])
        self.assertEqual(len(d.feed(event(23),3)),1)
        self.assertEqual(d.feed(event(20),4),[])
        self.assertEqual(d.feed(event(20),5),[])
        self.assertEqual([len(p) for p,_ in d.feed(event(20),6)],[20]*3)
        self.assertEqual(d.selected[0],20)

    def test_corruption_different_prom_and_gaps_reset_confirmation(self):
        d=KnownProfileDetector();d.feed(event(20),0)
        d.feed(FrameEvent(bytes(19),19,False),1)
        self.assertEqual(d.feed(event(20),2),[])
        self.assertEqual(d.feed(event(20,1234),3),[])
        self.assertEqual(d.feed(event(20),4),[])
        self.assertEqual(d.feed(event(20),10),[])
        self.assertEqual(d.feed(event(20),11),[])
        self.assertEqual(len(d.feed(event(20),12)),3)
        d.reset();self.assertIsNone(d.selected)
        self.assertEqual(d.feed(FrameEvent(bytes(20),23,True),13),[])

    def test_noise_does_not_switch_a_confirmed_profile(self):
        d=KnownProfileDetector()
        for t in range(3):d.feed(event(23),t)
        self.assertEqual(d.feed(event(20),3),[])
        self.assertEqual(len(d.feed(event(23),4)),1)
        self.assertEqual(d.selected[0],23)

    def test_auto_transport_accepts_both_known_lengths_only(self):
        def encode(payload):
            bits=[1]*12
            for b in payload:bits += [0]+[(b>>i)&1 for i in range(7,-1,-1)]
            return bytes(0 if bit else 16 for bit in bits)
        wire=b''.join(encode(event(n).payload) for n in (20,23,21))+bytes(12)
        frames=UARTFrameDecoder(frame_length=None).feed(wire)
        self.assertEqual([f.valid for f in frames],[True,True,False])
        with self.assertRaises(ValueError):UARTFrameDecoder(frame_length=None).decode(wire)

    def test_profile_selection_keeps_transport_and_does_not_edit_saved_config(self):
        with TemporaryDirectory() as directory:
            path=ensure_user_configuration(Path(directory)/'config.toml')
            original=path.read_bytes();settings=AppConfig.load(path)
            self.assertTrue(settings.auto_profile)
            c1500=settings.for_frame_length(20)
            self.assertEqual(c1500.decoder.data_standard,'a058')
            self.assertEqual(c1500.serial_number,settings.serial_number)
            self.assertEqual(c1500.for_frame_length(23).decoder.data_standard,'a179')
            self.assertEqual(path.read_bytes(),original)
            path.write_text(path.read_text().replace('auto_profile = true','auto_profile = false'))
            self.assertFalse(AppConfig.load(path).auto_profile)

    def test_worker_switches_both_directions_with_separate_replayable_logs(self):
        with TemporaryDirectory() as directory:
            folder=Path(directory);path=ensure_user_configuration(folder/'config.toml')
            settings=replace(AppConfig.load(path),serial_number='TEST')
            stop=threading.Event();messages=queue.Queue()
            loggers=[WinALDLLogger(folder/'logs',decoder_config=settings.decoder)]
            events=[event(n) for n in [23]*3+[20]*3+[23]*3]
            class Publisher:
                def __init__(self):self.done=threading.Event();self.samples=[]
                def request_close(self):self.done.set()
                def submit(self,snapshot,received):
                    if self.done.is_set():raise AssertionError('Publishing after close')
                    self.samples.append(snapshot)
            publishers=[Publisher()]
            class Reader:
                def __init__(self,config):
                    if config.frame_length is not None:raise AssertionError('Detection not enabled')
                def __enter__(self):return self
                def __exit__(self,*args):pass
                def read_events(self):
                    if events:return [events.pop(0)]
                    stop.set();return []
            profiles=[];frames=[]
            from types import SimpleNamespace
            with patch('van_display.D2XXReader',Reader),patch('van_display.D2XXAPI') as api:
                api.return_value.list_devices.return_value=[SimpleNamespace(device_type=5,serial_number='TEST')]
                worker=threading.Thread(target=receive,args=(stop,messages,loggers[0],publishers[0],settings))
                worker.start();deadline=time.monotonic()+10
                while worker.is_alive() or not messages.empty():
                    if time.monotonic()>deadline:stop.set();self.fail('Worker did not finish')
                    try:kind,value=messages.get(timeout=.1)
                    except queue.Empty:continue
                    if kind=='profile':
                        self.assertTrue(loggers[-1].done.is_set())
                        self.assertTrue(publishers[-1].done.is_set())
                        profiles.append(value['settings'].decoder.frame_length)
                        logger=WinALDLLogger(folder/'logs',decoder_config=value['settings'].decoder,started=value['received'])
                        loggers.append(logger);publishers.append(Publisher())
                        value.update(logger=logger,mqtt=publishers[-1]);value['ready'].set()
                    elif kind=='frame':frames.append(value[1])
                worker.join(1)
            for logger in loggers:self.assertTrue(logger.close())
            publishers[-1].request_close()
            self.assertEqual([[len(s.raw) for s in p.samples] for p in publishers],[[23]*3,[20]*3,[23]*3])
            self.assertEqual(profiles,[20,23])
            self.assertEqual([len(f.raw) for f in frames],[23]*3+[20]*3+[23]*3)
            rows=[list(read_winaldl_log(logger.status()['path'])) for logger in loggers]
            self.assertEqual([len(group) for group in rows],[3,3,3])
            self.assertEqual([len(group[0].snapshot.raw) for group in rows],[23,20,23])
            self.assertTrue(all(group[0].time_seconds>=0 for group in rows))
