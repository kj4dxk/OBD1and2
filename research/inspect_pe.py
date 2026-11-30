from pathlib import Path
import struct,re,json
BASE=Path(__file__).resolve().parents[2] / 'WinALDL 1.10a - Decompiled'
b=(BASE/'winaldl_110a_original.exe').read_bytes();pe=struct.unpack_from('<I',b,60)[0];o=pe+24;ns=struct.unpack_from('<H',b,pe+6)[0];sz=struct.unpack_from('<H',b,pe+20)[0]
def off(a):
 r=a-0x400000
 for i in range(ns):
  vs,va,rs,rp=struct.unpack_from('<IIII',b,o+sz+i*40+8)
  if va<=r<va+max(vs,rs):return rp+r-va
 raise ValueError(hex(a))
def unpack(fmt,a):return struct.unpack_from('<'+fmt,b,off(a))
def string(a):
 t=b[off(a):];return t[:t.index(0)].decode('cp1252')
s=(BASE/'winaldl_110a_decompiled.c').read_text()
def fun(a):return re.search(r'/\* Function '+a+r' .*?(?=/\* Function |\Z)',s,re.S).group()
if __name__=='__main__':
 for a in ['004163c0','00416a20','00416a50','00416af0','00416b70','00417be0','00417c10']:print(fun(a))
 for a in range(0x449ad4,0x449b30,4):print(hex(a),unpack('f',a))
 for a in range(0x449b30,0x449b60,8):print(hex(a),unpack('d',a))
 for a in [0x456a70,0x456574,0x456344]:
  print('POINTER TABLE',hex(a))
  for i in range(25):
   p=unpack('I',a+i*4)[0]
   if not p:break
   try: print(i,hex(p),string(p))
   except:print(i,hex(p))
