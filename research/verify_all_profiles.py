"""Extract logger sensor locations and verify translated computations against x86."""
import json, random, struct, sys, math, re
from pathlib import Path
from binary_oracle import u,put
from inspect_pe import fun
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP,UC_X86_REG_ECX,UC_X86_REG_EIP
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from g2500_aldl import _legacy_conversions as conversions
metadata=json.loads((ROOT/'research/all-profile-metadata.json').read_text())
calls=[]
argument_types=[]
def logger_hook(uc,a,size,user):
    if a!=0x42ca5e:return
    sp=uc.reg_read(UC_X86_REG_ESP)
    ret,dest,fmt=struct.unpack('<III',uc.mem_read(sp,12))
    text=bytes(uc.mem_read(fmt,30)).split(b'\0')[0].decode()
    if '%' in text:
        floating=argument_types[len(calls)]
        value=struct.unpack('<d' if floating else '<i',uc.mem_read(sp+12,8 if floating else 4))[0]
        calls.append((value,floating))
    uc.mem_write(dest,b'\0');uc.reg_write(UC_X86_REG_ESP,sp+4);uc.reg_write(UC_X86_REG_EIP,ret)
u.hook_add(UC_HOOK_CODE,logger_hook)

def run(index,raw):
    global argument_types
    p=metadata[index];u.mem_write(0x100000,bytes(0x2000));put(0x10000c,'I',0x200000)
    source=re.sub(r'if \(param_2 == 0\) \{(.*?)\}\s*else \{.*?\}',r'\1',fun(p['logger_address']),flags=re.S)
    argument_types=['SUB84' in c for c in re.findall(r'FUN_0042ca5e\(.*?;',source,re.S)]
    put(0x200000,'I',len(raw));put(0x200004,f'{len(raw)}I',*raw)
    put(0x200000+12000,'I',0);put(0x80f000,'I',0x470000)
    u.reg_write(UC_X86_REG_ESP,0x80f000);u.reg_write(UC_X86_REG_ECX,0x100000)
    u.emu_start(int(p['decoder_address'],16),0x470000,count=20000)
    memory=bytes(u.mem_read(0x100000,0x200))
    calls.clear();put(0x80f000,'4I',0x470000,0x208000,0,0)
    u.mem_write(0x208000,b'\0');u.reg_write(UC_X86_REG_ESP,0x80f000);u.reg_write(UC_X86_REG_ECX,0x100000)
    u.emu_start(int(p['logger_address'],16),0x470000,count=100000)
    if len(calls)!=len(p['sensors']):raise ValueError((index,len(calls),p['sensors'],calls))
    return memory,list(calls)

def main():
    rng=random.Random(20261129);fixtures=[]
    for p in metadata:
        index=p['index'];n=len(p['fields']);candidates=None
        frames=[bytes(n),bytes([255])*n,bytes(range(n))]+[bytes(rng.randrange(256) for _ in range(n)) for _ in range(100)]
        for raw in frames:
            mem,values=run(index,raw)
            possible=[]
            for value,floating in values:
                possible.append({o for o in range(0x10,0x100,4) if math.isclose(struct.unpack_from('<f' if floating else '<i',mem,o)[0],value,rel_tol=1e-6,abs_tol=1e-5)})
            candidates=possible if candidates is None else [a&b for a,b in zip(candidates,possible)]
            translated=getattr(conversions,f'profile_{index}')(raw,.54,4.60)
            for offset,value in translated.items():
                # Object fields below the raw layout are not sensor outputs.
                actual=struct.unpack_from('<f' if isinstance(value,float) else '<I',mem,offset)[0]
                if not math.isclose(actual,value,rel_tol=2e-5,abs_tol=3e-4):
                    raise AssertionError((index,raw.hex(),hex(offset),actual,value))
            fixtures.append(dict(profile=index,hex=raw.hex(),values=[v for v,_ in values]))
        if any(len(c)!=1 for c in candidates):raise ValueError((index,p['sensors'],candidates))
        p['sensor_locations']=[dict(offset=next(iter(c)),floating=f) for c,(_,f) in zip(candidates,values)]
        print(index,p['name'],n,'bytes;',len(p['sensors']),'sensors verified')
    (ROOT/'g2500_aldl/legacy_profiles.json').write_text(json.dumps(metadata,indent=2))
    (ROOT/'tests/fixtures/all-profiles-oracle.json').write_text(json.dumps(fixtures))

if __name__=='__main__':main()
