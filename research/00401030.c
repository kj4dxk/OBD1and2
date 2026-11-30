/* Function 00401030 FUN_00401030 */

void __thiscall FUN_00401030(void *this,uint param_1,int param_2)

{
  byte *pbVar1;
  uint uVar2;
  int iVar3;
  uint uVar4;
  uint *puVar5;
  
  uVar4 = (*(int *)((int)this + 12000) + 1U) % 100;
  if (0x1d < param_1) {
    param_1 = 0x1d;
  }
  puVar5 = (uint *)((int)this + uVar4 * 0x78);
  uVar2 = 0;
  *puVar5 = param_1;
  if (param_1 != 0) {
    do {
      puVar5 = puVar5 + 1;
      pbVar1 = (byte *)(uVar2 + param_2);
      uVar2 = uVar2 + 1;
      *puVar5 = (uint)*pbVar1;
    } while (uVar2 < param_1);
  }
  *(uint *)((int)this + 12000) = uVar4;
  iVar3 = FUN_00443136();
  FUN_004237a0(*(void **)(*(int *)(iVar3 + 4) + 0x1c));
  return;
}



