/* Function 00421820 FUN_00421820 */

BOOL __thiscall FUN_00421820(void *this,BYTE param_1,BYTE param_2,BYTE param_3)

{
  BOOL BVar1;
  DWORD DVar2;
  _DCB local_1c;
  
  local_1c.DCBlength = 0x1c;
  *(undefined4 *)((int)this + 0x10) = 0;
  BVar1 = GetCommState(*(HANDLE *)((int)this + 4),&local_1c);
  if (BVar1 != 0) {
    local_1c.ByteSize = param_2;
    local_1c.Parity = param_1;
    local_1c.fParity = 0;
    local_1c.StopBits = param_3;
    BVar1 = SetCommState(*(HANDLE *)((int)this + 4),&local_1c);
    if (BVar1 != 0) {
      return BVar1;
    }
  }
  DVar2 = GetLastError();
  *(DWORD *)((int)this + 0x10) = DVar2;
  return 0;
}



