"""Reproducible WinALDL 1.10a extraction; original executable stays local.

Translate only sensor computations, before histogram/statistics/UI calls.
The generated Python has no dependency on WinALDL, emulation, or eval.
"""
import re, json
from pathlib import Path
from inspect_pe import fun, unpack, string

ROOT=Path(__file__).resolve().parents[1]
DECODERS=['004119e0','0040ff90','00414a50','00404300','00413230','00405fa0','00402a70',
          '00407260','00408c70','0040a810','0040e2f0','0040c2e0','00405050','00416440']
LOGGERS=['00412800','00410e90','00415930','00404920','00413fa0','00406b60','004038e0',
         '00408010','00409b60','0040b650','0040f320','0040d510','00404920','00417470']

def tables(address):
    result=[]
    for section in fun(address).split('switch(')[1:]:
        entries=re.findall(r'case (\w+):.*?&(?:PTR_\w+_|DAT_)([0-9a-f]{8});',section,re.S)
        result.append([int(a,16) for _,a in entries])
    return result

def strings(address):
    result=[]
    while (ptr:=unpack('I',address)[0]):
        result.append(string(ptr));address+=4
    return result

def expr(text):
    text=re.sub(r'\*\((?:int|uint|float|undefined4|byte) \*\)\(param_1 \+ (\w+)\)',r'm[\1]',text)
    text=text.replace('*piVar1','m[0x10]')
    text=re.sub(r'\((?:float10|float|int|uint)\)','',text)
    text=re.sub(r'_DAT_([0-9a-f]{8})',lambda m:repr(unpack('d' if int(m[1],16)>=0x449b30 else 'f',int(m[1],16))[0]),text)
    text=re.sub(r'FUN_004010a0\(this,(\w+),0\)',r'raw[\1]',text)
    text=text.replace('FUN_00423a50','tps')
    text=re.sub(r'FUN_(00417\w+)',r'h_\1',text)
    return ' '.join(text.split())

def generate():
    out=['"""Generated sensor computations from WinALDL 1.10a; see research/extract_all_profiles.py."""',
         'from struct import pack, unpack',
         'def f32(v): return unpack("<f",pack("<f",v))[0]']
    for a in ['00417d70','00417db0','00417de0','00417e20','00417e60']:
        s=fun(a);expression=re.search(r'return (.*?);',s,re.S)[1]
        out += [f'def h_{a}(param_1):','    fVar1=param_1', '    return '+expr(expression)]
    out += ['h_00417e00=h_00417d70','h_00417e10=h_00417de0']
    raw_tables=tables('0041c660')[0];sensor_tables=tables('0041d320')[0]
    flags=tables('00419780');dtcs=tables('00419f90')
    metadata=[]
    for index,address in enumerate(DECODERS):
        s=fun(address);s=s[s.index('if (iVar'):]
        s=s[s.index('{')+1:];s=re.split(r'FUN_00423960|FUN_00423a20',s)[0]
        # Last statement is the beginning of the first statistics call.
        s=s[:s.rfind(';')+1]
        out += [f'def profile_{index}(raw, lo, hi):','    m={}',
                '    def tps(v): return (v-lo)*100/(hi-lo)']
        level=1
        for token in re.split(r'([{};])',s):
            token=token.strip()
            if not token or token==';':continue
            if token=='}':level-=1;continue
            if token=='{':level+=1;continue
            if token.startswith('local_') or token.startswith('piVar1 ='):continue
            if token.startswith('if '):line='if '+expr(token[3:])+':'
            elif token=='else':line='else:'
            else:
                lhs,rhs=token.split('=',1)
                lhs=lhs.strip();rhs=expr(rhs)
                floating='*(float *)' in lhs
                lhs=expr(lhs)
                # Match object storage precision, including single-precision temporaries.
                if floating or (re.fullmatch(r'fVar\d+',lhs) and re.search(r'float '+lhs+r';',fun(address))):rhs=f'f32({rhs})'
                line=f'{lhs} = {rhs}'
            out.append('    '*level+line)
        out += ['    return m']
        metadata.append(dict(index=index,name=string(unpack('I',0x454274+index*4)[0]),
            decoder_address=address,logger_address=LOGGERS[index],fields=strings(raw_tables[index]),
            sensors=strings(sensor_tables[index]),
            flags={v[0]:v[1:] for tab in flags if (v:=strings(tab[index]))},
            dtcs={v[0]:v[1:] for tab in dtcs if (v:=strings(tab[index]))}))
    (ROOT/'g2500_aldl'/'_legacy_conversions.py').write_text('\n'.join(out)+'\n')
    (ROOT/'research'/'all-profile-metadata.json').write_text(json.dumps(metadata,indent=2))
    print('Extracted',len(metadata),'decoder families')

if __name__=='__main__':generate()
