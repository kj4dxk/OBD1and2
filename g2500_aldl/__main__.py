"""Decode a payload, inspect a WinALDL log, replay UART, or capture a cable."""
import argparse
from contextlib import ExitStack
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time
from . import decode_frame, DecoderConfig
from .logs import read_winaldl_log, validate_winaldl_log
from .serial_io import SerialConfig, SerialReader
from .transport import UARTFrameDecoder

def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    commands={'decode','log','replay-uart','capture','ports','ftdi-devices','ftdi-capture'}
    if args and args[0] not in commands and not args[0].startswith('-'):
        args.insert(0,'decode')  # Preserve v0.1 hex-payload CLI.
    parser=argparse.ArgumentParser(description='G2500 ALDL decoder and read-only cable capture')
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('decode');p.add_argument('hex_payload')
    p=sub.add_parser('log');p.add_argument('path');p.add_argument('--jsonl',help='Export decoded log rows to a NEW JSONL file')
    p=sub.add_parser('replay-uart');p.add_argument('path')
    p=sub.add_parser('ports')
    p=sub.add_parser('capture')
    p.add_argument('--port',required=True)
    p.add_argument('--baud',type=int,choices=[2400,4800],default=4800)
    p.add_argument('--seconds',type=float,default=60)
    p.add_argument('--uart',required=True,help='NEW binary file preserving exact UART bytes')
    p.add_argument('--jsonl',required=True,help='NEW decoded event file')
    p=sub.add_parser('ftdi-devices',help='List FT232R devices through D2XX, without COM')
    p=sub.add_parser('ftdi-capture',help='Capture FT232R directly through D2XX')
    p.add_argument('--serial',help='USB serial number; auto-select only if exactly one FT232R is available')
    p.add_argument('--baud',type=int,choices=[2400,4800],default=4800)
    p.add_argument('--seconds',type=float,default=60)
    p.add_argument('--uart',required=True)
    p.add_argument('--jsonl',required=True)
    for command in ('decode','log','replay-uart','ftdi-capture'):
        sub.choices[command].add_argument('--standard',choices=['winaldl','a179','a058','winaldl1227747'],default=None)
    a=parser.parse_args(args)
    cfg=DecoderConfig(data_standard=getattr(a,'standard',None) or 'winaldl')
    try:
        if a.command=='decode':
            print(json.dumps(decode_frame(bytes.fromhex(a.hex_payload),cfg).to_dict(),indent=2))
        elif a.command=='log':
            report=validate_winaldl_log(a.path,cfg if a.standard else None)
            if a.jsonl:
                with Path(a.jsonl).open('x',encoding='utf-8') as out:
                    for row in read_winaldl_log(a.path,cfg if a.standard else None):
                        out.write(json.dumps({'time_seconds':row.time_seconds,**row.snapshot.to_dict()})+'\n')
            print(json.dumps(asdict(report),indent=2))
            return 0 if report.compatible_units else 1
        elif a.command=='replay-uart':
            d=UARTFrameDecoder(frame_length=cfg.frame_length)
            with Path(a.path).open('rb') as f:
                while chunk:=f.read(1024):
                    for event in d.feed(chunk):
                        print(json.dumps(_event_dict(event,cfg)))
            print(f'Pending bytes at EOF: {d.pending_bytes}; no synthetic flush performed',file=sys.stderr)
        elif a.command=='ftdi-devices':
            from .ftdi import D2XXAPI
            api=D2XXAPI()
            print(json.dumps({'dll':api.dll_path,'ft232r_devices':[d.to_dict() for d in api.list_devices() if d.device_type==5]},indent=2))
        elif a.command=='ftdi-capture':
            return _capture_ft232r(a)
        elif a.command=='ports':
            try:
                from serial.tools import list_ports
            except ImportError as exc:
                raise RuntimeError('Install cable support: pip install "g2500-aldl-core[serial]"') from exc
            print(json.dumps([{'port':p.device,'description':p.description,'hwid':p.hwid}
                              for p in list_ports.comports()],indent=2))
        elif a.command=='capture':
            from math import isfinite
            if not isfinite(a.seconds) or a.seconds<=0:
                raise ValueError('--seconds must be finite and positive')
            if Path(a.uart).resolve()==Path(a.jsonl).resolve():
                raise ValueError('UART and JSONL outputs must be different files')
            # Validate destinations before opening hardware. Exclusive creation avoids overwrite.
            if any(Path(p).exists() for p in (a.uart,a.jsonl)):
                raise ValueError('Output files already exist; choose new filenames')
            with ExitStack() as stack:
                raw=stack.enter_context(Path(a.uart).open('xb'))
                out=stack.enter_context(Path(a.jsonl).open('x',encoding='utf-8'))
                reader=stack.enter_context(SerialReader(SerialConfig(a.port,a.baud)))
                start=time.monotonic();valid=invalid=0
                try:
                    while time.monotonic()-start<a.seconds:
                        for event in reader.read_events(raw):
                            data={'time_seconds':round(time.monotonic()-start,6),**_event_dict(event)}
                            out.write(json.dumps(data)+'\n')
                            if event.valid:valid+=1
                            else:invalid+=1
                        raw.flush();out.flush()
                except KeyboardInterrupt:
                    pass
                print(json.dumps({'valid_frames':valid,'invalid_frames':invalid,
                                  'pending_bytes':reader.decoder.pending_bytes,
                                  'uart_file':a.uart,'jsonl_file':a.jsonl}))
        return 0
    except (OSError,ValueError,TypeError,RuntimeError) as exc:
        parser.exit(2,f'Error: {exc}\n')

def _event_dict(event,config=None):
    data={'valid':event.valid,'received_length':event.received_length,
          'payload_hex':event.payload.hex(),'error':event.error}
    if event.valid:
        data['decoded']=decode_frame(event.payload,config).to_dict()
    return data

def _capture_ft232r(args):
    from math import isfinite
    from .ftdi import D2XXAPI,D2XXReader,D2XXConfig,select_ftdi_device
    if not isfinite(args.seconds) or args.seconds<=0:
        raise ValueError('--seconds must be finite and positive')
    uart_path,json_path=Path(args.uart),Path(args.jsonl)
    if uart_path.resolve()==json_path.resolve():
        raise ValueError('UART and JSONL outputs must differ')
    if uart_path.exists() or json_path.exists():
        raise ValueError('Output files already exist; choose new filenames')
    cfg=DecoderConfig(data_standard=getattr(args,'standard',None) or 'winaldl')
    api=D2XXAPI()
    device=select_ftdi_device(api.list_devices(),args.serial)
    valid=invalid=0
    with ExitStack() as stack:
        raw=stack.enter_context(uart_path.open('xb'))
        out=stack.enter_context(json_path.open('x',encoding='utf-8'))
        reader=stack.enter_context(D2XXReader(D2XXConfig(device.serial_number,args.baud,frame_length=cfg.frame_length),api))
        start=time.monotonic()
        try:
            while time.monotonic()-start<args.seconds:
                for event in reader.read_events(raw):
                    out.write(json.dumps({'time_seconds':round(time.monotonic()-start,6),**_event_dict(event,cfg)})+'\n')
                    if event.valid:valid+=1
                    else:invalid+=1
                raw.flush();out.flush()
        except KeyboardInterrupt:
            pass
    print(json.dumps({'backend':'ft232r-d2xx','usb_serial':device.serial_number,
                      'baudrate':args.baud,'valid_frames':valid,'invalid_frames':invalid,
                      'pending_bytes':reader.decoder.pending_bytes,
                      'uart_file':str(uart_path),'jsonl_file':str(json_path)}))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
