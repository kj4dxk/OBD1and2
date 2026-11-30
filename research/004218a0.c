/* Function 004218a0 FUN_004218a0 */

BOOL __thiscall
FUN_004218a0(void *this,uint param_1,WORD param_2,WORD param_3,char param_4,char param_5)

{
  BOOL BVar1;
  DWORD DVar2;
  uint uVar3;
  uint uVar4;
  _DCB local_1c;
  
  local_1c.DCBlength = 0x1c;
  *(undefined4 *)((int)this + 0x10) = 0;
  BVar1 = GetCommState(*(HANDLE *)((int)this + 4),&local_1c);
  if (BVar1 != 0) {
    uVar3 = (uint)((byte)param_1 & 1) << 3;
    if ((param_1 & 1) == 0) {
      uVar3 = local_1c._8_4_ & 0xffffffd7 | uVar3 | 0x10;
    }
    else {
      uVar3 = local_1c._8_4_ & 0xffffffe7 | uVar3 | 0x20;
    }
    uVar4 = (uint)((byte)(param_1 >> 1) & 1) << 2;
    if ((param_1 >> 1 & 1) == 0) {
      uVar3 = uVar4 | uVar3 & 0xffffdffb | 0x1000;
    }
    else {
      uVar3 = uVar4 | uVar3 & 0xffffeffb | 0x2000;
    }
    uVar4 = param_1 >> 4 & 1;
    local_1c.XoffChar = param_5;
    uVar3 = uVar3 & 0xfffffcff;
    local_1c.XonChar = param_4;
    local_1c._8_4_ =
         CONCAT22((short)(uVar3 >> 0x10),
                  CONCAT11((byte)((uVar4 << 9) >> 8) | (byte)uVar4 | (byte)(uVar3 >> 8),(char)uVar3)
                 ) & 0xfffff7ff | 1;
    local_1c.XonLim = param_2;
    local_1c.XoffLim = param_3;
    BVar1 = SetCommState(*(HANDLE *)((int)this + 4),&local_1c);
    if (BVar1 != 0) {
      return BVar1;
    }
  }
  DVar2 = GetLastError();
  *(DWORD *)((int)this + 0x10) = DVar2;
  return 0;
}



