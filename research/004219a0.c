/* Function 004219a0 FUN_004219a0 */

BOOL __thiscall FUN_004219a0(void *this,DWORD param_1,DWORD param_2)

{
  BOOL BVar1;
  DWORD DVar2;
  
  *(undefined4 *)((int)this + 0x10) = 0;
  BVar1 = SetupComm(*(HANDLE *)((int)this + 4),param_1,param_2);
  if (BVar1 == 0) {
    DVar2 = GetLastError();
    *(DWORD *)((int)this + 0x10) = DVar2;
  }
  return BVar1;
}



