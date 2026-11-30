/* Function 00421e50 FUN_00421e50 */

BOOL __thiscall FUN_00421e50(void *this,undefined1 param_1)

{
  BOOL BVar1;
  DWORD DVar2;
  void *local_4;
  
  *(undefined4 *)((int)this + 0x10) = 0;
  local_4 = this;
  BVar1 = DeviceIoControl(*(HANDLE *)((int)this + 4),0x1b007c,&param_1,1,(LPVOID)0x0,0,
                          (LPDWORD)&local_4,(LPOVERLAPPED)0x0);
  if (BVar1 == 0) {
    DVar2 = GetLastError();
    *(DWORD *)((int)this + 0x10) = DVar2;
  }
  return BVar1;
}



