/* Function 004247a0 FUN_004247a0 */

undefined4 __thiscall FUN_004247a0(void *this,int param_1,int param_2)

{
  void *this_00;
  undefined1 local_c [12];
  
  FUN_0042ca5e(local_c,&DAT_004540dc,param_1);
  SetTimer(*(HWND *)((int)this + 0x1c),1,200,(TIMERPROC)0x0);
  this_00 = (void *)((int)this + 0x3ebc);
  FUN_00421190(this_00,0);
  FUN_004211f0(this_00,0);
  if (param_1 == param_2) {
    FUN_00421120(this_00,0x8f);
    return 0;
  }
  FUN_00421120(this_00,0xff);
  return 1;
}



