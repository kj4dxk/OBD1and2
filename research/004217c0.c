/* Function 004217c0 FUN_004217c0 */

BOOL __thiscall FUN_004217c0(void *this,DWORD param_1)

{
  BOOL BVar1;
  DWORD DVar2;
  _DCB local_1c;
  
  local_1c.DCBlength = 0x1c;
  *(undefined4 *)((int)this + 0x10) = 0;
  BVar1 = GetCommState(*(HANDLE *)((int)this + 4),&local_1c);
  if (BVar1 != 0) {
    local_1c.BaudRate = param_1;
    BVar1 = SetCommState(*(HANDLE *)((int)this + 4),&local_1c);
    if (BVar1 != 0) {
      return BVar1;
    }
  }
  DVar2 = GetLastError();
  *(DWORD *)((int)this + 0x10) = DVar2;
  return 0;
}



