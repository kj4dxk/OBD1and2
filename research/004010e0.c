/* Function 004010e0 FUN_004010e0 */

undefined4 __thiscall FUN_004010e0(void *this,int param_1)

{
  return *(undefined4 *)
          ((int)this + (((*(int *)((int)this + 12000) - param_1) + 100U) % 100) * 0x78);
}



