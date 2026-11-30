"""Reproduce WinALDL 1.10a profile-0 numeric outputs with its original x86 code.
Shares the PE loader / Unicorn setup with the existing 16144288 oracle.
"""
import json,random,struct
from pathlib import Path
from binary_oracle import u,put
from unicorn.x86_const import UC_X86_REG_ECX,UC_X86_REG_ESP
METRICS={0x60:('prom_id','I'),0x64:('coolant_c','f'),0x68:('coolant_f','f'),
 0x6c:('speed_kph','f'),0x70:('map_voltage','f'),0x74:('map_kpa','f'),
 0x78:('rpm','I'),0x7c:('tps_voltage','f'),0x80:('tps_percent','f'),
 0x84:('oxygen_voltage','f'),0x88:('battery_voltage','f'),0x8c:('closed_loop_mask','I')}

def run(raw):
 u.mem_write(0x100000,bytes(0x2000));put(0x10000c,'I',0x200000)
 put(0x200000,'I',20);put(0x200004,'20I',*raw);put(0x200000+12000,'I',0)
 put(0x80f000,'I',0x470000);u.reg_write(UC_X86_REG_ESP,0x80f000)
 u.reg_write(UC_X86_REG_ECX,0x100000);u.emu_start(0x4119e0,0x470000,count=10000)
 return {name:struct.unpack('<'+fmt,u.mem_read(0x100000+offset,4))[0]
         for offset,(name,fmt) in METRICS.items()}

if __name__=='__main__':
 rng=random.Random(7747)
 frames=[bytes(20),bytes([255])*20,bytes(range(20))]
 for index in (4,5,6,7,8,10,15):
  for value in range(256):
   raw=bytearray(20);raw[index]=value;frames.append(bytes(raw))
 frames += [bytes(rng.randrange(256) for _ in range(20)) for _ in range(100)]
 data={'source':'WinALDL 1.10a original x86 0x4119e0, profile 0; same count-check stub and stop-at-statistics hook as binary_oracle.py.',
       'vectors':[{'hex':raw.hex(),'expected':run(raw)} for raw in frames]}
 dest=Path(__file__).resolve().parents[1]/'tests/fixtures/1227747-binary-oracle.json'
 dest.write_text(json.dumps(data,indent=2))
 print('Emulated',len(frames),'1227747 frames')
