/* Function 00417cf0 FUN_00417cf0 */

int __fastcall FUN_00417cf0(int param_1)

{
  undefined4 uVar1;
  int iVar2;
  
  iVar2 = FUN_00443136();
  uVar1 = *(undefined4 *)(*(int *)(iVar2 + 4) + 0x1c);
  *(undefined4 *)(param_1 + 4) = 0;
  *(undefined4 *)(param_1 + 8) = uVar1;
  return param_1;
}



