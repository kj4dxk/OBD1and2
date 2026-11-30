/* Function 00421a50 FUN_00421a50 */

BOOL __thiscall FUN_00421a50(void *this,DWORD param_1,DWORD param_2)

{
  BOOL BVar1;
  DWORD DVar2;
  _COMMTIMEOUTS local_14;
  
  *(undefined4 *)((int)this + 0x10) = 0;
  BVar1 = GetCommTimeouts(*(HANDLE *)((int)this + 4),&local_14);
  if (BVar1 != 0) {
    local_14.WriteTotalTimeoutMultiplier = param_1;
    local_14.WriteTotalTimeoutConstant = param_2;
    BVar1 = SetCommTimeouts(*(HANDLE *)((int)this + 4),&local_14);
    if (BVar1 != 0) {
      return BVar1;
    }
  }
  DVar2 = GetLastError();
  *(DWORD *)((int)this + 0x10) = DVar2;
  return 0;
}



