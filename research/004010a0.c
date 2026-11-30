/* Function 004010a0 FUN_004010a0 */

undefined4 __thiscall FUN_004010a0(void *this,uint param_1,int param_2)

{
  if (0x1d < param_1) {
    param_1 = 0x1d;
  }
  return *(undefined4 *)
          ((int)this +
          (param_1 + (((*(int *)((int)this + 12000) - param_2) + 100U) % 100) * 0x1e) * 4 + 4);
}



