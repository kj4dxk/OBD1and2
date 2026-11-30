"""Oracle for original UART worker loop, including its persistent register state.
Emulates 0x4212b3..0x421391; stubs only completed-frame callback 0x401030.
"""
import sys,json,random,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from inspect_pe import b,o,ns,sz
extra=Path(__file__).resolve().parents[2]/'ReverseEngineeringTools'/'python-oracle'
if extra.exists():sys.path.insert(0,str(extra))
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *

def encode_payloads(frames,rng):
    # Synthetic UART reconstruction: bit4 is the only significant input bit.
    bits=[1]*12
    for payload in frames:
        for byte in payload:
            bits += [0]+[(byte>>i)&1 for i in range(7,-1,-1)]
        bits += [1]*12
    return bytes((rng.randrange(256)&~16)|(0 if bit else 16) for bit in bits)

def original_worker(samples,chunks):
    u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0x400000,0x80000)
    for i in range(ns):
        vs,va,rs,rp=struct.unpack_from('<IIII',b,o+sz+i*40+8)
        u.mem_write(0x400000+va,b[rp:rp+rs])
    u.mem_map(0x100000,0x10000);u.mem_map(0x800000,0x10000);u.mem_write(0x45b668,struct.pack('<I',16))
    u.reg_write(UC_X86_REG_EDI,0x100000);u.reg_write(UC_X86_REG_ESI,0);u.reg_write(UC_X86_REG_EBX,0)
    sp=0x808000;u.reg_write(UC_X86_REG_ESP,sp)
    frames=[]
    def hook(uc,address,size,user):
        if address==0x401030:
            stack=uc.reg_read(UC_X86_REG_ESP)
            ret,n,ptr=struct.unpack('<III',uc.mem_read(stack,12))
            frames.append(bytes(uc.mem_read(ptr,n)).hex())
            uc.reg_write(UC_X86_REG_ESP,stack+12);uc.reg_write(UC_X86_REG_EIP,ret)
        elif address==0x421391:uc.emu_stop()
    u.hook_add(UC_HOOK_CODE,hook)
    index=0;step=0
    while index<len(samples):
        n=min(chunks[step%len(chunks)],len(samples)-index,1024)
        u.mem_write(sp+0x14,struct.pack('<I',n));u.mem_write(sp+0x1c,samples[index:index+n]);u.reg_write(UC_X86_REG_EBP,0)
        u.emu_start(0x4212b3,0x470000,count=200000)
        if u.reg_read(UC_X86_REG_EIP)!=0x421391:raise RuntimeError('Worker failed to reach batch boundary')
        index+=n;step+=1
    return frames

if __name__=='__main__':
    root=Path(__file__).parents[1];rng=random.Random(2500)
    from csv import DictReader
    with (root/'captures'/'20261128_184147_LOG.txt').open() as f:
        rows=list(DictReader(f,delimiter='\t'))
    names=[n for n in rows[0] if n.startswith('RAW:')]
    real_payloads=[bytes(int(r[n]) for n in names) for r in rows]
    cases={
      'van_payloads_reencoded_synthetic_uart':encode_payloads(real_payloads,rng),
      'all_byte_values':encode_payloads([bytes(range(i,i+23)) for i in range(0,230,23)]+[bytes(range(230,256))],rng),
      'invalid_lengths':encode_payloads([bytes(n) for n in [1,22,24,30,23]],rng),
      'noise_and_sync':bytes(rng.randrange(256) for _ in range(600))+encode_payloads([bytes(range(23)),bytes([255])*23],rng),
      'long_sync_signed_char_wrap':bytes(300)+encode_payloads([bytes(range(23))],rng),
      'unterminated_payload':encode_payloads([bytes(range(23))],rng)[:-12],
    }
    output=[]
    for name,samples in cases.items():
        chunks=[1,2,7,128,1024,3,19];frames=original_worker(samples,chunks)
        output.append({'name':name,'samples_hex':samples.hex(),'chunks':chunks,'expected_payloads_hex':frames})
        print(name,len(samples),'samples',len(frames),'callbacks')
    (root/'tests'/'fixtures'/'uart-binary-oracle.json').write_text(json.dumps(output,indent=2))

