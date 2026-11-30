/* Function 004163c0 FUN_004163c0 */

int __fastcall FUN_004163c0(int param_1)

{
  int iVar1;
  undefined4 *puVar2;
  void *local_c;
  undefined1 *puStack_8;
  undefined4 local_4;
  
  local_4 = 0xffffffff;
  puStack_8 = &LAB_00446da8;
  local_c = ExceptionList;
  ExceptionList = &local_c;
  FUN_00417cf0(param_1);
  local_4 = 0;
  iVar1 = FUN_00443136();
  *(undefined4 *)(param_1 + 0x1dc) = *(undefined4 *)(*(int *)(iVar1 + 4) + 0x1c);
  puVar2 = (undefined4 *)(param_1 + 0x10);
  for (iVar1 = 0x26; iVar1 != 0; iVar1 = iVar1 + -1) {
    *puVar2 = 0;
    puVar2 = puVar2 + 1;
  }
  puVar2 = (undefined4 *)(param_1 + 0xa8);
  for (iVar1 = 0x26; iVar1 != 0; iVar1 = iVar1 + -1) {
    *puVar2 = 0;
    puVar2 = puVar2 + 1;
  }
  puVar2 = (undefined4 *)(param_1 + 0x140);
  for (iVar1 = 0x26; iVar1 != 0; iVar1 = iVar1 + -1) {
    *puVar2 = 0;
    puVar2 = puVar2 + 1;
  }
  *(undefined4 *)(param_1 + 0x1d8) = 0;
  ExceptionList = local_c;
  return param_1;
}



