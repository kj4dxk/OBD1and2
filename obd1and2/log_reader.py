"""Readers for the desktop event log and Android snapshot JSONL formats."""
import json
from pathlib import Path

from .pids import PIDS, decode_pid


def read_obd2(path):
    """Yield normalized desktop records while preserving readings from both formats."""
    with Path(path).open(encoding='utf-8-sig') as stream:
        for line in stream:
            try: record=json.loads(line)
            except (ValueError,UnicodeError):continue
            if not isinstance(record,dict):continue
            if record.get('type')=='snapshot' and isinstance(record.get('frame'),dict):
                record=record['frame']
            if record.get('stream')=='OBD-II' and isinstance(record.get('pids'),list):
                stamp=record.get('utc','')
                for row in record['pids']:
                    try:
                        ecu,code,name,value,unit,raw_hex=row;pid=int(code,16);raw=bytes.fromhex(raw_hex)
                        spec=PIDS.get(pid)
                        yield dict(type='pid',time=stamp,ecu=ecu,pid=pid,
                            acronym=spec.acronym if spec else f'PID {pid:02X}',name=name,unit=unit,
                            value=decode_pid(pid,raw),raw_hex=raw_hex,raw='')
                    except (ValueError,TypeError):continue
                for code,category,ecu,*_ in record.get('dtcs',[]):
                    yield dict(type='dtc',time=stamp,ecu=ecu,category=category,codes=[code])
            elif record.get('type') in ('pid','dtc','support','error','vehicle','adapter'):
                yield record
