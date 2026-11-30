/* Function 004219e0 FUN_004219e0 */

BOOL __thiscall FUN_004219e0(void *this,DWORD param_1,DWORD param_2,DWORD param_3)

{
  BOOL BVar1;
  DWORD DVar2;
  _COMMTIMEOUTS local_14;
  
  *(undefined4 *)((int)this + 0x10) = 0;
  BVar1 = GetCommTimeouts(*(HANDLE *)((int)this + 4),&local_14);
  if (BVar1 != 0) {
    local_14.ReadIntervalTimeout = param_1;
    local_14.ReadTotalTimeoutMultiplier = param_2;
    local_14.ReadTotalTimeoutConstant = param_3;
    BVar1 = SetCommTimeouts(*(HANDLE *)((int)this + 4),&local_14);
    if (BVar1 != 0) {
      return BVar1;
    }
  }
  DVar2 = GetLastError();
  *(DWORD *)((int)this + 0x10) = DVar2;
  return 0;
}



