"""Generate independent fixtures by emulating WinALDL's original x86 decoder.
Requires Unicorn only for this research tool; runtime library has no dependencies.
"""
import sys,struct,json,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from inspect_pe import b,pe,o,ns,sz,unpack
# Optional portable development dependency location on the local development machine.
extra=Path(__file__).resolve().parents[2]/'ReverseEngineeringTools'/'python-oracle'
if extra.exists(): sys.path.insert(0,str(extra))
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ECX,UC_X86_REG_ESP,UC_X86_REG_EIP,UC_X86_REG_EAX
u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0x400000,0x80000)
for i in range(ns):
 vs,va,rs,rp=struct.unpack_from('<IIII',b,o+sz+i*40+8);u.mem_write(0x400000+va,b[rp:rp+rs])
u.mem_map(0x100000,0x30000);u.mem_map(0x200000,0x10000);u.mem_map(0x300000,0x10000);u.mem_map(0x800000,0x10000)
def put(a,fmt,*v):u.mem_write(a,struct.pack('<'+fmt,*v))
put(0x45b75c,'I',0x300000);put(0x300000+0xe9b8,'f',0.54);put(0x300000+0xe9b4,'f',4.60)
def hook(uc,a,size,user):
 if a==0x4247a0:
  sp=uc.reg_read(UC_X86_REG_ESP);ret=struct.unpack('<I',uc.mem_read(sp,4))[0];uc.reg_write(UC_X86_REG_EAX,0);uc.reg_write(UC_X86_REG_ESP,sp+12);uc.reg_write(UC_X86_REG_EIP,ret)
 elif a==0x423960:uc.emu_stop()
u.hook_add(UC_HOOK_CODE,hook)
metrics={0x6c:('prom_id','I'),0x70:('coolant_c','f'),0x74:('coolant_f','f'),0x78:('speed_kph','f'),0x7c:('map_voltage','f'),0x80:('map_kpa','f'),0x84:('rpm','I'),0x88:('tps_voltage','f'),0x8c:('tps_percent','f'),0x90:('oxygen_voltage','f'),0x94:('battery_voltage','f'),0x98:('switch_voltage','f'),0x9c:('idle_rpm','f'),0xa0:('scaled_tps_percent','f'),0xa4:('closed_loop_mask','I')}
def run(raw):
 u.mem_write(0x100000,bytes(0x2000));put(0x10000c,'I',0x200000);put(0x200000,'I',23);put(0x200004,'23I',*raw);put(0x200000+12000,'I',0)
 sp=0x80f000;put(sp,'I',0x470000);u.reg_write(UC_X86_REG_ESP,sp);u.reg_write(UC_X86_REG_ECX,0x100000);u.emu_start(0x416440,0x470000,count=10000)
 return {name:struct.unpack('<'+fmt,u.mem_read(0x100000+offset,4))[0] for offset,(name,fmt) in metrics.items()}
if __name__=='__main__':
 rng=random.Random(1992);frames=[bytes(23),bytes([255])*23,bytes(range(23))]
 # Sweep every input value in each byte used by a sensor conversion, plus random frames.
 for byte in [4,5,6,7,8,10,15,20,21,22]:
  for v in range(256):
   f=bytearray(23);f[byte]=v;frames.append(bytes(f))
 frames += [bytes(rng.randrange(256) for _ in range(23)) for _ in range(100)]
 output=[{'hex':f.hex(),'expected':run(f)} for f in frames]
 dest=Path(__file__).parents[1]/'tests'/'fixtures';dest.mkdir(parents=True,exist_ok=True)
 (dest/'binary-oracle.json').write_text(json.dumps({'source':'Unmodified x86 instructions at 0x416440; UI count check stubbed, stop at first statistics call 0x423960. Pure sensor computations run unchanged.','vectors':output},indent=2))
 print('Emulated',len(output),'frames');print(output[2])
