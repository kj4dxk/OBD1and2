/* Function 00417c10 FUN_00417c10 */

void __thiscall FUN_00417c10(void *this,int param_1)

{
  undefined1 local_3c [12];
  undefined1 local_30 [12];
  undefined1 local_24 [12];
  undefined1 local_18 [12];
  undefined1 local_c [12];
  
  if (param_1 == 0) {
    FUN_0042ca5e(local_3c,&DAT_004540e8,*(undefined4 *)((int)this + 0x24));
  }
  else {
    FUN_0042ca5e(local_3c,&DAT_004541d0,SUB84((double)*(float *)((int)this + 0x78),0));
  }
  FUN_0042ca5e(local_c,&DAT_004540e8,*(undefined4 *)((int)this + 0x84));
  FUN_0042ca5e(local_18,&DAT_004541d8,SUB84((double)*(float *)((int)this + 0x80),0));
  FUN_0042ca5e(local_24,&DAT_004541d8,SUB84((double)*(float *)((int)this + 0x8c),0));
  FUN_0042ca5e(local_30,&DAT_004541c8,SUB84((double)*(float *)((int)this + 0x90),0));
  FUN_00424950(*(int *)((int)this + 0x1dc));
  return;
}



